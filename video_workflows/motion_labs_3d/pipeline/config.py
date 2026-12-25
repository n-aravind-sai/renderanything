"""Configuration, aspect-ratio presets, and external tool discovery for the 3D+ComfyUI pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import shutil
from typing import Any


WORKSPACE_ROOT = Path(__file__).resolve().parents[3]


def find_raea() -> str:
    override = os.getenv("RAEA_EXE")
    exe = Path(override) if override else Path(shutil.which("raea") or Path.home() / ".raea/bin/raea.exe")
    if not exe.is_file():
        raise FileNotFoundError("Set RAEA_EXE to the Raea executable or add raea to PATH.")
    return str(exe.resolve())


def kokoro_dir() -> Path:
    if os.getenv("KOKORO_DIR"):
        return Path(os.environ["KOKORO_DIR"]).expanduser()
    local = Path(os.getenv("LOCALAPPDATA", Path.home())) / "RenderAnything" / "kokoro"
    # Desktop sandboxes may redirect LOCALAPPDATA away from the user's model cache.
    user = Path.home() / "AppData" / "Local" / "RenderAnything" / "kokoro"
    return user if not local.exists() and user.exists() else local


def whisper_model(voice: dict) -> str:
    model = str(voice.get("whisper_model", "small.en"))
    if model == "small.en" and os.getenv("MOTION_LAB_WHISPER_DIR"):
        return os.environ["MOTION_LAB_WHISPER_DIR"]
    return model


ASPECT_PRESETS: dict[str, dict[str, Any]] = {
    "9:16": {
        "width": 1080,
        "height": 1920,
        "comfy_width": 544,
        "comfy_height": 960,
        "caption_margin_v": 340,
        "caption_font_size": 52,
    },
    "16:9": {
        "width": 1920,
        "height": 1080,
        "comfy_width": 960,
        "comfy_height": 544,
        "caption_margin_v": 72,
        "caption_font_size": 48,
    },
}


@dataclass(frozen=True)
class ToolchainPaths:
    ffmpeg_exe: Path
    comfy_dir: Path
    comfy_python: Path
    kokoro_dir: Path
    sfx_kit_dir: Path


def discover_toolchain() -> ToolchainPaths:
    """Resolve paths without requiring tools that this stage does not use."""
    comfy_dir = Path(os.getenv("COMFYUI_DIR", WORKSPACE_ROOT / "comfyui" / "ComfyUI"))
    return ToolchainPaths(
        ffmpeg_exe=Path(shutil.which("ffmpeg") or "ffmpeg"),
        comfy_dir=comfy_dir,
        comfy_python=Path(os.getenv("COMFYUI_PYTHON", comfy_dir.parent / ".venv/Scripts/python.exe")),
        kokoro_dir=kokoro_dir(),
        sfx_kit_dir=Path(os.getenv("SFX_KIT_DIR", WORKSPACE_ROOT / "sfx-kit")),
    )


@dataclass
class JobSpec:
    """Validated pipeline job configuration loaded from a JSON file."""

    job_dir: Path
    name: str
    aspect: str
    fps: int
    width: int
    height: int
    comfy_width: int
    comfy_height: int
    work_dir: Path
    output_mp4: Path
    burn_captions: bool
    caption_margin_v: int
    caption_font_size: int
    voice: dict[str, Any]
    beats: list[dict[str, Any]]
    sfx_events: list[dict[str, Any]]
    music: dict[str, Any]
    scene: dict[str, Any]
    comfy: dict[str, Any]
    raw: dict[str, Any] = field(repr=False)

    @classmethod
    def from_file(cls, path: Path | str) -> "JobSpec":
        job_path = Path(path).resolve()
        data = json.loads(job_path.read_text(encoding="utf-8-sig"))

        name = str(data.get("name") or job_path.stem)
        aspect = str(data.get("aspect", "9:16"))
        if aspect not in ASPECT_PRESETS:
            raise ValueError(f"Unsupported aspect {aspect!r}; expected one of {tuple(ASPECT_PRESETS)}")
        preset = ASPECT_PRESETS[aspect]

        fps = int(data.get("fps", 30))
        width = int(data.get("width", preset["width"]))
        height = int(data.get("height", preset["height"]))
        comfy_width = int(data.get("comfy", {}).get("width", preset["comfy_width"]))
        comfy_height = int(data.get("comfy", {}).get("height", preset["comfy_height"]))

        default_work = WORKSPACE_ROOT / "out" / "pipeline" / name
        work_raw = data.get("work_dir")
        work_dir = (job_path.parent / work_raw).resolve() if work_raw else default_work

        out_raw = data.get("output_mp4")
        output_mp4 = (job_path.parent / out_raw).resolve() if out_raw else (work_dir / f"{name}.mp4")

        captions_cfg = data.get("captions", {})
        burn_captions = bool(captions_cfg.get("burn_in", True))
        caption_margin_v = int(captions_cfg.get("margin_v", preset["caption_margin_v"]))
        caption_font_size = int(captions_cfg.get("font_size", preset["caption_font_size"]))

        beats = list(data.get("beats", []))
        if not beats:
            raise ValueError(f"{job_path}: 'beats' must contain at least one beat")

        scene_cfg = dict(data.get("scene", {}))
        for key in ("script_path", "blend_path"):
            if scene_cfg.get(key):
                p = Path(scene_cfg[key])
                if not p.is_absolute():
                    p = (job_path.parent / p).resolve()
                scene_cfg[key] = str(p)
        data["scene"] = scene_cfg

        return cls(
            job_dir=job_path.parent,
            name=name,
            aspect=aspect,
            fps=fps,
            width=width,
            height=height,
            comfy_width=comfy_width,
            comfy_height=comfy_height,
            work_dir=work_dir,
            output_mp4=output_mp4,
            burn_captions=burn_captions,
            caption_margin_v=caption_margin_v,
            caption_font_size=caption_font_size,
            voice=dict(data.get("voice", {})),
            beats=beats,
            sfx_events=list(data.get("sfx_events", [])),
            music=dict(data.get("music", {})),
            scene=scene_cfg,
            comfy=dict(data.get("comfy", {})),
            raw=data,
        )
