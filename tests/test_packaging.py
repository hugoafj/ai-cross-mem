from pathlib import Path
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile


ROOT = Path(__file__).resolve().parents[1]


class PackagingTests(unittest.TestCase):
    def test_wheel_contains_all_integration_resources_and_excludes_bytecode(self):
        with tempfile.TemporaryDirectory() as directory:
            wheelhouse = Path(directory)
            pip_command = (
                [sys.executable, "-m", "pip"]
                if importlib.util.find_spec("pip")
                else [shutil.which("pip") or "pip"]
            )
            result = subprocess.run(
                pip_command
                + [
                    "wheel",
                    str(ROOT),
                    "--no-deps",
                    "--wheel-dir",
                    str(wheelhouse),
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(
                result.returncode,
                0,
                "Wheel build failed.\nstdout:\n{}\nstderr:\n{}".format(
                    result.stdout, result.stderr
                ),
            )
            wheels = list(wheelhouse.glob("ai_cross_mem-*.whl"))
            self.assertEqual(len(wheels), 1)

            with zipfile.ZipFile(wheels[0]) as archive:
                names = set(archive.namelist())
                entry_points_path = next(
                    name for name in names if name.endswith(".dist-info/entry_points.txt")
                )
                metadata_path = next(
                    name for name in names if name.endswith(".dist-info/METADATA")
                )
                entry_points = archive.read(entry_points_path).decode("utf-8")
                metadata = archive.read(metadata_path).decode("utf-8")
            expected_resources = {
                "ai_cross_mem/data/"
                + path.relative_to(ROOT).as_posix()
                for directory in ("skills", "hooks", "config")
                for path in (ROOT / directory).rglob("*")
                if path.is_file()
                and "__pycache__" not in path.parts
                and path.suffix not in (".pyc", ".pyo", ".pyd")
            }
            self.assertTrue(expected_resources, "No source resources were found.")
            self.assertEqual(expected_resources - names, set())
            for resource in (
                "install.ps1",
                "install.sh",
                "install-integrations.ps1",
                "install-integrations.sh",
                "install_state.py",
                "legacy-files.json",
                "uninstall.py",
                "update.py",
            ):
                self.assertIn("ai_cross_mem/data/" + resource, names)
            self.assertIn("ai_cross_mem/cli.py", names)
            self.assertIn("ai_cross_mem/tui.py", names)
            self.assertIn("ai-cross-mem = ai_cross_mem.cli:main", entry_points)
            self.assertIn("ai-cm = ai_cross_mem.cli:main", entry_points)
            self.assertIn("requires-dist: typer", metadata.lower())
            self.assertIn("requires-dist: textual", metadata.lower())
            self.assertFalse(any("__pycache__" in name for name in names))
            self.assertFalse(any(name.endswith((".pyc", ".pyo", ".pyd")) for name in names))

    def test_release_configuration_builds_assets_expected_by_bootstrappers(self):
        config = json.loads((ROOT / "release-please-config.json").read_text(encoding="utf-8"))
        manifest = json.loads(
            (ROOT / ".release-please-manifest.json").read_text(encoding="utf-8")
        )
        self.assertEqual(config["release-type"], "python")
        self.assertEqual(config["packages"]["."]["package-name"], "ai-cross-mem")
        # Release Please owns this version and bumps it on every release, so the
        # assertion must not pin a literal value; validate that it is semver.
        self.assertIsNotNone(
            re.fullmatch(r"\d+\.\d+\.\d+", manifest["."]),
            "Invalid semver version: {!r}".format(manifest["."]),
        )

        release_workflow = (ROOT / ".github" / "workflows" / "release-please.yml").read_text(
            encoding="utf-8"
        )
        for expected in (
            "googleapis/release-please-action@v4",
            "python -m build",
            "dist/*.whl",
            "dist/*.tar.gz",
            "checksums.txt",
            "inputs:",
            "tag_name:",
            "inputs.tag_name",
            "overwrite_files: true",
            "fail_on_unmatched_files: true",
        ):
            self.assertIn(expected, release_workflow)
        self.assertTrue((ROOT / "MANIFEST.in").is_file())
        project_metadata = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn('requires-python = ">=3.8.1"', project_metadata)
        self.assertIn('"textual>=0.47,<1"', project_metadata)
        source_manifest = (ROOT / "MANIFEST.in").read_text(encoding="utf-8")
        self.assertIn("global-exclude *.pyc *.pyo *.pyd", source_manifest)


if __name__ == "__main__":
    unittest.main()
