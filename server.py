#!/usr/bin/env python3
import base64, http.server, json, os, subprocess, tempfile, urllib.parse, shutil, sys, webbrowser, threading
from pathlib import Path

PORT = 8787
ROOT = Path(__file__).parent

def find_exiftool():
    # Check common Homebrew paths explicitly in case PATH is restricted
    for candidate in [shutil.which("exiftool"), "/usr/local/bin/exiftool", "/opt/homebrew/bin/exiftool"]:
        if candidate and Path(candidate).exists():
            return candidate
    return None

EXIFTOOL = find_exiftool()


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass  # silence per-request noise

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
            self.send_json(200, {"exiftool": HAS_EXIFTOOL})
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

        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)

        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "input.heic")
            dst = os.path.join(tmp, "output.jpg")
            Path(src).write_bytes(body)

            result = subprocess.run(
                ["sips", "-s", "format", "jpeg", "-s", "formatOptions", "90", src, "--out", dst],
                capture_output=True, text=True
            )
            if result.returncode != 0 or not os.path.exists(dst):
                self.send_json(500, {"error": result.stderr.strip() or "sips conversion failed"})
                return

            jpeg_bytes = Path(dst).read_bytes()
            exif = {}

            if EXIFTOOL:
                r = subprocess.run(
                    [EXIFTOOL, "-json", "-c", "%.6f", src],
                    capture_output=True, text=True
                )
                if r.returncode == 0:
                    try:
                        raw = json.loads(r.stdout)[0]
                        want = {
                            "DateTimeOriginal": "Date taken",
                            "Make": "Camera make",
                            "Model": "Camera model",
                            "LensModel": "Lens",
                            "FNumber": "Aperture",
                            "ExposureTime": "Shutter speed",
                            "ISO": "ISO",
                            "FocalLength": "Focal length",
                            "Flash": "Flash",
                            "GPSLatitude": "GPS latitude",
                            "GPSLongitude": "GPS longitude",
                            "GPSAltitude": "GPS altitude",
                            "Software": "Software",
                            "Orientation": "Orientation",
                        }
                        for k, label in want.items():
                            if k in raw:
                                exif[label] = str(raw[k])
                    except Exception:
                        pass

        self.send_json(200, {
            "jpeg": base64.b64encode(jpeg_bytes).decode(),
            "exif": exif,
            "exiftool": bool(EXIFTOOL),
        })


if __name__ == "__main__":
    if not shutil.which("sips"):
        print("Error: requires macOS (sips not found).", file=sys.stderr)
        sys.exit(1)

    try:
        server = http.server.HTTPServer(("", PORT), Handler)
    except OSError:
        print(f"Error: port {PORT} is already in use. Is the server already running?", file=sys.stderr)
        print(f"  Try: open http://localhost:{PORT}", file=sys.stderr)
        sys.exit(1)

    url = f"http://localhost:{PORT}"
    print(f"Photo Metadata Viewer running at {url}")
    if not EXIFTOOL:
        print("  Note: install exiftool for full HEIC metadata  →  brew install exiftool")

    threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    server.serve_forever()
