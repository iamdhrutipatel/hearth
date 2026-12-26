"""Check that Hearth's production build carries the Securo version it is built from.

Run in CI as:

    docker compose -f docker-compose.prod.yml --profile '*' config --format json \
      | python3 .github/ci/hearth_check_version.py

`--profile '*'` matters: without it Compose leaves out the services behind a
profile, such as `plugins-runner` and `plugins-egress`, whose image tags are
typed by hand too.

Hearth builds its images from source, so `docker-compose.prod.yml` sets the
frontend's `VITE_APP_VERSION` build arg and the `hearth-backend` and
`hearth-frontend` image tags by hand. Securo's release workflow sets both from
one release tag; Hearth has no release event, so a sync that forgets one of
them ships a wrong running version (issue #6). This script compares them with
the `version` in `backend/pyproject.toml`, which Securo's release process bumps
and the backend reports, and fails on any difference.

It reads the Compose model from standard input, as `docker compose config`
resolves it, rather than parsing the YAML itself.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PYPROJECT = REPO / "backend" / "pyproject.toml"
COMPOSE_FILE = "docker-compose.prod.yml"
FRONTEND_SERVICE = "frontend"
VERSION_ARG = "VITE_APP_VERSION"
HEARTH_IMAGES = ("hearth-backend", "hearth-frontend")
TAG_SUFFIX = "-hearth"


NO_VERSION = "no version in the [project] table of backend/pyproject.toml"


def project_version_from_lines(pyproject_text: str) -> str:
    """The `[project]` version, read line by line (for Pythons without tomllib)."""
    in_project = False
    for line in pyproject_text.splitlines():
        stripped = line.split("#", 1)[0].strip()
        if stripped.startswith("["):
            in_project = stripped.replace(" ", "") == "[project]"
            continue
        if in_project:
            match = re.match(r'version\s*=\s*"([^"]+)"$', stripped)
            if match:
                return match.group(1)
    raise ValueError(NO_VERSION)


def securo_version(pyproject_text: str) -> str:
    """The `version` in the `[project]` table of a pyproject.toml."""
    try:
        import tomllib
    except ImportError:  # Python before 3.11
        return project_version_from_lines(pyproject_text)
    version = tomllib.loads(pyproject_text).get("project", {}).get("version")
    if not isinstance(version, str) or not version:
        raise ValueError(NO_VERSION)
    return version


def split_image(image: str) -> tuple[str, str]:
    """An image's bare name and tag, without registry, path or digest.

    `localhost:5000/hearth-backend:1.0.0-hearth@sha256:...` gives
    `("hearth-backend", "1.0.0-hearth")`; the tag is empty when absent.
    """
    reference = image.split("@", 1)[0]
    path, _, last = reference.rpartition("/")
    name, _, tag = last.partition(":")
    return name, tag


def check(compose: dict, version: str) -> list[str]:
    """Every way the Compose model disagrees with `version`, as messages."""
    errors = []
    services = compose.get("services") or {}

    frontend = services.get(FRONTEND_SERVICE) or {}
    args = (frontend.get("build") or {}).get("args") or {}
    arg = args.get(VERSION_ARG)
    if arg is None:
        errors.append(
            f"the {FRONTEND_SERVICE} service sets no {VERSION_ARG} build arg; "
            f'expected "{version}"'
        )
    elif arg != version:
        errors.append(f'{VERSION_ARG} is "{arg}", expected "{version}"')

    expected_tag = f"{version}{TAG_SUFFIX}"
    found = set()
    for service_name in sorted(services):
        image = (services[service_name] or {}).get("image") or ""
        name, tag = split_image(image)
        if name not in HEARTH_IMAGES:
            continue
        found.add(name)
        if tag != expected_tag:
            shown = f'"{tag}"' if tag else "no tag"
            errors.append(
                f"the {service_name} service uses {name} with {shown}, "
                f'expected "{expected_tag}"'
            )
    for name in HEARTH_IMAGES:
        if name not in found:
            errors.append(f"no service uses the {name} image")

    return errors


def main() -> int:
    raw = sys.stdin.read()
    if not raw.strip():
        print(
            "error: no Compose model on standard input; pipe in the output of "
            f"`docker compose -f {COMPOSE_FILE} config --format json`",
            file=sys.stderr,
        )
        return 2
    try:
        compose = json.loads(raw)
    except json.JSONDecodeError as exc:
        print(f"error: standard input is not JSON: {exc}", file=sys.stderr)
        return 2

    try:
        version = securo_version(PYPROJECT.read_text())
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    errors = check(compose, version)
    if errors:
        print(
            f"{COMPOSE_FILE} does not match Securo {version}, the version in "
            "backend/pyproject.toml:",
            file=sys.stderr,
        )
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        print(
            f"Set them to {version} in {COMPOSE_FILE}, and update its row in "
            "the fork-changes table of HEARTH.md to match.",
            file=sys.stderr,
        )
        return 1

    print(
        f"{COMPOSE_FILE} builds Securo {version}: {VERSION_ARG} and the "
        f"{' and '.join(HEARTH_IMAGES)} tags match."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
