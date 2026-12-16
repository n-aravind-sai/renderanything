"""Compile a Reverse Decision branching story spec into a linear timeline for voice, audio, and Raea 3D."""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any


REWIND_FRAMES = 45


def resolve_branch_id(job_raw: dict[str, Any], branch_id: str | None = None) -> str | None:
    """Resolve the active branch key from CLI override or story.decision_fork.default_branch."""
    story = job_raw.get("story")
    if not isinstance(story, dict):
        return None
    branches = story.get("branches") or {}
    if not branches:
        return None
    chosen = branch_id or story.get("decision_fork", {}).get("default_branch") or next(iter(branches))
    if chosen not in branches:
        raise KeyError(f"Unknown branch {chosen!r}; available branches: {list(branches)}")
    return chosen


def compile_story_beats(
    job_raw: dict[str, Any],
    *,
    mode: str = "full_rewind",
    branch_id: str | None = None,
    fps: int = 30,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """
    Flatten a branching `story` spec into ordered audio/visual beats plus fork metadata.

    Modes:
      - full_rewind:    shared_prefix -> decision_fork (options) -> 45-frame rewind -> branches[branch_id]
      - branch_rebuild: shared_prefix -> decision_fork (short lock) -> branches[branch_id]
    """
    if mode not in ("full_rewind", "branch_rebuild"):
        raise ValueError(f"Unsupported story mode {mode!r}; expected 'full_rewind' or 'branch_rebuild'")

    story = job_raw.get("story")
    if not isinstance(story, dict):
        beats = [dict(b) for b in job_raw.get("beats", [])]
        if not beats:
            raise ValueError("Job must define either 'story' or non-empty 'beats'")
        return beats, {"mode": "linear", "branch_id": None, "fork_beat_id": None, "options": []}

    chosen = resolve_branch_id(job_raw, branch_id)
    if chosen is None:
        raise ValueError("story.branches must define at least one branch")

    shared_prefix = [copy.deepcopy(b) for b in story.get("shared_prefix", [])]
    if not shared_prefix:
        raise ValueError("story.shared_prefix must contain at least one beat before the decision fork")

    fork_cfg = copy.deepcopy(story.get("decision_fork", {}))
    options = list(fork_cfg.get("options", []))
    branch_cfg = copy.deepcopy(story["branches"][chosen])
    branch_beats = [copy.deepcopy(b) for b in branch_cfg.get("beats", [])]
    if not branch_beats:
        raise ValueError(f"Branch {chosen!r} has no beats")

    fork_beat_id = str(fork_cfg.get("id", "decision_fork"))
    rewind_beat_id = str(fork_cfg.get("rewind_id", "rewind_to_decision"))

    compiled: list[dict[str, Any]] = []
    for idx, beat in enumerate(shared_prefix):
        beat.setdefault("id", f"prefix_{idx}")
        beat["phase"] = "prefix"
        compiled.append(beat)

    # Fork prompt beat: displays interactive decision cards on top of the frozen fork framing.
    last_prefix = shared_prefix[-1]
    fork_actors = copy.deepcopy(fork_cfg.get("actors", last_prefix.get("actors", {})))
    fork_props = copy.deepcopy(fork_cfg.get("props", last_prefix.get("props", {})))
    fork_camera = copy.deepcopy(fork_cfg.get("camera", last_prefix.get("camera")))

    if mode == "full_rewind":
        prompt_text = str(fork_cfg.get("prompt_narration", "What if we change this one decision?")).strip()
        compiled.append(
            {
                "id": fork_beat_id,
                "phase": "decision_fork",
                "narration": prompt_text,
                "min_sec": float(fork_cfg.get("min_sec", 2.2)),
                "pad_after_sec": float(fork_cfg.get("pad_after_sec", 0.12)),
                "camera": fork_camera,
                "actors": fork_actors,
                "props": fork_props,
                "show_options": True,
                "selected_option": chosen,
                "title_banner": fork_cfg.get("title", "CHANGE 1 DECISION"),
            }
        )

        # Exact 45-frame rewind transition back to the fork state.
        rewind_sec = REWIND_FRAMES / float(fps)
        rewind_actors = copy.deepcopy(fork_cfg.get("rewind_actors", fork_actors))
        for actor_state in rewind_actors.values():
            if isinstance(actor_state, dict):
                actor_state["reverse"] = True
        compiled.append(
            {
                "id": rewind_beat_id,
                "phase": "rewind",
                "narration": str(fork_cfg.get("rewind_narration", "")).strip(),
                "min_sec": rewind_sec,
                "exact_frames": REWIND_FRAMES,
                "pad_after_sec": 0.0,
                "camera": fork_cfg.get("rewind_camera", fork_camera),
                "actors": rewind_actors,
                "props": fork_props,
                "show_options": True,
                "selected_option": chosen,
                "rewind_fx": True,
                "title_banner": fork_cfg.get("rewind_banner", "REBUILDING TIMELINE"),
            }
        )
    else:
        # branch_rebuild mode: brief decision lock-in beat before executing the rebuilt branch.
        lock_text = str(
            branch_cfg.get("lock_narration")
            or fork_cfg.get("branch_lock_narration")
            or f"Decision changed: {branch_cfg.get('label', chosen)}."
        ).strip()
        compiled.append(
            {
                "id": fork_beat_id,
                "phase": "branch_lock",
                "narration": lock_text,
                "min_sec": float(fork_cfg.get("branch_lock_min_sec", 1.2)),
                "pad_after_sec": 0.1,
                "camera": fork_camera,
                "actors": fork_actors,
                "props": fork_props,
                "show_options": True,
                "selected_option": chosen,
                "title_banner": fork_cfg.get("branch_lock_title", "NEW TIMELINE"),
            }
        )

    for idx, beat in enumerate(branch_beats):
        beat.setdefault("id", f"{chosen}_{idx}")
        beat["phase"] = "branch"
        compiled.append(beat)

    meta = {
        "mode": mode,
        "branch_id": chosen,
        "branch_label": branch_cfg.get("label", chosen),
        "fork_beat_id": fork_beat_id,
        "rewind_beat_id": rewind_beat_id if mode == "full_rewind" else None,
        "options": options,
        "fork_title": fork_cfg.get("title", "CHANGE 1 DECISION"),
    }
    return compiled, meta


def merge_branch_sfx(job_raw: dict[str, Any], *, mode: str, branch_id: str | None) -> list[dict[str, Any]]:
    """Collect shared SFX events + optional fork/rewind cues + chosen branch SFX events."""
    events = [dict(ev) for ev in job_raw.get("sfx_events", [])]
    story = job_raw.get("story")
    if not isinstance(story, dict):
        return events

    fork_cfg = story.get("decision_fork", {})
    if mode == "full_rewind":
        for ev in fork_cfg.get("sfx_events", []):
            events.append(dict(ev))
    else:
        for ev in fork_cfg.get("branch_lock_sfx_events", []):
            events.append(dict(ev))

    if branch_id and branch_id in (story.get("branches") or {}):
        for ev in story["branches"][branch_id].get("sfx_events", []):
            events.append(dict(ev))
    return events


def attach_visual_timing(
    compiled_beats: list[dict[str, Any]],
    timing: dict[str, Any],
    fps: int,
) -> list[dict[str, Any]]:
    """Merge audio timing boundaries (`start_frame`, `end_frame`) onto the compiled visual beat objects."""
    timing_by_id = {b["id"]: b for b in timing.get("beats", [])}
    total_frames = int(timing["frame_count"])
    visual_beats: list[dict[str, Any]] = []

    for idx, beat in enumerate(compiled_beats):
        bid = beat["id"]
        tinfo = timing_by_id.get(bid, {})
        start_f = int(tinfo.get("start_frame", 0))
        end_f = int(tinfo.get("end_frame", total_frames if idx == len(compiled_beats) - 1 else start_f + 30))
        if idx == len(compiled_beats) - 1:
            end_f = total_frames
        entry = {
            "id": bid,
            "phase": beat.get("phase", "linear"),
            "startFrame": start_f,
            "endFrame": max(start_f + 1, end_f),
            "startSec": round(start_f / fps, 4),
            "endSec": round(max(start_f + 1, end_f) / fps, 4),
            "camera": beat.get("camera"),
            "actors": beat.get("actors", {}),
            "props": beat.get("props", {}),
            "showOptions": bool(beat.get("show_options", False)),
            "selectedOption": beat.get("selected_option"),
            "rewindFx": bool(beat.get("rewind_fx", False)),
            "titleBanner": beat.get("title_banner"),
            "callout": beat.get("callout"),
        }
        visual_beats.append(entry)

    return visual_beats
