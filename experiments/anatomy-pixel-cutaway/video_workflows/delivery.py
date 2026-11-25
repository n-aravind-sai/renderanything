"""Keep pilot renders inside the copied workflow."""

from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
FINAL_FOLDERS = {"pixel": ROOT / "renders" / "masters"}
PREVIEW_FOLDER = ROOT / "renders" / "previews"


def is_delivery_path(path):
    path = path.resolve()
    return any(path.is_relative_to(folder.resolve()) for folder in FINAL_FOLDERS.values())


def output_path(story, requested, kind, *, draft=False, stills=False):
    final = not draft and not stills
    folder = FINAL_FOLDERS.get(kind)
    if requested is None and folder is None:
        raise ValueError("This format requires --output.")
    if requested is not None and not stills and requested.suffix.lower() != ".mp4":
        raise ValueError("--output must end in .mp4 when rendering video")
    if final and folder is not None:
        return folder.resolve() / (requested.name if requested else f"{story.stem}.mp4")
    if requested is not None and not is_delivery_path(requested):
        path = requested.resolve()
        if not path.is_relative_to(ROOT):
            raise ValueError("Pilot output must stay inside the copied workflow.")
        return path
    if final:
        raise ValueError("The Motion LAB clipping folder is reserved for verified masters.")
    name = requested.name if requested else f"{story.stem}-{'review' if stills else 'draft.mp4'}"
    return PREVIEW_FOLDER / name
