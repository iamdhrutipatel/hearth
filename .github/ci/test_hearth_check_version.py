"""Run with python3 .github/ci/test_hearth_check_version.py; needs no Docker.

Tests hearth_check_version.py, which fails Hearth CI when the production
build's VITE_APP_VERSION or hearth image tags drift from the Securo version in
backend/pyproject.toml. The Compose models below have the shape
`docker compose config --format json` prints.
"""

import json
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import hearth_check_version as hcv  # noqa: E402

SCRIPT = Path(__file__).resolve().parent / "hearth_check_version.py"


def model(arg="0.28.0", backend_tag="0.28.0-hearth", frontend_tag="0.28.0-hearth"):
    """A Compose model like docker-compose.prod.yml's, with the given values."""
    frontend = {"image": f"hearth-frontend:{frontend_tag}" if frontend_tag else "hearth-frontend"}
    build = {"context": "./frontend"}
    if arg is not None:
        build["args"] = {"VITE_APP_VERSION": arg}
    frontend["build"] = build
    backend_image = f"hearth-backend:{backend_tag}" if backend_tag else "hearth-backend"
    return {
        "services": {
            "backend": {"image": backend_image},
            "celery-worker": {"image": backend_image},
            "migrate": {"image": backend_image},
            # Behind the `plugins` profile, and typed by hand in the file.
            "plugins-runner": {"image": backend_image},
            "plugins-egress": {"image": backend_image},
            "frontend": frontend,
            "db": {"image": "docker.io/pgvector/pgvector:pg16"},
            "redis": {"image": "docker.io/library/redis:8-alpine"},
        }
    }


class SecuroVersion(unittest.TestCase):
    def test_reads_the_project_version(self):
        text = '[project]\nname = "securo"\nversion = "0.28.0"\n'
        self.assertEqual(hcv.securo_version(text), "0.28.0")

    def test_ignores_versions_in_other_tables(self):
        text = (
            '[tool.other]\nversion = "9.9.9"\n\n'
            '[project]\nname = "securo"\nversion = "0.28.0"  # bumped by release\n\n'
            '[tool.later]\nversion = "1.0.0"\n'
        )
        self.assertEqual(hcv.securo_version(text), "0.28.0")

    def test_fails_without_a_project_version(self):
        with self.assertRaises(ValueError):
            hcv.securo_version('[tool.other]\nversion = "1.0.0"\n')

    def test_line_reader_handles_comments_and_spacing(self):
        text = '[ project ]  # the package\nname = "securo"\nversion = "0.28.0" # bumped\n'
        self.assertEqual(hcv.project_version_from_lines(text), "0.28.0")

    def test_line_reader_ignores_other_tables(self):
        text = '[tool.x]\nversion = "9.9.9"\n[project]\nversion = "0.28.0"\n'
        self.assertEqual(hcv.project_version_from_lines(text), "0.28.0")
        with self.assertRaises(ValueError):
            hcv.project_version_from_lines('[tool.x]\nversion = "9.9.9"\n')

    def test_reads_the_real_pyproject(self):
        version = hcv.securo_version(hcv.PYPROJECT.read_text())
        self.assertRegex(version, r"^\d+\.\d+\.\d+")


