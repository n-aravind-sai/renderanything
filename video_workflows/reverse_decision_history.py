"""Produce the three approved Reverse Decision history Shorts locally."""

import argparse
import json
from pathlib import Path

from reverse_decision_blockbuster import (
    BlueprintCaptions, FPS, ROOT, default_voice_assets, read_words, record,
)

WORK = ROOT / "renders" / "previews" / "reverse-decision" / "history-pilots"
SIZE = (360, 640)
EXPORT = (1080, 1920)

SCRIPTS = {
    "08-he-left-apple-for-800": (
        ("offer", .17, 1.06, .13, "Ronald Wayne walked away from ten percent of Apple for eight hundred dollars."),
        ("context", .12, 1.09, .12, "He signed the original partnership in nineteen seventy six. | Eleven days later he signed his way out."),
        ("detail", .14, 1.07, .13, "Wayne worried that if the business couldn't pay its bills, he might have to."),
        ("result", .36, .99, .12, "Apple went on without him. | His ten percent was gone."),
        ("rewind", 2.50, 1, 0, ""),
        ("alternate", .16, 1.06, .15, "What if he stayed? | The share stays on the contract. | So does the risk."),
        ("tradeoff", .14, 1.04, .13, "If a supplier went unpaid, Wayne could still face the bill. | A stake in a startup came with strings attached."),
        ("question", .55, 1.0, .13, "Would you keep the share | or take the cash?"),
    ),
    "09-why-yahoo-let-bing-run-search": (
        ("offer", .13, 1.07, .11, "You typed into Yahoo. | Bing found the results."),
        ("context", .12, 1.08, .12, "In two thousand nine Yahoo struck a deal with Microsoft. | Bing would power search behind the scenes."),
        ("detail", .13, 1.05, .12, "Yahoo kept its own page, while Microsoft supplied the engine that decided which links appeared."),
        ("result", .35, 1.0, .12, "The idea was to pool search traffic and compete with Google. | Yahoo could focus elsewhere."),
        ("rewind", 2.50, 1, 0, ""),
        ("alternate", .16, 1.04, .14, "What if Yahoo kept its engine? | Same search box. | This time Yahoo ranks the links."),
        ("tradeoff", .16, 1.06, .13, "It could control how the engine evolved. | It would still need to pay for the servers, people and constant updates."),
        ("question", .55, 1.0, .14, "Would you fund your own search engine | or let someone else run it?"),
    ),
    "10-kodaks-20000-digital-camera": (
        ("offer", .15, 1.06, .12, "Kodak shipped a digital camera that started at about twenty thousand dollars."),
        ("context", .14, 1.07, .12, "In nineteen ninety one its first professional digital system came with a catch. | The camera had a cable."),
        ("detail", .13, 1.08, .12, "Follow that cable. | Every photo went to a separate storage box you carried with you."),
        ("result", .34, 1.0, .12, "For a newsroom, getting pictures out quickly was worth it. | For families it was a very different pitch."),
        ("rewind", 2.50, 1, 0, ""),
        ("alternate", .15, 1.05, .13, "What if Kodak had funded a family camera alongside it? | The box would be the first problem."),
        ("tradeoff", .15, 1.04, .13, "Smaller storage was the constraint. | Kodak did launch a consumer point and shoot in nineteen ninety five."),
        ("question", .55, 1.0, .13, "Would you sell to professionals first | or bet on a camera for everyone?"),
    ),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("voice", "preview", "render"))
    parser.add_argument("--episode", choices=SCRIPTS)
    args = parser.parse_args()
    if args.stage == "voice":
        from kokoro_onnx import Kokoro

        assets = default_voice_assets()
        engine = Kokoro(str(assets / "kokoro-v1.0.int8.onnx"), str(assets / "voices-v1.0.bin"))
    else:
        from reverse_decision_history_art import Picture, review
        from reverse_decision_blockbuster_score import score
        from render import encode, verify

    for key, script in SCRIPTS.items():
        if args.episode and args.episode != key:
            continue
        folder = WORK / key
        folder.mkdir(parents=True, exist_ok=True)
        if args.stage == "voice":
            record(folder, script, engine)
            continue
        story = json.loads((folder / "timing.json").read_text(encoding="utf-8"))
        count = story["count"]
        picture = Picture(key, story, BlueprintCaptions(read_words(folder / "words.json", FPS), count))
        if args.stage == "preview":
            review(picture, folder)
            continue
        mix = score(picture, folder, foley=picture.foley)
        video = folder / f"{key}.mp4"
        encode(video, mix, (picture.frame(frame) for frame in range(count)), SIZE, EXPORT, FPS)
        verify(video, EXPORT, FPS, count)
        picture.frame(13, captions=False).resize(EXPORT, resample=0).save(folder / f"{key}-cover.png")


if __name__ == "__main__":
    main()

