"""Check Motion LAB production requirements and advise on estimated narration pacing."""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path
import re
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
HOOKSCORE_PY = ROOT / ".agents" / "skills" / "yt-script" / "hookscore.py"
# https://support.google.com/youtube/answer/15424877 — enforced on actual timing by three_pipeline.
SHORT_MAX_SECONDS = 180
SHORT_VOICE = {
    "engine": "kokoro",
    "name": "motionlab_bru",
    "speed": 1.22,
    "continuous": True,
    "continuous_split_hook": False,
    "eq": "crisp",
}
SHORT_VOICE_TIGHTEN = {"gap_sec": 0.11, "tail_sec": 0.06, "min_run_sec": 0.22}


def _load_hookscore():
    if not HOOKSCORE_PY.is_file():
        return None
    spec = importlib.util.spec_from_file_location("yt_script_hookscore", HOOKSCORE_PY)
    if spec is None or spec.loader is None:
        return None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


DEFINITION_OPEN_RE = re.compile(
    r"^(this is a|here is|today we|in this video|meet the |have you ever wondered|an?\s+[a-z0-9-]+\s+is\s+)",
    re.I,
)
PHYSICAL_STAKE_RE = re.compile(
    r"\b(snap|shred|crash|crush|shatter|rip|flood|trap|slam|burn|fall|explode|collapse|derail|suck|budge|melt|tear|sink|spin|slip|smash|jam|fail|lose|risk|stop|dead|die)\w*\b",
    re.I,
)
SCENARIO_CONTRAST_RE = re.compile(
    r"\b(yet|but|still|instead|without|should|refus\w+|doesn't|won't|can't)\b",
    re.I,
)
CONCRETE_OBJECT_RE = re.compile(
    r"\b(engine|turbine|brake|wheel|wing|door|bridge|cable|rail|valve|piston|glass|tarmac|runway|escalator|elevator|window|cabin|subway|track|train|plane|car)\w*\b",
    re.I,
)
POV_ADDRESS_RE = re.compile(r"\b(you|your|you're|if you|imagine|watch)\b", re.I)


def _effective_hook_score(hs: Any, hook_text: str) -> tuple[dict[str, Any], int, str]:
    """Combine generic hookscore with Motion LAB visual scenario-contradiction signals."""
    parts, verdict, formula, _hits = hs.score(hook_text)
    adj = dict(parts)
    low = hook_text.lower()
    is_closed = bool(re.search(r"\b(because|so that|which means)\b", low))
    phys_hits = len(PHYSICAL_STAKE_RE.findall(hook_text))
    if phys_hits:
        adj["STAKES"] = max(adj["STAKES"], min(100, 34 + phys_hits * 28))
    if POV_ADDRESS_RE.search(" ".join(hook_text.split()[:6])):
        adj["ADDRESS"] = max(adj["ADDRESS"], 76)
    has_contradiction = bool(SCENARIO_CONTRAST_RE.search(hook_text)) and not is_closed
    if CONCRETE_OBJECT_RE.search(hook_text) and (phys_hits or has_contradiction):
        adj["SPECIFICITY"] = max(adj["SPECIFICITY"], min(100, adj["SPECIFICITY"] + 24))
    if has_contradiction and not hook_text.strip().endswith("?"):
        adj["CURIOSITY"] = max(adj["CURIOSITY"], 66)
        if formula == "Unclassified":
            formula = "Scenario Contradiction"
    vals = list(adj.values())
    verdict = max(verdict, round(0.6 * (sum(vals) / len(vals)) + 0.4 * min(vals)))
    return adj, verdict, formula


