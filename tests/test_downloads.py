import gzip
import hashlib
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from tinytranslate import DownloadError, downloads
from tinytranslate.downloads import default_model_dir, fetch_model

CONTENT = b"weights" * 1000
COMPRESSED = gzip.compress(CONTENT)


@pytest.fixture
def requests(monkeypatch):
    paths = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            paths.append(self.path)
            found = self.path == "/models/en.ttpack.gz"
            self.send_response(200 if found else 404)
            self.end_headers()
            self.wfile.write(COMPRESSED if found else b"")

        def log_message(self, *arguments):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("TINYTRANSLATE_MODEL_URL", f"http://127.0.0.1:{server.server_port}/models/")
    yield paths
    server.shutdown()
    server.server_close()


def test_downloads_once(requests, tmp_path, monkeypatch):
    monkeypatch.setitem(downloads.MODEL_FILES, "en.ttpack", hashlib.sha256(COMPRESSED).hexdigest())
    for _ in range(2):
        assert fetch_model("en.ttpack", tmp_path / "new").read_bytes() == CONTENT
    assert len(requests) == 1


@pytest.mark.parametrize(("name", "message"), [("en.ttpack", "checksum"), ("tr.ttpack", "404")])
def test_failure_leaves_nothing_behind(requests, tmp_path, name, message):
    with pytest.raises(DownloadError, match=message):
        fetch_model(name, tmp_path)
    assert [path for path in tmp_path.rglob("*") if path.is_file()] == []


def test_model_dir(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    assert default_model_dir() == tmp_path / "tinytranslate"
