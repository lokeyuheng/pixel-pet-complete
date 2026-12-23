"""Serve the built meadow and its photo endpoint on this computer."""
import json
from urllib.request import urlopen
import subprocess
import sys
import webbrowser
from email import policy
from email.parser import BytesParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent / "source"
SITE = ROOT / "frontend" / "dist"
ADDRESS = ("127.0.0.1", 5188)
URL = "http://%s:%s" % ADDRESS
processing = Lock()


class Meadow(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(SITE), **kwargs)

    def do_POST(self):
        if self.path != "/api/pixelate" or self.headers.get("Origin") != URL:
            self.send_error(403)
            return
        size = int(self.headers.get("Content-Length", 0))
        if not 0 < size <= 24 * 1024 * 1024:
            self.send_error(413)
            return
        header = "Content-Type: " + self.headers.get("Content-Type", "") + "\r\n\r\n"
        message = BytesParser(policy=policy.default).parsebytes(header.encode() + self.rfile.read(size))
        image = next((part.get_payload(decode=True) for part in message.iter_parts()
                      if part.get_param("name", header="content-disposition") == "photo"), None)
        if not image:
            self.send_error(400)
            return
        try:
            with processing:
                result = subprocess.run([sys.executable, "-B", "photo.py"], input=image,
                                        cwd=SOURCE, stdout=subprocess.PIPE, timeout=120, check=True)
            data = json.loads(result.stdout)
        except subprocess.CalledProcessError:
            self.send_error(400)
            return
        except (ValueError, subprocess.TimeoutExpired, OSError):
            self.send_error(503)
            return
        payload = json.dumps(data).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


if __name__ == "__main__":
    try:
        server = ThreadingHTTPServer(ADDRESS, Meadow)
    except OSError:
        with urlopen(URL, timeout=2) as response:
            if b'<title>Pixel Pet</title>' not in response.read(2048):
                raise
        if "--headless" not in sys.argv:
            webbrowser.open(URL)
        sys.exit(0)
    with server:
        print("Pixel Pet is running at", URL, flush=True)
        if "--headless" not in sys.argv:
            webbrowser.open(URL)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