def lint_title(title: str) -> list[dict[str, str]]:
    """Flag YouTube Shorts title defects that hurt click/scroll credibility."""
    issues: list[dict[str, str]] = []
    t = title.strip()
    if not t:
        return [{"level": "error", "code": "empty-title", "says": "Title is empty."}]
    if "#" in t:
        issues.append({"level": "error", "code": "hashtag-in-title", "says": "Remove #hashtags from the title; put hashtags in the description."})
    if re.search(r"\s+[?!]", t):
        issues.append({"level": "error", "code": "punct-space", "says": "Remove the extra space before '?' or '!' in the title."})
    if t[0].islower():
        issues.append({"level": "warn", "code": "lowercase-start", "says": "Capitalize the title cleanly in Title Case."})
    if len(t) > 65:
        issues.append({"level": "warn", "code": "long-title", "says": f"Title is {len(t)} chars; trim <= 65 chars for mobile feed display."})
    return issues


def resolve_custom_tsx(job: dict[str, Any], job_path: Path | None = None) -> Path | None:
    """Resolve `raea.custom_tsx` cleanly from job dir, `work_dir`, or workspace root."""
    rel = str((job.get("raea") or {}).get("custom_tsx") or "").strip()
    if not rel:
        return None
    p = Path(rel)
    if p.is_absolute():
        return p if p.is_file() else None
    candidates: list[Path] = []
    if job_path is not None:
        base = job_path.parent
        candidates.append(base / p)
        wd = str(job.get("work_dir") or "").strip()
        if wd:
            candidates.append((base / wd / p).resolve())
    candidates.append(ROOT / p)
    return next((c for c in candidates if c.is_file()), None)


def resolve_work_dir(job: dict[str, Any], job_path: Path | None = None) -> Path | None:
    """Resolve `work_dir` relative to `job_path`."""
    if job_path is None:
        return None
    wd = str(job.get("work_dir") or ".").strip() or "."
    return (job_path.parent / wd).resolve()


def _dir_has_pngs(path: Path) -> bool:
    return path.is_dir() and any(path.glob("*.png"))


def lint_three_tsx(tsx_path: Path, glsl_staged: bool = False) -> list[dict[str, str]]:
    """Catch Three.js constructs that fail, drop, or bypass GLSL PBR inside Raea."""
    src = tsx_path.read_text(encoding="utf-8", errors="replace")
    issues: list[dict[str, str]] = []
    if re.search(r"\b(?:THREE\.)?(?:LineSegments|LineLoop|EdgesGeometry|WireframeGeometry)\b", src):
        issues.append({
            "level": "error",
            "code": "line-segments-unsupported",
            "says": (
                f"{tsx_path.name} uses LineSegments/EdgesGeometry/WireframeGeometry, which Raea's <Three> "
                "drops silently; replace wireframe/edges with slim 3D BoxGeometry/TubeGeometry meshes."
            ),
        })
    if re.search(r"\.position\.[xyz]\s*=[^\n]*%\s*1\b", src):
        issues.append({
            "level": "warn",
            "code": "modulo-wrap-part-snap",
            "says": (
                f"{tsx_path.name} wraps .position with '% 1', which can trigger 1-frame Raea 'part-snap' errors "
                "during close-ups; prefer continuous wave motion or multi-mesh staggered travel."
            ),
        })
    canvas_tex_count = len(re.findall(r"\bnew\s+(?:THREE\.)?CanvasTexture\s*\(", src))
    if canvas_tex_count > 0:
        issues.append({
            "level": "warn",
            "code": "raw-canvas-texture",
            "says": (
                f"{tsx_path.name} creates {canvas_tex_count} raw THREE.CanvasTexture instance(s); "
                "prefer file-backed GLSL PBR sets via loadGlslPbrSet / imageToTiledTexture from '../components/glslPbr' "
                "with tex.userData.src set so Raea avoids per-frame toDataURL() RAM growth."
            ),
        })
    has_glsl_import = bool(
        re.search(
            r"""\b(?:loadGlslPbrSet|imageToTiledTexture|GlslPbrSet)\b|from\s+["'][^"']*glslPbr["']""",
            src,
        )
    )
    if glsl_staged and not has_glsl_import:
        issues.append({
            "level": "error",
            "code": "missing-glsl-pbr-import",
            "says": (
                f"{tsx_path.name} does not import '../components/glslPbr' while GLSL PBR assets are staged; "
                "import loadGlslPbrSet / imageToTiledTexture from '../components/glslPbr' for surface materials."
            ),
        })
    elif not glsl_staged and not has_glsl_import and canvas_tex_count > 0:
        issues.append({
            "level": "warn",
            "code": "glsl-pbr-not-imported",
            "says": (
                f"{tsx_path.name} does not import '../components/glslPbr'; run the assets stage and use "
                "loadGlslPbrSet / imageToTiledTexture instead of inline CanvasTexture surfaces."
            ),
        })
    box_count = len(re.findall(r"\bBoxGeometry\s*\(", src))
    has_curved_or_glb = bool(
        re.search(
            r"\b(?:LatheGeometry|TubeGeometry|CatmullRomCurve3|QuadraticBezierCurve3|CubicBezierCurve3|SplineCurve|GLTFLoader|useGLTF|loadGLB)\b"
            r"|bevelEnabled\s*:\s*true|\.glb\b",
            src,
        )
    )
    if box_count >= 10 and not has_curved_or_glb:
        issues.append({
            "level": "warn",
            "code": "box-only-geometry",
            "says": (
                f"{tsx_path.name} uses {box_count} BoxGeometry calls with no curved LatheGeometry/TubeGeometry/beveled curves or imported GLB; "
                "verify in the stills Human Look Gate that non-character vehicles and props do not look unacceptably blocky."
            ),
        })
    return issues


