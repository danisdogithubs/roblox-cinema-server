from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
import subprocess
import base64
import json
import os

WIDTH = 200
HEIGHT = 150
FPS = 12
VIDEO_FILE = "movie.mp4"
FRAME_SIZE = WIDTH * HEIGHT * 4

class VideoHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        query = parse_qs(urlparse(self.path).query)
        try:
            second = max(0, int(query.get("second", ["0"])[0]))
        except ValueError:
            second = 0

        # Jump straight to the requested second and extract 1 second (12 frames)
        cmd = [
            "ffmpeg",
            "-ss", str(second),
            "-i", VIDEO_FILE,
            "-t", "1",
            "-vf", f"fps={FPS},scale={WIDTH}:{HEIGHT}",
            "-f", "image2pipe",
            "-pix_fmt", "rgba",
            "-vcodec", "rawvideo",
            "-"
        ]
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        raw_all = result.stdout

        frames = []
        for i in range(0, len(raw_all) - FRAME_SIZE + 1, FRAME_SIZE):
            chunk = raw_all[i:i + FRAME_SIZE]
            frames.append(base64.b64encode(chunk).decode("ascii"))

        if not frames:
            self.send_response(204)  # Movie ended -> Roblox loops back to 0
            self.end_headers()
            return

        payload = json.dumps(frames).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, format, *args):
        return

port = int(os.environ.get("PORT", 5000))
print(f"Cloud video server running on port {port}...")
HTTPServer(("0.0.0.0", port), VideoHandler).serve_forever()

