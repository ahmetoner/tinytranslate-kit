import hashlib
import http.client
import json
import logging
import os
import tempfile
import time
import zlib
from pathlib import Path
from urllib.request import Request, urlopen

logger = logging.getLogger(__name__)

# The files and their checksums belong to the TinyTranslate commit that hatch_build.py builds
_MANIFEST = json.loads(Path(__file__).with_name("models.json").read_text(encoding="utf-8"))
_COMMIT, MODEL_FILES = _MANIFEST["commit"], _MANIFEST["files"]
_DEFAULT_URL = f"https://raw.githubusercontent.com/{_MANIFEST['repository']}/{_COMMIT}/models"


class DownloadError(RuntimeError):
    """A model file is not cached and could not be downloaded."""


def default_model_dir() -> Path:
    """$XDG_CACHE_HOME/tinytranslate, by default ~/.cache/tinytranslate."""
    return Path(os.getenv("XDG_CACHE_HOME") or Path.home() / ".cache") / "tinytranslate"


def fetch_model(name: str, model_dir: Path) -> Path:
    """Returns the path of a model file, downloading it first if it is not cached."""
    path = model_dir / _COMMIT[:12] / name
    if path.exists():
        return path
    base_url = (os.getenv("TINYTRANSLATE_MODEL_URL") or _DEFAULT_URL).rstrip("/")
    logger.info("Downloading %s...", name)
    start = time.time()
    try:
        _download(f"{base_url}/{name}.gz", path, MODEL_FILES[name])
    except (OSError, http.client.HTTPException, zlib.error) as e:
        raise DownloadError(f"Could not download the model {name}: {e}") from e
    logger.info("Downloaded %s in %.1fs", name, time.time() - start)
    return path


def _download(url: str, path: Path, sha256: str):
    """Decompresses the file while downloading it. The checksum is that of the compressed file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256()
    decompressor = zlib.decompressobj(wbits=zlib.MAX_WBITS | 16)
    # A temporary file that is renamed at the end, so an interrupted download never looks like a model
    descriptor, temporary = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with (
            os.fdopen(descriptor, "wb") as output,
            urlopen(Request(url, headers={"User-Agent": "tinytranslate-python"}), timeout=30) as response,
        ):
            while chunk := response.read(1 << 20):
                digest.update(chunk)
                output.write(decompressor.decompress(chunk))
            output.write(decompressor.flush())
        if digest.hexdigest() != sha256:
            raise OSError("the checksum of the downloaded file does not match")
        os.chmod(temporary, 0o644)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)