def production_findings(
    job: dict[str, Any], job_path: Path | None = None, *, revision: bool = False
) -> list[dict[str, str]]:
    """Check the cast sources and finalized narration settings for new production."""
    if revision:
        return []

    findings = []
    if job.get("aspect", "9:16") == "9:16":
        voice = job.get("voice")
        voice = voice if isinstance(voice, dict) else {}
        tighten = voice.get("tighten")
        tighten = tighten if isinstance(tighten, dict) else {}
        bad_fields = []
        for key, expected in SHORT_VOICE.items():
            actual = voice.get(key)
            if actual != expected or (isinstance(expected, bool) and not isinstance(actual, bool)):
                bad_fields.append(f"voice.{key}={json.dumps(expected)}")
        bad_fields.extend(
            f"voice.tighten.{key}={expected}"
            for key, expected in SHORT_VOICE_TIGHTEN.items()
            if tighten.get(key) != expected
        )
        if voice.get("phrase_groups"):
            bad_fields.append("omit voice.phrase_groups for a single continuous take")
        if bad_fields:
            findings.append({
                "level": "error",
                "code": "short-voice-preset",
                "says": "Use the finalized Motion LAB Shorts voice settings: " + ", ".join(bad_fields) + ".",
            })

    asset_base = job_path.resolve().parent if job_path is not None else ROOT
    library = (ROOT / "assets" / "models").resolve()
    for item in job.get("assets") or []:
        if not isinstance(item, dict):
            continue
        source = " ".join(str(item.get(key, "")) for key in ("src", "path", "file", "glb", "source"))
        source = source.replace("\\", "/").casefold()
        glb_path = str(item.get("glb_path") or "").replace("\\", "/")
        glb_in_library = glb_path and (asset_base / glb_path).resolve().is_relative_to(library)
        if glb_in_library or "assets/models/" in source or "field-technician.blend" in f"{source} {glb_path.casefold()}":
            findings.append({
                "level": "error",
                "code": "raw-library-asset-import",
                "says": f"Asset '{item.get('id') or glb_path or source}' uses a reference-only library model. "
                        "Use bespoke geometry for new scenes.",
            })
    return findings


