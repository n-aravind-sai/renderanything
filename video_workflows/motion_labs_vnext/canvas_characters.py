"""Render transparent character frames in Chrome before composing the pixel scene."""

from base64 import b64decode
from io import BytesIO
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from typing import NamedTuple

from PIL import Image

from layout_constants import CANVAS_SCALE as SCALE
from picture_vnext import SCENES, visual_beats


class CanvasLayer(NamedTuple):
    x: int
    y: int
    png: bytes
    scale: int = SCALE

    def open(self):
        return Image.open(BytesIO(self.png))


def capture_characters(story, frames=None):
    scene = SCENES[story["mechanism"]]
    pose_at = getattr(scene, "character_poses", None)
    if pose_at is None:
        return {}
    selected = None if frames is None else set(frames)
    poses = {}
    for beat in visual_beats(story):
        for frame in range(beat["frame"], beat["stop"]):
            if selected is None or frame in selected:
                cast = pose_at(beat, frame)
                if cast:
                    poses[frame] = cast
    if not poses:
        return {}

    script = Path(__file__).with_name("flood_gate_character.js")
    width, height = scene.DRAW_SIZE
    return capture_pose_layers(poses, width, height, getattr(scene, "CHARACTER_SCALE", SCALE), script)


def capture_pose_layers(poses, width, height, scale, source):
    candidates = (
        os.environ.get("CHROME"), shutil.which("chrome"), shutil.which("google-chrome"),
        shutil.which("chromium"), "C:/Program Files/Google/Chrome/Application/chrome.exe",
        "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
    )
    browser = next((path for path in candidates if path and Path(path).is_file()), None)
    if not browser:
        raise ValueError("Set CHROME to a Chrome or Chromium executable to render character layers.")
    script = source.read_text(encoding="utf-8")

    layers = {}
    items = list(poses.items())
    batch_size = 32 if Path(browser).stem.casefold() == 'msedge' else 160
    with tempfile.TemporaryDirectory(prefix="motion-labs-canvas-", ignore_cleanup_errors=True) as directory:
        scratch = Path(directory)
        document = scratch / "characters.html"
        # Bound Chrome's DOM dump size. Each PNG is kept compressed until the frame needs it.
        for start in range(0, len(items), batch_size):
            batch = dict(items[start:start + batch_size])
            document.write_text(
                '<!doctype html><meta charset="utf-8"><pre id="layers"></pre><script>\n'
                + script + '\nconst poses = ' + json.dumps(batch, separators=(",", ":")) + ';\n'
                + 'const output = document.getElementById("layers");\ntry {\n'
                + 'const layers = Object.entries(poses).map(([frame, pose]) => '
                + f'[frame, ...renderCharacter({width}, {height}, {scale}, pose)]);\n'
                + 'output.textContent = JSON.stringify(layers);\n'
                + '} catch (error) { output.textContent = error.message; }\n</script>',
                encoding="utf-8",
            )
            dom_file, log_file = scratch / "dom.html", scratch / "browser.log"
            with dom_file.open("wb") as dom, log_file.open("wb") as log:
                # Browser child processes can retain inherited Windows pipe handles.
                result = subprocess.run(
                    [browser, "--headless=new", "--disable-gpu", "--disable-background-networking", "--no-first-run",
                     f"--user-data-dir={scratch / f'profile-{start}'}", "--dump-dom", document.as_uri()],
                    stdout=dom, stderr=log, timeout=45, check=False,
                )
            output = dom_file.read_text(encoding="utf-8", errors="replace")
            match = re.search(r'<pre id="layers">(\[.+?\])</pre>', output)
            if result.returncode or match is None:
                detail = re.search(r'<pre id="layers">([^<]*)</pre>', output)
                log = log_file.read_text(encoding="utf-8", errors="replace").strip()
                message = detail[1] if detail and detail[1] else log.splitlines()[-1:]
                raise ValueError(f"Canvas 2D character capture failed in {Path(browser).name}. {message}")
            for frame, x, y, png in json.loads(match.group(1)):
                layer = CanvasLayer(x, y, b64decode(png), scale)
                with layer.open() as image:
                    if (image.mode != "RGBA" or min(x, y) < 0 or x + image.width > width * scale
                            or y + image.height > height * scale):
                        raise ValueError(f"Invalid transparent character frame {frame}.")
                layers[int(frame)] = layer
    if layers.keys() != poses.keys():
        raise ValueError("Canvas 2D capture did not return every requested character frame.")
    return layers
