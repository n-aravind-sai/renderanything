"""Render the stage and screen-space HUD from the same voice-locked frame clock."""

from bisect import bisect_right
from functools import partial

from PIL import Image, ImageDraw

from audio_vnext import speaker_at
from layout import SafeArea, font
from layout_constants import FPS, LAYOUTS, PALETTE, WATERMARK
import differential
import flood_gate
import fuel_nozzle
import locher_railway
import magnet
import pressure_regulator
from pixel_cutaway_beats import ease
from transitions import FRAMES, impact_shake, split_wipe, xray_scan

SCENES = {
    "differential": differential, "flood-gate": flood_gate, "fuel-nozzle": fuel_nozzle,
    "locher-railway": locher_railway, "magnet-brake": magnet, "pressure-regulator": pressure_regulator,
}
MONO = "consolab.ttf"
SANS = "segoeuib.ttf"
WHITE, CYAN, AMBER = (PALETTE[key] for key in ("outline", "motion", "accent"))
CAPTION_COLORS = {key: PALETTE[key] for key in ("accent", "danger", "motion")}
SPEAKER_COLORS = {"maya": "#b4e0e6", "cole": AMBER}


def label(draw, at, value, color=WHITE, size=12, anchor="mm"):
    draw.text(at, value, fill=color, font=font(MONO, size), anchor=anchor)


def visual_beats(story):
    return [{**beat, 'frame': beat.get('picture_frame', beat['frame']),
             'stop': beat.get('picture_stop', beat['stop'])} for beat in story['beats']]


