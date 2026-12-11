from pathlib import Path
import shutil

from setuptools import setup
from setuptools.command.build_py import build_py


ROOT = Path(__file__).parent
RESOURCE_DIRECTORIES = ("config", "hooks", "skills")
RESOURCE_FILES = (
    "install.ps1",
    "install.sh",
    "install-integrations.ps1",
    "install-integrations.sh",
    "install_state.py",
    "legacy-files.json",
    "uninstall.py",
    "update.py",
)


class BuildPyWithResources(build_py):
    """Include the existing integration resources inside the built wheel."""

    def run(self):
        super().run()
        destination = Path(self.build_lib) / "ai_cross_mem" / "data"
        for directory in RESOURCE_DIRECTORIES:
            source = ROOT / directory
            shutil.copytree(
                source,
                destination / directory,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo", "*.pyd"),
                dirs_exist_ok=True,
            )
        for filename in RESOURCE_FILES:
            shutil.copy2(ROOT / filename, destination / filename)


setup(cmdclass={"build_py": BuildPyWithResources})
