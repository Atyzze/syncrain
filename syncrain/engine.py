"""Host-side pieces of the engine that must match the web runner bit for bit.

Everything random happens on the GPU from integer hashes; the host only provides
  * the time, split into whole seconds since EPOCH0 and the fraction of the second,
  * the channel seed (32-bit FNV-1a of the channel name, UTF-8),
  * static tables (glyph lookup, words, colours) from themes.json, whose presets ("themes") are
    where the settings start (`compose`).
"""
import json
import math
import os

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


THEMES_CONTRACT = "syncrain-themes-3"


def load_meta(data_dir=DATA_DIR):
    with open(os.path.join(data_dir, "themes.json"), encoding="utf-8") as fh:
        meta = json.load(fh)
    if meta.get("contract") != THEMES_CONTRACT:
        raise RuntimeError(f"themes.json is {meta.get('contract')!r}, this code reads {THEMES_CONTRACT!r}")
    return meta


def channel_seed(name: str) -> int:
    h = 0x811C9DC5
    for b in name.encode("utf-8"):
        h ^= b
        h = (h * 0x01000193) & 0xFFFFFFFF
    return h


def split_time(unix_seconds: float, epoch0: int):
    """(whole seconds since epoch0 as uint32, fraction of the second), same as the web runner."""
    ms = math.floor(unix_seconds * 1000.0 + 1e-6)       # millisecond grid, like Date.now()
    whole = ms // 1000
    return (whole - epoch0) & 0xFFFFFFFF, (ms - whole * 1000) / 1000.0


#: The smallest cell, in the screen's own pixels: a screen narrower than the stream's columns at this
#: size shows the middle of the stream, as a narrow window on it.
MIN_CELL = 12.0


