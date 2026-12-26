"""Check that Hearth's production build carries the Securo version it is built from.

Run in CI as:

    docker compose -f docker-compose.prod.yml config --format json \
      | python3 .github/ci/hearth_check_version.py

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


def securo_version(pyproject_text: str) -> str:
    """The `version` in the `[project]` table of a pyproject.toml."""
    in_project = False
    for line in pyproject_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("["):
            in_project = stripped == "[project]"
            continue
        if in_project:
            match = re.match(r'version\s*=\s*"([^"]+)"\s*(?:#.*)?$', stripped)
            if match:
                return match.group(1)
    raise ValueError("no version in the [project] table of backend/pyproject.toml")


def split_image(image: str) -> tuple[str, str]:
    """Split `name:tag` into its name and tag; the tag is empty when absent."""
    last = image.rsplit("/", 1)[-1]
    if ":" not in last:
        return image, ""
    name, tag = image.rsplit(":", 1)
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
                f'the {service_name} service uses {name} with {shown}, '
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

    version = securo_version(PYPROJECT.read_text())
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