def _estimate_narration(
    beats: list[dict[str, Any]], voice: dict[str, Any], wpm: float
) -> tuple[str, float]:
    """Mirror the padding branches in pipeline.audio_captions before a take exists."""
    engine = str(voice.get("engine", "kokoro")).lower()
    words = [len(str(beat.get("narration", "")).split()) for beat in beats]
    spoken = sum(words) * 60 / wpm
    if engine == "wav" and voice.get("wav_path"):
        return "recording", spoken
    if not beats:
        return "empty", 0.0

    lead = max(0.0, float(voice.get("lead_silence_sec", 0.12)))
    tail = max(0.0, float(voice.get("tail_pad_sec", 0.25)))
    continuous = voice.get("continuous", engine == "chatterbox")
    if continuous and len(beats) > 1 and all(words):
        # The default channel voice synthesizes a single phrase, ignoring beat pads.
        groups = voice.get("phrase_groups")
        if isinstance(groups, list) and groups:
            try:
                boundaries = [beats[int(group[-1])] for group in groups[:-1]]
            except (IndexError, KeyError, TypeError, ValueError):
                # A malformed override must not hide the new-Short voice finding.
                return "invalid-phrase-groups", lead + spoken + tail
            gaps = sum(max(0.0, float(beat.get("pad_after_sec", 0.14))) for beat in boundaries)
            return "phrase-groups", lead + spoken + gaps + tail
        if voice.get("continuous_split_hook", engine != "chatterbox"):
            gap = max(0.0, float(beats[0].get("pad_after_sec", 0.08)))
            return "split-hook", lead + spoken + gap + tail
        return "continuous", lead + spoken + tail

    # A single beat or a silent beat selects individual synthesis for the whole job.
    total = lead + tail
    for beat, count in zip(beats, words):
        minimum = float(beat.get("min_sec", 0.0))
        pad = max(0.0, float(beat.get("pad_after_sec", 0.18)))
        length = count * 60 / wpm if count else max(0.5, minimum)
        total += max(length + pad, minimum)
    return "per-beat", total


