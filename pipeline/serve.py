"""Show the finished page from site/ in the browser, on this computer only.

Run it from the project folder, after npm run build in web/. Stop it with Ctrl+C:

    python -m pipeline.serve              # http://127.0.0.1:8002
    python -m pipeline.serve --port 8003
"""

import argparse
import functools
import http.server
import os
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent / "site"


class PageHandler(http.server.SimpleHTTPRequestHandler):
    """Sends the files of the page to the browser."""

    # Some Windows computers have .js registered as plain text, and a browser refuses to run that.
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript"}

    def end_headers(self) -> None:
        # Show a new build at once.
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()


class PageServer(http.server.ThreadingHTTPServer):
    # On Windows this option would let two servers share a port.
    allow_reuse_address = os.name != "nt"


def page_server(port: int, folder: Path = SITE) -> PageServer:
    """Return a web server for `folder`. Port 0 takes a free one."""
    if not (folder / "index.html").is_file():
        raise SystemExit(f"There is no page in {folder} yet. Run npm ci and npm run build in web/ first.")
    try:
        return PageServer(("127.0.0.1", port), functools.partial(PageHandler, directory=str(folder)))
    except OSError:
        raise SystemExit(f"Port {port} is in use. Stop the other program, or add --port {port + 1}.") from None


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description="Show the finished page in the browser.")
    parser.add_argument("--port", type=int, default=8002)
    with page_server(parser.parse_args(argv).port) as server:
        print(f"Open http://127.0.0.1:{server.server_port} (stop with Ctrl+C)", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
