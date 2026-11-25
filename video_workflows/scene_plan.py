"""Validate the scene data for a story-driven 2.5D episode."""

from math import isfinite
import re

SHAPES = {"box", "sphere", "cone", "cylinder", "ridge", "water"}
ASSEMBLIES = {
    "broadleaf": 1.75, "fern": .35, "tarp": .86, "radio": .42,
    "dock": .34, "beacon": 1.70, "lifebuoy": .56,
}
ASSETS = SHAPES | ASSEMBLIES.keys()
WEATHER = {"clear", "rain", "mist"}
FRAMING = {"wide": 5.6, "medium": 3.65, "close": 1.75}
ACTIONS = {"idle", "walk", "look", "signal"}


def number(value, lo, hi, field):
    if type(value) not in (int, float) or not isfinite(value) or not lo <= value <= hi:
        raise ValueError(f"{field} must be a number from {lo} to {hi}")


def vector(value, length, lo, hi, field):
    if not isinstance(value, list) or len(value) != length:
        raise ValueError(f"{field} needs {length} coordinates")
    for component in value:
        number(component, lo, hi, field)


def color(value, field):
    if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        raise ValueError(f"{field} needs a six-digit hex color")


def known(value, choices):
    return isinstance(value, str) and value in choices


def named_entries(value, field, *, empty=False):
    if not isinstance(value, dict) or (not value and not empty):
        raise ValueError(f"{field} needs named entries")
    for name, spec in value.items():
        if not name or not isinstance(spec, dict):
            raise ValueError(f"{field} needs named objects")
    return value.items()


def objects(value, field, *, empty=False):
    if not isinstance(value, list) or (not value and not empty) or not all(isinstance(item, dict) for item in value):
        raise ValueError(f"{field} needs an array of objects")
    return value


def validate(config):
    ids_by_location = {}
    cast = dict(named_entries(config.get("cast", {}), "cast", empty=True))
    for name, actor in cast.items():
        color(actor.get("color"), f"cast.{name}.color")
        number(actor.get("height", 1.40), .3, 4, f"cast.{name}.height")
        if actor.get("headwear", "hood") not in ("hood", "cap"):
            raise ValueError(f"cast.{name}.headwear must be hood or cap")

    for name, location in named_entries(config.get("locations"), "locations"):
        path = f"locations.{name}"
        sky = location.get("sky")
        if not isinstance(sky, list) or len(sky) != 2:
            raise ValueError(f"{path}.sky needs two colors")
        for value in sky:
            color(value, f"{path}.sky")
        if not known(location.get("weather", "clear"), WEATHER):
            raise ValueError(f"{path}.weather must be clear, rain or mist")
        if "light" in location:
            vector(location["light"], 3, -1, 1, f"{path}.light")
            if not any(location["light"]):
                raise ValueError(f"{path}.light needs a direction")
        ids_by_location[name] = by_id = {}
        for pos, item in enumerate(objects(location.get("objects"), f"{path}.objects")):
            field = f"{path}.objects[{pos}]"
            asset = item.get("asset")
            if not known(asset, ASSETS):
                raise ValueError(f"{field}.asset {asset!r} is unknown")
            vector(item.get("at"), 3, -40, 40, f"{field}.at")
            number(item.get("angle", 0), -360, 360, f"{field}.angle")
            if asset in SHAPES:
                vector(item.get("size"), 3, .004, 40, f"{field}.size")
                color(item.get("color"), f"{field}.color")
            else:
                number(item.get("scale", 1), .05, 12, f"{field}.scale")
                if "color" in item:
                    color(item["color"], f"{field}.color")
            if "id" in item:
                identifier = item["id"]
                if not isinstance(identifier, str) or not identifier or identifier in by_id or identifier in cast:
                    raise ValueError(f"{field}.id must be unique in the location and distinct from cast IDs")
                by_id[identifier] = asset
            if "active" in item and (asset not in ("radio", "beacon") or type(item["active"]) is not bool):
                raise ValueError(f"{field}.active is a boolean for radios and beacons")
        for i, item in enumerate(objects(location.get("scatter", []), f"{path}.scatter", empty=True)):
            field = f"{path}.scatter[{i}]"
            if item.get("asset") not in ("broadleaf", "fern", "ridge", "sphere"):
                raise ValueError(f"{field}.asset must be broadleaf, fern, ridge or sphere")
            vector(item.get("bounds"), 4, -40, 40, f"{field}.bounds")
            x0, z0, x1, z1 = item["bounds"]
            if x1 <= x0 or z1 <= z0:
                raise ValueError(f"{field}.bounds needs increasing x and z ranges")
            count = item.get("count")
            if type(count) is not int or not 1 <= count <= 60:
                raise ValueError(f"{field}.count must be an integer from 1 to 60")
            vector(item.get("scale"), 2, .05, 12, f"{field}.scale")
            if item["scale"][0] > item["scale"][1]:
                raise ValueError(f"{field}.scale needs increasing scale limits")
            color(item.get("color"), f"{field}.color")

    for i, beat in enumerate(objects(config.get("beats"), "beats")):
        field = f"beats[{i}]"
        name = beat.get("location")
        if not known(name, ids_by_location):
            raise ValueError(f"{field}.location {name!r} needs a matching entry in locations")
        actors = set()
        for j, actor in enumerate(objects(beat.get("actors", []), f"{field}.actors", empty=True)):
            key = actor.get("id")
            path = f"{field}.actors[{j}]"
            if not known(key, cast) or key in actors:
                raise ValueError(f"{path}.id needs a unique entry from cast")
            actors.add(key)
            vector(actor.get("at"), 3, -40, 40, f"{path}.at")
            action = actor.get("action", "idle")
            if not known(action, ACTIONS):
                raise ValueError(f"{path}.action must be idle, walk, look or signal")
            if action == "walk":
                vector(actor.get("to"), 3, -40, 40, f"{path}.to")
                if actor["at"] == actor["to"]:
                    raise ValueError(f"{path}.to must differ from at for a walking action")
            elif "to" in actor:
                raise ValueError(f"{path}.to needs the walk action")
        camera = beat.get("camera")
        if not isinstance(camera, dict):
            raise ValueError(f"{field}.camera needs a visual focus")
        focus = camera.get("focus")
        if isinstance(focus, str):
            if focus not in actors and focus not in ids_by_location[name]:
                raise ValueError(f"{field}.camera.focus {focus!r} is absent from the shot")
        else:
            vector(focus, 3, -40, 40, f"{field}.camera.focus")
        if not known(camera.get("shot", "medium"), FRAMING):
            raise ValueError(f"{field}.camera.shot must be wide, medium or close")
        number(camera.get("angle", 20), -360, 360, f"{field}.camera.angle")
        number(camera.get("sweep", 3), -90, 90, f"{field}.camera.sweep")
        number(camera.get("tilt", 12), -15, 60, f"{field}.camera.tilt")
        number(camera.get("push", .06), -.5, .5, f"{field}.camera.push")
        if "height" in camera:
            number(camera["height"], .3, 18, f"{field}.camera.height")
        if "activate" in beat:
            event = beat["activate"]
            key = event.get("id") if isinstance(event, dict) else None
            if not known(key, ids_by_location[name]) or ids_by_location[name][key] not in ("radio", "beacon"):
                raise ValueError(f"{field}.activate needs a named radio or beacon in the location")
            number(event.get("at"), 0, .999, f"{field}.activate.at")