def geometry(w: int, h: int, cols: int, scale: float = 1.0) -> dict:
    """The grid of a w x h viewport (pixels drawn) at `scale` of the screen's own pixels (--scale
    below 1 draws fewer): the same columns at any scale, since the smallest cell is the screen's.
    Every host computes this as it is here (renderer.py, native/timing.c, index.html)."""
    cell = max(w / cols, MIN_CELL * scale)
    qw, qh = max(16, round(w / 4)), max(9, round(h / 4))
    return {"cell": cell, "col0": (cols - w / cell) / 2, "rows": int(-(-h // cell)), "qw": qw, "qh": qh,
            "sigma": 0.2 * cell / 4, "step_h": (1.0 / qw, 0.0), "step_v": (0.0, 1.0 / qh)}


#: The snow's layers a frame can have (snow.frag's arrays).
SNOW_LAYERS = 4


def flake_grid(w: int, h: int, cells) -> tuple:
    """The squares a w x h viewport's snow is looked for in, one a cell of each layer's grid
    (`cells`: each layer's cell, in 1/1080 of the height): for each of the four layers how many
    across and down, the count up to its end, and a 0 (flakes.vert's uFlakes)."""
    u = h / 1080.0
    out, end = [], 0
    for i in range(SNOW_LAYERS):
        across, down = 1, 0
        if i < len(cells):
            # as many as can show a part of themselves, wherever the grid has moved to
            across, down = math.ceil(w / u / cells[i]) + 1, math.ceil(1080.0 / cells[i]) + 1
        end += across * down
        out += [float(across), float(down), float(end), 0.0]
    return tuple(out)


def grid_rows(width: int, height: int, cols: int) -> int:
    return math.ceil(height / (width / cols))


def cover_fit(screen_w, screen_h, img_w, img_h):
    """uv transform so an image covers the screen without distortion: uv = screen_uv * scale + offset."""
    sa, ia = screen_w / screen_h, img_w / img_h
    if sa > ia:
        k = ia / sa
        return (1.0, k), (0.0, 0.5 - 0.5 * k)
    k = sa / ia
    return (k, 1.0), (0.5 - 0.5 * k, 0.0)


#: The shortest period of any motion, in seconds: shorter would flash (and 1e-320 overflowed).
SHORTEST_PERIOD = 10.0


def cycles_per_hour(seconds) -> float:
    """Whole cycles per hour for a period in seconds (0 or less: off), so the motion has no seam at the hour."""
    if not seconds or seconds <= 0:
        return 0.0
    return float(max(1, round(3600.0 / max(float(seconds), SHORTEST_PERIOD))))


#: The settings `compose` puts over a preset, by their command-line names (the options' dests).
LOOK_OPTIONS = ("rain_colors", "glow_color", "background_colors", "vignette", "logo_size", "logo_cycle",
                "logo_color", "cycle", "flavours", "flavour_layout", "words")


def default_preset(meta) -> str:
    """The preset with nothing said (themes.json's "default")."""
    return meta.get("default", "nixos")


#: What --rainbow all cycles the rain at, in seconds a turn of the hue wheel, so a setting that
#: names it keeps the picture it had.
ALL_CYCLE = 600


def colour(value):
    """A colour as the settings give it: "#rrggbb" (each channel c/255, to 4 places, as the presets
    are written) or three numbers 0 to 1. ValueError if it is neither."""
    if isinstance(value, str):
        h = value.strip()
        # six hex digits and nothing else: int() also takes "-1" and " 1", which are no colour
        if len(h) == 7 and h[0] == "#" and all(c in "0123456789abcdefABCDEF" for c in h[1:]):
            return [round(int(h[i:i + 2], 16) / 255, 4) for i in (1, 3, 5)]
        raise ValueError(f"not a colour: {value!r} (#rrggbb)")
    if isinstance(value, (list, tuple)) and len(value) == 3 and all(
            isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 1 for v in value):
        return [float(v) for v in value]
    raise ValueError(f"not a colour: {value!r} (#rrggbb, or three numbers 0 to 1)")


def compose(meta, preset=None, rainbow=None, rain_colors=None, glow_color=None, background_colors=None,
            vignette=None, logo_size=None, logo_cycle=None, logo_color=None, cycle=None, flavours=None,
            flavour_layout=None, words=None):
    """The look a frame is drawn with: a preset (themes.json's "themes") with the settings over it.
    The page does the same (`composeLook` in index.html)."""
    th = json.loads(json.dumps(meta["themes"][preset or default_preset(meta)]))
    if rainbow == "off":
        th["logo"]["hueCycle"] = 0
    elif rainbow == "all":
        th["rain"]["cycle"] = ALL_CYCLE
    if logo_cycle is not None:
        th["logo"]["hueCycle"] = logo_cycle
    if cycle is not None:
        th["rain"]["cycle"] = cycle
    if rain_colors is not None:
        for key, value in zip(("deep", "mid", "pale", "head"), rain_colors):
            th["colors"][key] = colour(value)
    if glow_color is not None:
        th["colors"]["glow"] = colour(glow_color)
    if background_colors is not None:
        for key, value in zip(("top", "bottom", "center"), background_colors):
            th["background"][key] = colour(value)
    if vignette is not None:
        th["background"]["vignette"] = float(vignette)
    if logo_size is not None:
        th["logo"]["size"] = float(logo_size)
    if logo_color is not None:                # one colour over the logo's own ("" for its own again)
        if logo_color == "":
            th["logo"].pop("color", None)
        else:
            th["logo"]["color"] = colour(logo_color)
    if flavours is not None:
        th["rain"]["flavours"] = int(flavours)
    if flavour_layout is not None:
        th["rain"]["flavourLayout"] = flavour_layout
    if words is not None:
        th["wordText"] = list(words)
    return th


def motion(theme, spin=None, drift=None):
    """Anti burn-in motion for a look: logo spin, colour cycles and drift (shader uniforms)."""
    logo, rain = theme["logo"], theme["rain"]
    return {
        "uSpinCph": cycles_per_hour(logo.get("spin", 0) if spin is None else spin),
        "uLogoHueCph": cycles_per_hour(logo.get("hueCycle", 0)),
        "uRainHueCph": cycles_per_hour(rain.get("cycle", 0)),
        "uDrift": float(logo.get("drift", 0.0) if drift is None else drift),
    }


#: Each picture option's range, and what the preset says when the option is not given.
LOOK = {"speed": (0.25, 4.0), "density": (0.0, 2.3), "glow": (0.0, 2.0), "bloom": (0.0, 2.0),
        "hieroglyphs": (0.0, 1.0)}


def look(theme, speed=None, density=None, snow=None, glow=None, bloom=None, hieroglyphs=None):
    """The picture options as multipliers of the preset's own values, the share of hieroglyphs among
    the changing glyphs (None: as the symbol sets say), and whether the snow falls. An option not
    given is where the preset puts its slider (its "look"; 1 where it says nothing), so a settings
    file that names the preset's own values draws what no settings file draws."""
    given = dict(speed=speed, density=density, glow=glow, bloom=bloom, hieroglyphs=hieroglyphs)
    preset = theme.get("look", {})
    out = {}
    for key, value in given.items():
        lo, hi = LOOK[key]
        if value is None:
            if key == "hieroglyphs":          # the sets' own share (syncrain/glyphs.py)
                out[key] = None
                continue
            value = preset.get(key, 1.0)
        out[key] = float(min(hi, max(lo, value)))
    if snow is None:                          # as the preset has it
        out["snow"] = bool(theme.get("snowDefault", True))
    else:
        out["snow"] = snow if isinstance(snow, bool) else snow != "off"
    return out
