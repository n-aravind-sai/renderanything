# Reverse Decision local workflow

Use the [18-second mute-comedy blueprint](reverse-decision-channel-blueprint.md) for new episodes. The local production path is the original inked comic character renderer, pixel sets, stereo Foley, and a 45-frame VHS quick-load.

## Plan and direct the Short

- Follow the [four-beat timeline](reverse-decision-channel-blueprint.md#four-beat-timeline). After premise approval, board the exact frame-one pose, the impulsive contact, the fail, the quick-load landing pose, the changed choice, and the loop.
- Compare two openings on mute at phone size using the same payoff. The first frame shows the character already at the choice. Keep the action readable through silhouette, screen direction, and the prop.
- Keep hands anchored through contact. Use a visible cuff, a separate hand outline and shadow, and a grip point on the prop. Check distinct start and end head views and the in-between for eyeline and doubled features.
- Give the black cat a visible beat, with the option to make it the final-second saboteur. Use the last frame and frame one side by side to check the loop.

## Render locally

- Start from the original [comic character renderer](../video_workflows/one_bad_decision_comic.py), [comedy scenes](../video_workflows/reverse_decision_batch_scenes.py), and [Foley cues](../video_workflows/reverse_decision_batch_foley.py).
- Use the [old rewind renderer](../video_workflows/reverse_decision_rewind.py) as a reference for returning to the same pose. Its legacy timing presets require episode-specific retiming to the new 18-second grid.
- Stage previews under `renders/previews/reverse-decision`. At 30 fps, check the transitions at frames 59/60, 269/270, 314/315, and 539/0. Check frame 510 for the start of the final-second cat window.
- Lock picture before mixing. Use [SFX Kit](../sfx-kit/GUIDE.md) for contacts and the retro `RETRY` cue. Verify 540 frames, 1080 × 1920, 30 fps, stereo AAC, and full decode.

## Publishing and measurement

Save the title, description, hashtags, cover frame, mascot moment, sound credits, and editorial score in the [publishing log](</C:/clipping/One decision/One decision - Publishing.md>). Use the decision or the gag for the title and put any viewer question in the pinned-comment draft. Compare Stayed to watch, average percentage viewed, and retention at the fail, the quick-load, and the loop at comparable post ages.

## Existing cuts and repair

Use the episode's own timing for repairs to the original silent Shorts and the later narrated history pilots. The [history blueprint](reverse-decision-narrated-history-archive.md) and [historical renderer](../video_workflows/reverse_decision_history.py) remain reference material for those pilots.

For the original *One Trip*, sample the face turn and adjacent frames before editing shared geometry. Use separate start, turn, and end views if the nose or eyeline doubles.

```powershell
python .\video_workflows\one_bad_decision_comic.py --stills 10.90 11.40 11.75 12.20 --output .\renders\previews\reverse-decision\one-trip-face
```

