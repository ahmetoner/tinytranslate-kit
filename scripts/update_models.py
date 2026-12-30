"""
Points models.json, and so also the library that hatch_build.py builds, at the commit checked out in a clone.

    git clone --depth 1 https://github.com/dkaraush/tinytranslate.git /tmp/tinytranslate
    uv run scripts/update_models.py /tmp/tinytranslate

For new languages, also add their names to languages.py. The variants there belong to ctrl_mask_for_locale() in lib.rs.
"""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

MANIFEST = Path(__file__).resolve().parents[1] / "src" / "tinytranslate" / "models.json"


def main():
    clone = Path(sys.argv[1])
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=clone, check=True, capture_output=True, text=True
    ).stdout.strip()
    files = {
        path.name.removesuffix(".gz"): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted((clone / "models").glob("*.ttpack.gz"))
    }
    manifest = {"repository": "dkaraush/tinytranslate", "commit": commit, "files": files}
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Updated {len(files)} files to commit {commit}")


if __name__ == "__main__":
    main()