def audit_script_and_job(
    job: dict[str, Any],
    title_override: str | None = None,
    job_path: Path | None = None,
    *,
    revision: bool = False,
) -> dict[str, Any]:
    """Audit a Motion LAB job.json for hook latency, dead gaps, caption readability, and packaging."""
    findings = production_findings(job, job_path, revision=revision)
    title = (
        title_override
        or job.get("raea", {}).get("title")
        or job.get("title")
        or ""
    ).strip()
    if title:
        findings.extend(lint_title(title))

    voice = job.get("voice")
    voice = voice if isinstance(voice, dict) else {}
    engine_name = str(voice.get("engine", "kokoro")).lower()
    voice_name = str(voice.get("name", ""))
    speed = float(voice.get("speed", 0.86 if engine_name == "chatterbox" else 1.0))
    base_wpm = 195.0 if engine_name == "chatterbox" else (132.0 if voice_name == "motionlab_bru" else 162.0)
    wpm = base_wpm * max(0.70, speed)
    is_short = job.get("aspect", "9:16") == "9:16"
    new_short = is_short and not revision
    beats = job.get("beats", [])
    est_words = sum(len(str(b.get("narration", "")).split()) for b in beats)
    timing_mode, est_dur = _estimate_narration(beats, voice, wpm)
    low, high = (155, 170) if is_short else (140, 155)
    if not revision and timing_mode not in ("recording", "empty") and not low <= wpm <= high:
        findings.append({
            "level": "warn",
            "code": "narration-pace",
            "says": f"Estimated {wpm:.0f} WPM is outside the {low}–{high} planning range. "
                    "Audition the take for clarity and phrasing before timing the picture.",
        })

    hook_text = str(beats[0].get("narration", "")).strip() if beats else ""
    hook_report = None
    if new_short and beats:
        hook_words = len(hook_text.split())
        hook_sec = hook_words * 60 / wpm
        if hook_sec > 3.90 or hook_words > 11:
            findings.append({
                "level": "warn",
                "code": "long-hook",
                "says": f"Opening beat is {hook_words} words (~{hook_sec:.2f}s). "
                        "Check that the stakes are clear by two seconds on the muted preview.",
            })

        if DEFINITION_OPEN_RE.search(hook_text):
            findings.append({
                "level": "error",
                "code": "definition-first-hook",
                "says": "Open with a tense second-person contradiction or a direct question about the visible action.",
            })

        hs = _load_hookscore()
        if hs and hook_text:
            parts, verdict, formula = _effective_hook_score(hs, hook_text)
            hook_report = {"verdict": verdict, "band": hs.band(verdict), "formula": formula, "parts": parts}
            # The hook heuristic includes word count. Keep it separate from the editorial pitch score.
            if verdict < 65:
                findings.append({
                    "level": "warn",
                    "code": "weak-hook-score" if verdict < 55 else "borderline-hook-score",
                    "says": f"Spoken hook scored {verdict}/100 ({hs.band(verdict)}). "
                            "Check the viewer's stakes and unresolved question against the opening image.",
                })

        for i, beat in enumerate(beats[1:], start=1):
            words = len(str(beat.get("narration", "")).split())
            seconds = words * 60 / wpm
            if words > 12 or seconds > 3.8:
                findings.append({
                    "level": "warn",
                    "code": "long-beat",
                    "says": f"Beat '{beat.get('id', i)}' has {words} words (~{seconds:.2f}s). "
                            "Check the visible action against the recorded narration.",
                })

        wide_pads = []
        for i, beat in enumerate(beats):
            pad = float(beat.get("pad_after_sec", 0))
            if pad > 0.15 and (timing_mode == "continuous" or not 0.30 <= pad <= 0.40):
                wide_pads.append(f"{beat.get('id', i)}={pad:.2f}s")
        if wide_pads and timing_mode == "continuous":
            findings.append({
                "level": "warn",
                "code": "ignored-beat-padding",
                "says": f"Continuous narration ignores pad_after_sec ({', '.join(wide_pads)}). "
                        "Place intended reveal or comparison pauses in the edited take and realign captions.",
            })
        elif wide_pads and timing_mode == "per-beat":
            findings.append({
                "level": "warn",
                "code": "wide-interbeat-gaps",
                "says": f"Check the planned pauses ({', '.join(wide_pads)}) against the picture. "
                        "Allow about 0.10–0.15s for ordinary gaps and 0.30–0.40s before reveals or comparisons.",
            })

        if est_dur > 45:
            findings.append({
                "level": "warn",
                "code": "long-short-duration" if est_dur > SHORT_MAX_SECONDS else "borderline-short-duration",
                "says": f"Estimated narration is {est_dur:.1f}s. Check the proof and loop against the locked take. "
                        f"The {SHORT_MAX_SECONDS}s Shorts limit applies to actual runtime.",
            })

    caps = job.get("captions", {})
    wpc = int(caps.get("words_per_cue", 4))
    min_cue = float(caps.get("min_cue_sec", 0.0))
    if new_short and wpc < 3 and min_cue < 1.0:
        findings.append({
            "level": "error",
            "code": "short-caption-dwell",
            "says": f"captions.words_per_cue={wpc} without min_cue_sec>=1.0 triggers raea check 'reading' warnings (<1.0s flash).",
        })

    lighting = (job.get("scene") or {}).get("lighting") or {}
    if lighting:
        exp = float(lighting.get("exposure", 1.0))
        amb = float(lighting.get("ambientIntensity", 0.25))
        hemi = float(lighting.get("hemiIntensity", 0.88))
        if exp < 1.05 or amb < 0.28:
            findings.append({
                "level": "error",
                "code": "dark-cel-lighting",
                "says": f"scene.lighting (exposure={exp}, ambient={amb}, hemi={hemi}) risks dark flat frames (<0.36 luma); lift exposure>=1.12, ambient>=0.34, hemi>=1.05.",
            })
        elif exp < 1.12 or amb < 0.32 or hemi < 1.0:
            findings.append({
                "level": "warn",
                "code": "dim-cel-lighting",
                "says": f"scene.lighting (exposure={exp}, ambient={amb}, hemi={hemi}) should target exposure>=1.12, ambient>=0.34, hemi>=1.05 to match Jet Bridge clarity.",
            })

    sfx_cues = (job.get("sfx") or {}).get("cues") or job.get("sfx_events") or []
    if not sfx_cues and not revision:
        findings.append({
            "level": "warn",
            "code": "missing-sfx-plan",
            "says": "No Foley cues in the job. Plan sounds for the visible mechanical contacts.",
        })
    elif new_short and len(sfx_cues) < 4:
        findings.append({
            "level": "warn",
            "code": "sparse-sfx-plan",
            "says": f"{len(sfx_cues)} Foley cues planned. Check that the key contacts have synchronized sound.",
        })

    work_dir = resolve_work_dir(job, job_path)
    work_glsl_staged = _dir_has_pngs(work_dir / "glsl_assets") if work_dir else False
    proj_dir = (work_dir / "raea_project") if work_dir else None
    proj_glsl_staged = _dir_has_pngs(proj_dir / "assets" / "glsl") if proj_dir else False
    glsl_staged = work_glsl_staged or proj_glsl_staged

    if proj_glsl_staged and proj_dir is not None and not (proj_dir / "components" / "glslPbr.ts").is_file():
        findings.append({
            "level": "error",
            "code": "missing-glsl-pbr-ts",
            "says": "raea_project/assets/glsl/ is staged without raea_project/components/glslPbr.ts; re-run three_pipeline.py scene.",
        })

    tsx_path = resolve_custom_tsx(job, job_path)
    if tsx_path is not None:
        findings.extend(lint_three_tsx(tsx_path, glsl_staged=glsl_staged))

    pinned = (
        job.get("pinned_comment")
        or (job.get("raea") or {}).get("pinned_comment")
        or (job.get("metadata") or {}).get("pinned_comment")
    )
    if is_short and not str(pinned or "").strip():
        findings.append({
            "level": "warn",
            "code": "missing-pinned-comment",
            "says": "Missing pinned_comment prompt; include one specific viewer debate/observation question.",
        })

    errors = sum(1 for f in findings if f["level"] == "error")
    warns = sum(1 for f in findings if f["level"] == "warn")
    return {
        "title": title,
        "estimated_words": est_words,
        "estimated_duration_sec": round(est_dur, 2),
        "timing_mode": timing_mode,
        "hook": hook_text,
        "hookscore": hook_report,
        "errors": errors,
        "warns": warns,
        "findings": findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", type=Path, help="Episode job.json")
    parser.add_argument("--title", help="Optional YouTube title override to lint")
    parser.add_argument("--strict", action="store_true", help="Exit 1 on production errors. Pacing estimates are advisory.")
    parser.add_argument("--strict-warns", action="store_true", help="Optional diagnostic mode. Exit 1 on any warning.")
    parser.add_argument("--revision", action="store_true", help="Use the saved cast and voice for an approved existing cut")
    parser.add_argument("-o", "--out", type=Path)
    args = parser.parse_args(argv)

    raw = json.loads(args.job.read_text(encoding="utf-8-sig"))
    report = audit_script_and_job(raw, title_override=args.title, job_path=args.job.resolve(), revision=args.revision)
    if args.out:
        args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    hs = report.get("hookscore") or {}
    print(
        f"script_gate: {report['estimated_words']}w ~{report['estimated_duration_sec']:.1f}s ({report['timing_mode']} estimate) | "
        f"hook={hs.get('verdict', 'n/a')}/100 ({hs.get('band', 'n/a')}) | "
        f"{report['errors']} errors, {report['warns']} warns"
    )
    for item in report["findings"]:
        print(f"  [{item['level'].upper()}] {item['code']}: {item['says']}")

    if report["errors"] > 0 and args.strict:
        return 1
    if report["warns"] > 0 and args.strict_warns:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
