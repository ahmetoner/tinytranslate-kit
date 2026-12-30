"""
Builds the TinyTranslate library and puts it into the wheel. Requires cargo, and git unless building from the sdist.
"""

import json
import os
import platform
import shutil
import subprocess
import sys
import sysconfig
from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface

LIBRARY = {"win32": "tinytranslate.dll", "darwin": "libtinytranslate.dylib"}.get(sys.platform, "libtinytranslate.so")


class NativeLibraryHook(BuildHookInterface):
    def initialize(self, version, build_data):
        source = Path(self.root, "native")
        package = Path(self.root, "src", "tinytranslate")
        # The library and the models come from the same commit
        upstream = json.loads((package / "models.json").read_text(encoding="utf-8"))
        if self.target_name == "sdist":
            fetch_source(source, upstream)
            return
        if os.getenv("TINYTRANSLATE_LIBRARY"):
            shutil.copyfile(os.environ["TINYTRANSLATE_LIBRARY"], package / LIBRARY)
        else:
            fetch_source(source, upstream)
            subprocess.run(
                ["cargo", "rustc", "--release", "--lib", "--features", "c-api", "--crate-type", "cdylib"],
                # With the default, abort, a bug in the library would end the Python process instead of giving an error
                cwd=source, check=True, env={**os.environ, "CARGO_PROFILE_RELEASE_PANIC": "unwind"},
            )  # fmt: skip
            shutil.copyfile(source / "target" / "release" / LIBRARY, package / LIBRARY)
        # The library does not depend on the Python version, only on the platform
        build_data["pure_python"] = False
        build_data["tag"] = f"py3-none-{platform_tag()}"


def platform_tag() -> str:
    # A universal macOS Python reports universal2, but cargo only builds for the current architecture
    name = sysconfig.get_platform().replace("universal2", platform.machine())
    return name.replace("-", "_").replace(".", "_")


def fetch_source(directory: Path, upstream: dict):
    """Downloads the sources without the more than 1 GB of models in the repository."""
    marker = directory / ".commit"
    is_sdist = (directory / "Cargo.toml").exists() and not (directory / ".git").exists()
    if is_sdist or (marker.exists() and marker.read_text() == upstream["commit"]):
        return

    def git(*arguments):
        subprocess.run(["git", *arguments], cwd=directory, check=True)

    shutil.rmtree(directory / ".git", ignore_errors=True)
    directory.mkdir(exist_ok=True)
    git("init", "-q")
    git("remote", "add", "origin", f"https://github.com/{upstream['repository']}.git")
    git("sparse-checkout", "set", "--no-cone", "/Cargo.toml", "/LICENSE", "/include/", "/src/")
    git("fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", upstream["commit"])
    git("checkout", "-q", "--force", "FETCH_HEAD")
    marker.write_text(upstream["commit"])
