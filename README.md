# Photo Metadata Viewer

Upload a photo or take one with your webcam — the app shows everything embedded in the image: camera model, lens, aperture, shutter speed, ISO, GPS location, and more.

## Run it

```bash
python3 server.py
```

That's it. The browser opens automatically at `http://localhost:8787`.

> Requires macOS (uses the built-in `sips` tool for iPhone HEIC photos).  
> For full metadata on HEIC files: `brew install exiftool`

## What it does

**Upload any image** (drag & drop or file picker)
- JPEG / PNG — metadata extracted directly in the browser, no server needed
- HEIC (iPhone photos) — converted server-side using macOS's native codec, full EXIF preserved

**Take a photo with your webcam**
- Live camera viewfinder with a shutter button
- Captures device info (resolution, frame rate, facing mode, zoom, focus mode)
- Prompts for location permission — attaches GPS coordinates to the photo if you allow it

**Metadata shown**
- File name, type, size, dimensions, megapixels
- Date taken, camera make/model, lens, aperture, shutter speed, ISO, focal length
- GPS coordinates with an Open in Maps link
- Webcam: device label, frame rate, resolution, facing mode, and more

## How it works

```
iPhone HEIC  ──►  server.py (sips + exiftool)  ──►  JPEG + EXIF ──┐
JPEG / PNG   ──►  exif-js (browser)             ──►  EXIF tags   ──┼──►  index.html
Webcam       ──►  getUserMedia + canvas          ──►  device meta ──┘
                  + Geolocation API               ──►  GPS coords
```

## Files

```
index.html   the app
server.py    handles HEIC conversion (python3 server.py to start)
```