class Picture:
    def __init__(self, story, captions, character_layers=None):
        self.story = story
        self.captions = captions
        self.layout = LAYOUTS[story["format"]]
        self.full_bleed = story["format"] == "short_9x16"
        self.smooth_text = self.full_bleed and story['ui_rules'].get('smooth_text', False)
        self.safe = SafeArea.for_frame(self.layout.size, "shorts") if self.full_bleed else None
        self.scene = SCENES[story["mechanism"]]
        self.matte = self.scene.MATTE
        self.beats = visual_beats(story)
        self.starts = [beat["frame"] for beat in self.beats]
        self.count = story["count"]
        self.character_layers = character_layers or {}

    def stage(self, beat, index, revealed=True, *, scale=1):
        offset = index - beat["frame"]
        progress = offset / max(1, beat["stop"] - beat["frame"] - 1)
        size = self.layout.stage_size
        native = getattr(self.scene, "DRAW_SIZE", size)
        if self.full_bleed and native != size:
            width, height = size
            source = (native[0], round(native[0] * height / width))
            origin = (0, (source[1] - native[1]) // 2)
            image = self.scene.backdrop(source, beat, offset, art_top=origin[1]).copy()
        else:
            origin = tuple((base - custom) // 2 for base, custom in zip(size, native))
            image = self.scene.backdrop(size, beat, offset).copy()
        art = image if native == image.size else Image.new("RGBA", native)
        draw = ImageDraw.Draw(art)
        paint = getattr(self.scene, "paint_scene", None)
        render_scene = partial(paint, art) if paint else self.scene.draw_scene
        labels = []

        def stage_label(x, y, value, color, size):
            if self.smooth_text:
                labels.append((x, y, value, color, size))
                return
            draw.text((x, y), value, fill=color, font=font(MONO, size), anchor="mm",
                      stroke_width=2, stroke_fill=self.matte)

        layer = self.character_layers.get(index)
        foreground = None
        if layer is None:
            render_scene(draw, stage_label, art.size, beat, offset, progress, revealed)
        else:
            def place_character():
                nonlocal foreground
                image.paste(art, origin, art)
                art.paste((0, 0, 0, 0), (0, 0, *native))
                foreground = Image.new("RGBA", image.size)

            render_scene(draw, stage_label, art.size, beat, offset, progress, revealed,
                         place_character=place_character)
        if art is not image:
            if foreground is None:
                image.paste(art, origin, art)
            else:
                foreground.paste(art, origin)

        bounds = (0, 0, *image.size)
        camera = getattr(self.scene, "camera_box", None)
        crop = camera(beat, offset) if camera else None
        if crop:
            if self.full_bleed:
                left, top, right, bottom = crop
                crop_height = round((right - left) * size[1] / size[0])
                top = max(0, min(image.height - crop_height, origin[1] + (top + bottom - crop_height) // 2))
                bounds = (left, top, right, top + crop_height)
            elif art is image:
                bounds = crop
        zoom_box = (0, 0, *size)
        if "punch_in" in beat:
            zoom = 1 + (beat["punch_in"] - 1) * ease(offset / (FPS * .35))
            width, height = size
            margin_x = round(width * (1 - 1 / zoom) / 2)
            margin_y = round(height * (1 - 1 / zoom) / 2)
            zoom_box = (margin_x, margin_y, width - margin_x, height - margin_y)

        target = tuple(dimension * scale for dimension in size)

        def raster(pixels):
            pixels = pixels.resize(size, Image.Resampling.NEAREST, box=bounds)
            return pixels.resize(target, Image.Resampling.NEAREST, box=zoom_box)

        image = raster(image)
        if foreground is not None or labels:
            left, top, right, bottom = bounds
            zx, zy, zr, zb = zoom_box
            sx, sy = (right - left) / size[0], (bottom - top) / size[1]
            from_x, from_y = left + zx * sx, top + zy * sy
            rx = target[0] / ((zr - zx) * sx)
            ry = target[1] / ((zb - zy) * sy)
            if foreground is not None:
                x = origin[0] + layer.x / layer.scale - from_x
                y = origin[1] + layer.y / layer.scale - from_y
                pos = round(x * rx), round(y * ry)
                with layer.open() as sprite:
                    width = round((x + sprite.width / layer.scale) * rx) - pos[0]
                    height = round((y + sprite.height / layer.scale) * ry) - pos[1]
                    sprite = sprite.resize((width, height), Image.Resampling.LANCZOS)
                image = image.convert("RGBA")
                image.alpha_composite(sprite, pos)
                image.alpha_composite(raster(foreground))
                image = image.convert("RGB")
            if labels:
                draw = ImageDraw.Draw(image)
                safe = SafeArea.for_frame(target, 'shorts')
                for x, y, value, color, label_size in labels:
                    x, y = (origin[0] + x - from_x) * rx, (origin[1] + y - from_y) * ry
                    if safe.left <= x <= safe.right and safe.top <= y <= safe.bottom:
                        safe.highlighted(draw, (x, y - 6 * scale), (value,), 0,
                                         max(15, label_size + 1) * scale, safe.width, accent=color)
        return image

    def title(self, draw, index, *, scale=1):
        if index >= round(self.story["ui_rules"].get("header_max_sec", 3) * FPS):
            return
        layout = self.layout
        x, y = layout.header
        title = self.story["ui_rules"]["header_text"]
        if self.smooth_text:
            safe = SafeArea.for_frame(tuple(n * scale for n in layout.size), 'shorts')
            safe.highlighted(draw, (safe.center, y * scale), (title,), -1, 25 * scale, safe.width)
            return
        if self.full_bleed:
            self.safe.highlighted(draw, (self.safe.center, y), (title,), -1, 25, self.safe.width, face=MONO)
            return
        anchor = "lt" if layout.telemetry else "mt"
        bounds = SafeArea(layout.stage[0], y, layout.stage[2], layout.stage[1] - 3)
        bounds.text(draw, (x, y), title, 25, WHITE, anchor, face=MONO)

    def frame(self, index, *, overlays=True, scale=1):
        beat_index = bisect_right(self.starts, index) - 1
        beat = self.beats[beat_index]
        transition = beat.get("transition_in", "none")
        offset = index - beat["frame"]
        scan_offset = offset - round(beat.get("transition_delay_sec", 0) * FPS)
        delayed_scan = transition == "xray_scan_06s" and scan_offset < 0
        stage = self.stage(beat, index, revealed=not delayed_scan, scale=scale)
        scanning = transition == "xray_scan_06s" and 0 <= scan_offset < FRAMES[transition]
        if scanning:
            stage = xray_scan(self.stage(beat, index, revealed=False, scale=scale), stage, scan_offset, scale=scale)
        elif transition == "split_wipe_5f" and offset < FRAMES[transition] and beat_index:
            stage = split_wipe(self.stage(self.beats[beat_index - 1], index - offset - 1, scale=scale),
                               stage, offset, scale=scale)
        elif transition == "impact_shake_6f" and offset < FRAMES[transition]:
            stage = impact_shake(stage, offset, scale=scale)

        layout = self.layout
        if self.full_bleed:
            image = stage
        else:
            image = Image.new("RGB", tuple(dimension * scale for dimension in layout.size), self.matte)
            image.paste(stage, tuple(value * scale for value in layout.stage[:2]))
        if not overlays:
            return image
        if self.smooth_text:
            self.draw_smooth_hud(image, index, scale, beat, scanning)
            return image
        hud = image if scale == 1 else Image.new("RGBA", layout.size)
        draw = ImageDraw.Draw(hud)
        if self.full_bleed:
            draw.text(layout.watermark, WATERMARK, font=font(MONO, 10), fill=WHITE, anchor="mm",
                      stroke_width=1, stroke_fill=self.matte)
        else:
            draw.rectangle((layout.stage[0], layout.stage[1], layout.stage[2] - 1, layout.stage[3] - 1),
                           outline=self.scene.FRAME_EDGE)
            label(draw, layout.watermark, WATERMARK, "#8D96A3", anchor="lt")
        self.title(draw, index)
        if layout.telemetry:
            draw.rectangle(layout.telemetry, fill=self.matte, outline=self.scene.FRAME_EDGE)
            label(draw, (layout.telemetry[0] + 12, 75), self.scene.TELEMETRY, CYAN, 14, "lt")
            label(draw, (layout.telemetry[0] + 12, 101), f"{index / FPS:06.2f} s", WHITE, 18, "lt")
        if scanning:
            stage_hud = "[ X-RAY: ON ]"
            color = CYAN
        elif beat.get("badge") and offset < min(FPS, beat["stop"] - beat["frame"]):
            stage_hud = beat["badge"]
            color = AMBER
        else:
            stage_hud = ""
        if stage_hud:
            if self.full_bleed:
                self.safe.highlighted(draw, (self.safe.left, 105), (stage_hud,), 0, 11, self.safe.width,
                                      align="left", face=MONO, accent=color)
            else:
                draw.text((layout.stage[0] + 8, layout.stage[1] + 8), stage_hud, fill=color,
                          font=font(MONO, 10), anchor="lt", stroke_width=2, stroke_fill=self.matte)

        words, active = self.captions.caption(index)
        if words:
            key = beat.get("caption_accents", {}).get(words[active].strip(".,!?").casefold()) if active >= 0 else None
            x, y = layout.caption
            bounds = self.safe if self.full_bleed else SafeArea(
                x - layout.caption_width // 2, y - 20, x + layout.caption_width // 2, y + 22)
            turn = speaker_at(beat, index)
            speaker = turn["speaker"] if turn else None
            speaker_color = SPEAKER_COLORS.get(speaker, AMBER)
            if self.full_bleed and speaker in SPEAKER_COLORS and index - turn["frame"] < 23:
                bounds.highlighted(draw, (x, y - 22), (speaker.upper(),), 0, 11, layout.caption_width,
                                   face=MONO, accent=speaker_color)
            bounds.highlighted(draw, (x, y), words, active, 24 if not layout.telemetry else 18,
                               layout.caption_width - 6, accent=CAPTION_COLORS.get(key, speaker_color))
        if scale != 1:
            hud = hud.resize(image.size, Image.Resampling.NEAREST)
            image.paste(hud, (0, 0), hud)
        return image

    def draw_smooth_hud(self, image, index, scale, beat, scanning):
        draw = ImageDraw.Draw(image)
        safe = SafeArea.for_frame(image.size, 'shorts')
        draw.text((safe.center, self.layout.watermark[1] * scale), WATERMARK,
                  fill=WHITE, font=font(SANS, 12 * scale), anchor='mm', stroke_width=scale,
                  stroke_fill=self.matte)
        self.title(draw, index, scale=scale)
        if scanning:
            safe.highlighted(draw, (safe.left, 100 * scale), ('X-ray',), 0, 15 * scale,
                             safe.width, align='left', accent=CYAN)
        words, active = self.captions.caption(index)
        if words:
            key = beat.get('caption_accents', {}).get(words[active].strip('.,!?').casefold()) if active >= 0 else None
            safe.highlighted(draw, (safe.center, self.layout.caption[1] * scale), words, active,
                             28 * scale, safe.width, accent=CAPTION_COLORS.get(key, AMBER))
