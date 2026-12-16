"""Packaging, title hygiene, hook scoring, and retention pacing gate for Motion LAB Shorts."""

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
    default_speed = 0.86 if engine_name == "chatterbox" else (1.22 if voice_name == "motionlab_bru" else 1.0)
    speed = float(voice.get("speed", default_speed))
    base_wpm = 195.0 if engine_name == "chatterbox" else (132.0 if voice_name == "motionlab_bru" else 162.0)
    wpm = base_wpm * max(0.70, speed)
    if wpm < 145.0:
        findings.append({
            "level": "error",
            "code": "slow-tts-speed",
            "says": f"Effective narration speed is ~{wpm:.0f} WPM (speed={speed:.2f}); keep >= 145 WPM for crisp Shorts retention.",
        })
    elif wpm < 155.0:
        findings.append({
            "level": "warn",
            "code": "sub-1x-tts-speed",
            "says": f"Effective narration speed is ~{wpm:.0f} WPM (speed={speed:.2f}); target >= 155 WPM.",
        })

    beats = job.get("beats", [])
    est_words = sum(len(str(b.get("narration", "")).split()) for b in beats)
    est_pad = sum(float(b.get("pad_after_sec", 0.14)) for b in beats)
    est_dur = (est_words / wpm) * 60.0 + est_pad

    if beats:
        hook_text = str(beats[0].get("narration", "")).strip()
        hook_words = len(hook_text.split())
        hook_sec = (hook_words / wpm) * 60.0
        if hook_sec > 4.35 or hook_words > 13:
            findings.append({
                "level": "error",
                "code": "slow-hook",
                "says": f"Opening beat is {hook_words} words (~{hook_sec:.2f}s); keep hook <= 11 words (~3.9s) so Beat 2 hits fast.",
            })
        elif hook_sec > 3.90 or hook_words > 11:
            findings.append({
                "level": "warn",
                "code": "long-hook",
                "says": f"Opening beat is {hook_words} words (~{hook_sec:.2f}s); tighten to <= 11 words for peak 0-2s hold.",
            })
        hook_pad = float(beats[0].get("pad_after_sec", 0.14))
        if hook_pad > 0.16:
            findings.append({
                "level": "error",
                "code": "post-hook-gap",
                "says": f"Post-hook pad_after_sec is {hook_pad:.2f}s; cap <= 0.14s to prevent immediate swipe-away.",
            })

        if DEFINITION_OPEN_RE.search(hook_text):
            findings.append({
                "level": "error",
                "code": "definition-first-hook",
                "says": "Opening reads like a textbook definition; open on witness stakes/scenario tension or a direct action question instead.",
            })

        hs = _load_hookscore()
        hook_report = None
        if hs and hook_text:
            parts, verdict, formula = _effective_hook_score(hs, hook_text)
            hook_report = {"verdict": verdict, "band": hs.band(verdict), "formula": formula, "parts": parts}
            if verdict < 55:
                findings.append({
                    "level": "error",
                    "code": "weak-hook-score",
                    "says": f"hookscore verdict {verdict}/100 ({hs.band(verdict)}): open in 'you'/witness stakes, concrete numbers, or an unresolved contradiction.",
                })
            elif verdict < 65:
                findings.append({
                    "level": "warn",
                    "code": "borderline-hook-score",
                    "says": f"hookscore verdict {verdict}/100 ({hs.band(verdict)}): target >= 65 (or >= 72 STRONG) via witness tension/numbers/stakes.",
                })
    else:
        hook_text = ""
        hook_report = None

    for i, b in enumerate(beats):
        bw = len(str(b.get("narration", "")).split())
        bpad = float(b.get("pad_after_sec", 0.14))
        bsec = (bw / wpm) * 60.0 + bpad
        bid = str(b.get("id", i))
        if bw > 14 or bsec > 4.6:
            findings.append({
                "level": "error",
                "code": "oversized-beat",
                "says": f"Beat '{bid}' is {bw} words (~{bsec:.2f}s); split into <= 3.8s visual/camera micro-beats.",
            })
        elif i > 0 and (bw > 12 or bsec > 3.8):
            findings.append({
                "level": "warn",
                "code": "long-beat",
                "says": f"Beat '{bid}' is {bw} words (~{bsec:.2f}s); split to keep visual transitions moving every 1.8-3.6s.",
            })

    bad_pads = [
        f"{b.get('id', i)}={float(b.get('pad_after_sec', 0)):.2f}s"
        for i, b in enumerate(beats)
        if float(b.get("pad_after_sec", 0.0)) > 0.25
    ]
    warn_pads = [
        f"{b.get('id', i)}={float(b.get('pad_after_sec', 0)):.2f}s"
        for i, b in enumerate(beats)
        if 0.18 < float(b.get("pad_after_sec", 0.0)) <= 0.25
    ]
    if bad_pads:
        findings.append({
            "level": "error",
            "code": "long-interbeat-gaps",
            "says": f"Pauses > 0.25s found ({', '.join(bad_pads)}); trim to 0.06-0.14s (use voice.tighten).",
        })
    elif warn_pads:
        findings.append({
            "level": "warn",
            "code": "wide-interbeat-gaps",
            "says": f"Pauses > 0.18s found ({', '.join(warn_pads)}); prefer 0.06-0.14s for brisk Shorts flow.",
        })

    if est_dur > 58.0 and str(job.get("aspect", "9:16")) == "9:16":
        findings.append({
            "level": "error",
            "code": "long-short-duration",
            "says": f"Estimated Short duration ~{est_dur:.1f}s ({est_words} words); Shorts must finish <= 58s cleanly (target ~22-42s).",
        })
    elif est_dur > 45.0 and str(job.get("aspect", "9:16")) == "9:16":
        findings.append({
            "level": "warn",
            "code": "borderline-short-duration",
            "says": f"Estimated Short duration ~{est_dur:.1f}s ({est_words} words); verify every beat justifies > 45s runtime.",
        })

    caps = job.get("captions", {})
    wpc = int(caps.get("words_per_cue", 2))
    min_cue = float(caps.get("min_cue_sec", 0.0))
    if wpc < 3 and min_cue < 1.0:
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
    if not sfx_cues:
        findings.append({
            "level": "warn",
            "code": "missing-sfx-plan",
            "says": "No sfx.cues defined in job JSON; add >= 4 beat-synced mechanical/Foley cues (with local foley_fetch/SAO plans).",
        })
    elif len(sfx_cues) < 4:
        findings.append({
            "level": "warn",
            "code": "sparse-sfx-plan",
            "says": f"Only {len(sfx_cues)} sfx.cues configured; Shorts pacing needs >= 4 synchronized mechanical sound hits.",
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
    if not str(pinned or "").strip():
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
    parser.add_argument("--strict", action="store_true", help="Exit 1 on errors (and warnings if --strict-warns)")
    parser.add_argument("--strict-warns", action="store_true")
    parser.add_argument("--revision", action="store_true", help="Use the saved cast and voice for an approved existing cut")
    parser.add_argument("-o", "--out", type=Path)
    args = parser.parse_args(argv)

    raw = json.loads(args.job.read_text(encoding="utf-8-sig"))
    report = audit_script_and_job(raw, title_override=args.title, job_path=args.job.resolve(), revision=args.revision)
    if args.out:
        args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    hs = report.get("hookscore") or {}
    print(
        f"script_gate: {report['estimated_words']}w ~{report['estimated_duration_sec']:.1f}s | "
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