class Check(unittest.TestCase):
    def test_passes_when_everything_matches(self):
        self.assertEqual(hcv.check(model(), "0.28.0"), [])

    def test_flags_a_stale_build_arg(self):
        errors = hcv.check(model(arg="0.25.0"), "0.28.0")
        self.assertEqual(errors, ['VITE_APP_VERSION is "0.25.0", expected "0.28.0"'])

    def test_flags_a_missing_build_arg(self):
        errors = hcv.check(model(arg=None), "0.28.0")
        self.assertEqual(len(errors), 1)
        self.assertIn("sets no VITE_APP_VERSION", errors[0])

    def test_flags_each_service_with_a_stale_backend_tag(self):
        errors = hcv.check(model(backend_tag="0.25.0-hearth"), "0.28.0")
        self.assertEqual(len(errors), 5)
        for service in ("backend", "celery-worker", "migrate", "plugins-runner", "plugins-egress"):
            self.assertTrue(any(f"the {service} service" in e for e in errors), service)
        self.assertTrue(all('expected "0.28.0-hearth"' in e for e in errors))

    def test_flags_a_stale_tag_typed_by_hand_on_a_profiled_service(self):
        compose = model()
        compose["services"]["plugins-egress"]["image"] = "hearth-backend:0.25.0-hearth"
        errors = hcv.check(compose, "0.28.0")
        self.assertEqual(
            errors,
            ['the plugins-egress service uses hearth-backend with "0.25.0-hearth", '
             'expected "0.28.0-hearth"'],
        )

    def test_checks_images_written_with_a_registry_or_digest(self):
        compose = model()
        compose["services"]["frontend"]["image"] = "localhost:5000/hearth-frontend:0.25.0-hearth"
        compose["services"]["backend"]["image"] = "hearth-backend:0.25.0-hearth@sha256:abc"
        errors = hcv.check(compose, "0.28.0")
        self.assertEqual(len(errors), 2)
        self.assertTrue(any("the frontend service" in e for e in errors))
        self.assertTrue(any("the backend service" in e for e in errors))

    def test_flags_a_stale_frontend_tag(self):
        errors = hcv.check(model(frontend_tag="0.25.0-hearth"), "0.28.0")
        self.assertEqual(
            errors,
            ['the frontend service uses hearth-frontend with "0.25.0-hearth", '
             'expected "0.28.0-hearth"'],
        )

    def test_flags_an_untagged_image(self):
        errors = hcv.check(model(frontend_tag=""), "0.28.0")
        self.assertEqual(len(errors), 1)
        self.assertIn("with no tag", errors[0])

    def test_flags_a_tag_without_the_hearth_suffix(self):
        errors = hcv.check(model(frontend_tag="0.28.0"), "0.28.0")
        self.assertEqual(len(errors), 1)

    def test_flags_a_missing_hearth_image(self):
        compose = model()
        compose["services"]["frontend"]["image"] = "ghcr.io/securo-finance/securo-frontend:latest"
        errors = hcv.check(compose, "0.28.0")
        self.assertEqual(errors, ["no service uses the hearth-frontend image"])

    def test_reports_every_problem_at_once(self):
        errors = hcv.check(model(arg="0.25.0", backend_tag="0.25.0-hearth"), "0.28.0")
        self.assertEqual(len(errors), 6)


class SplitImage(unittest.TestCase):
    def test_splits_name_and_tag(self):
        self.assertEqual(hcv.split_image("hearth-backend:0.28.0-hearth"), ("hearth-backend", "0.28.0-hearth"))

    def test_a_registry_port_is_not_a_tag(self):
        self.assertEqual(hcv.split_image("localhost:5000/hearth-backend"), ("hearth-backend", ""))

    def test_drops_registry_path_and_digest(self):
        self.assertEqual(
            hcv.split_image("ghcr.io/me/hearth-backend:1.0.0-hearth@sha256:abc"),
            ("hearth-backend", "1.0.0-hearth"),
        )


class Script(unittest.TestCase):
    """The script as CI runs it: the Compose model on standard input."""

    def run_script(self, stdin):
        return subprocess.run(
            [sys.executable, str(SCRIPT)], input=stdin, capture_output=True, text=True
        )

    def real_version(self):
        return hcv.securo_version(hcv.PYPROJECT.read_text())

    def test_exits_0_when_the_model_matches(self):
        v = self.real_version()
        result = self.run_script(json.dumps(model(v, f"{v}-hearth", f"{v}-hearth")))
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_exits_1_and_names_the_stale_value(self):
        v = self.real_version()
        result = self.run_script(json.dumps(model("0.0.1", f"{v}-hearth", f"{v}-hearth")))
        self.assertEqual(result.returncode, 1)
        self.assertIn(f'VITE_APP_VERSION is "0.0.1", expected "{v}"', result.stderr)

    def test_exits_2_on_empty_input(self):
        # What a failed `docker compose config` leaves on the pipe.
        result = self.run_script("")
        self.assertEqual(result.returncode, 2)
        self.assertIn("no Compose model", result.stderr)

    def test_exits_2_on_input_that_is_not_json(self):
        result = self.run_script("services:\n  frontend: {}\n")
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
