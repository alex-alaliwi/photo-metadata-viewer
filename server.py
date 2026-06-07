#!/usr/bin/env python3
import base64, http.server, json, os, urllib.parse, sys, io, threading, webbrowser
from pathlib import Path

try:
    import pillow_heif
    from PIL import Image
    pillow_heif.register_heif_opener()
    HAS_HEIF = True
except ImportError:
    HAS_HEIF = False

PORT = int(os.environ.get("PORT", 8787))
ROOT = Path(__file__).parent
IS_LOCAL = os.environ.get("RENDER") is None


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def send_json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", len(body))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path in ("/", "/index.html"):
            self._serve_file(ROOT / "index.html", "text/html")
        elif path == "/status":
            self.send_json(200, {"heif": HAS_HEIF})
        else:
            self.send_response(404)
            self.end_headers()

    def _serve_file(self, fpath, content_type):
        data = fpath.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", len(data))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if self.path != "/convert-heic":
            self.send_json(404, {"error": "not found"})
            return

        if not HAS_HEIF:
            self.send_json(500, {"error": "HEIC support unavailable. Run: pip install pillow pillow-heif"})
            return

        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)

        try:
            img = Image.open(io.BytesIO(body))
            exif_bytes = img.info.get("exif", b"")
            out = io.BytesIO()
            img.save(out, format="JPEG", quality=90, exif=exif_bytes)
            jpeg_bytes = out.getvalue()
        except Exception as e:
            self.send_json(500, {"error": f"Conversion failed: {e}"})
            return

        # EXIF is preserved in the JPEG — exif-js reads it client-side
        self.send_json(200, {
            "jpeg": base64.b64encode(jpeg_bytes).decode(),
            "exif": {},
            "exiftool": False,
        })


if __name__ == "__main__":
    if not HAS_HEIF:
        print("Warning: pillow-heif not installed — HEIC files won't be supported.")
        print("  Fix: pip install pillow pillow-heif")

    try:
        server = http.server.HTTPServer(("0.0.0.0", PORT), Handler)
    except OSError:
        print(f"Error: port {PORT} is already in use.", file=sys.stderr)
        sys.exit(1)

    url = f"http://localhost:{PORT}"
    print(f"Photo Metadata Viewer → {url}")

    if IS_LOCAL:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()

    server.serve_forever()
