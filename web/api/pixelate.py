"""Same-origin photo processor for Vercel's Python runtime."""
import io
import json
import threading
from email.parser import BytesParser
from email.policy import default
from http.server import BaseHTTPRequestHandler

from PIL import Image, ImageOps
from processor.photo import customize

processing = threading.Lock()


class handler(BaseHTTPRequestHandler):
    def respond(self, status, result):
        body = json.dumps(result).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 4400000:
                return self.respond(413, {"error": "File too large"})
            header = "Content-Type: " + self.headers.get("Content-Type", "") + "\r\n\r\n"
            message = BytesParser(policy=default).parsebytes(header.encode() + self.rfile.read(size))
            data = next(part.get_payload(decode=True) for part in message.iter_parts()
                        if part.get_param("name", header="content-disposition") == "photo")
            with Image.open(io.BytesIO(data), formats=["JPEG", "PNG", "WEBP"]) as image:
                if max(image.size) > 2048 or min(image.size) < 16:
                    raise ValueError("Unsupported dimensions")
                photo = ImageOps.exif_transpose(image).convert("RGB")
        except (OSError, StopIteration, TypeError, ValueError, Image.DecompressionBombError):
            return self.respond(400, {"error": "Choose a readable photo"})
        try:
            with processing:
                result = customize(photo)
        except Exception as error:
            print("Processing failed", type(error).__name__)
            return self.respond(503, {"error": "Try again shortly"})
        self.respond(200, result)
