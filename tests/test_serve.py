"""Tests for pipeline.serve: the small web server for the finished page."""

import mimetypes
import threading
import urllib.request

import pytest

from pipeline.serve import page_server


@pytest.fixture
def site(tmp_path):
    (tmp_path / "index.html").write_text("<h1>US housing</h1>", encoding="utf-8")
    (tmp_path / "page.js").write_text("let a = 1", encoding="utf-8")
    return tmp_path


def test_javascript_has_the_right_type_even_when_windows_says_plain_text(site, monkeypatch):
    monkeypatch.setattr(mimetypes, "guess_type", lambda *args, **kwargs: ("text/plain", None))
    with page_server(0, site) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(f"http://127.0.0.1:{server.server_port}/page.js") as response:
            assert response.headers["Content-Type"] == "text/javascript"
        server.shutdown()


def test_without_a_build_it_says_what_to_do(tmp_path):
    with pytest.raises(SystemExit, match="npm run build"):
        page_server(0, tmp_path)


def test_a_used_port_is_explained(site):
    with page_server(0, site) as server:
        with pytest.raises(SystemExit, match="in use"):
            page_server(server.server_port, site)
