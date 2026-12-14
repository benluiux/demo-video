# Builds a narrated product video from a tour.json.
#
# Scene types: framed stills (an app window with a title bar, a slow eased zoom, a ring that fades in around
# the detail the line talks about), before/after wipes, recorded clips, title cards, stats and list cards, and
# "story" scenes drawn from a JSON list of elements (people, speech bubbles, text, cards, chips, stamps,
# stickers). Overlays (stickers with animations, chapter/strip/tag pills) go on top of any scene. The audio is
# the narration, small sound effects (pop, chime, scratch) and a music bed ducked under the narration, set to a
# fixed loudness. Output: a master, a smaller share copy and captions (.srt).
#
# usage: uv run --with pillow python build_tour.py <tour.json>
# Paths in tour.json are relative to the file. See tour.example.json and references/stills-tour.md.
# ffmpeg: $FFMPEG/$FFPROBE, else bin/ffmpeg beside tour.json, else the one on PATH (needs libx264, ebur128).
import json, math, os, random, shutil, subprocess, sys, zlib
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageStat

if len(sys.argv) != 2:
    raise SystemExit("usage: build_tour.py <tour.json>")
CFG_PATH = os.path.abspath(sys.argv[1])
ROOT = os.path.dirname(CFG_PATH)
HERE = os.path.dirname(os.path.abspath(__file__))
try:
    CFG = json.load(open(CFG_PATH))
except (OSError, ValueError) as e:
    raise SystemExit(f"cannot read {CFG_PATH}: {e}")


def fail(where, msg):
    raise SystemExit(f"tour.json: {where}: {msg}")


def rel(p):
    return p if os.path.isabs(p) else os.path.join(ROOT, p)


def tool(name):
    env = os.environ.get(name.upper())
    local = os.path.join(ROOT, "bin", name)
    found = env or (local if os.path.exists(local) else shutil.which(name))
    if not found:
        raise SystemExit(f"{name} not found: set ${name.upper()} or put it in bin/ beside tour.json")
    return found


W, H, S = 1920, 1080, 2  # output size; stills are composed at S times that so the zoom has pixels to spare
FPS, XF, LEAD, TAIL = 30, 0.4, 0.45, 0.75
RING_AT, RING_FADE = 0.9, 0.45
POP = [0.2, 0.55, 0.9, 1.12, 1.06, 1.0]  # sticker scale per frame as it appears

# ---------------------------------------------------------------------------------------------------------
# Validation: every problem in tour.json stops the build with the scene index and the key.

THEME_DEFAULT = {
    "bg_top": [34, 36, 42], "bg_bottom": [18, 19, 23],  # background gradient
    "fg": [255, 255, 255], "muted": [176, 180, 190],  # text on the background
    "accent": [79, 110, 247], "ring": None,  # pills, underlines; the ring colour (default: accent)
    "ring_dim": 78,  # how much a ring darkens the rest of the still, 0-255
    "dark": [24, 25, 30],  # dark pills, dark speech bubbles
    "card": [246, 246, 248], "ink": [30, 30, 34], "card_muted": [130, 134, 142],  # light cards and their text
    "window_bar": [232, 232, 236], "window_text": [110, 112, 120],  # the app window's title bar
    "good": [34, 197, 94], "bad": [239, 68, 68], "warn": [250, 204, 21],
    "skin": [241, 198, 160], "hair": [60, 45, 35],  # story avatars
    "confetti": None,  # colours of drawn confetti (default: accent, teal, yellow, pink, white)
}
COLOR_NAMES = sorted(k for k in THEME_DEFAULT if k not in ("ring_dim", "confetti", "ring"))
TOP_KEYS = {"name", "out", "stills", "before_stills", "voice", "lines", "still_size", "window_label", "theme",
            "accent", "bg", "music", "music_rel_lu", "target_lufs", "wipe", "share_max_mb", "clip_timing",
            "corner_patch", "pop_db", "chime_db", "scratch_db", "before_label", "after_label", "scenes"}
KINDS = ["card", "still", "before", "after", "clip", "stats", "list", "story"]
COMMON = {"key", "voices", "dur", "hold", "xf", "trans", "overlays", "chime", "scratch", "music_start", "url",
          "paint"}
KIND_KEYS = {
    "card": {"card", "icon"},
    "still": {"still", "dir", "z", "ring", "focus", "hide_below"},
    "before": {"before", "z", "focus"},
    "after": {"after", "dir", "z", "ring", "focus", "hide_below"},
    "clip": {"clip", "drop", "end"},
    "stats": {"stats", "title", "icon", "count", "count_at"},
    "list": {"list", "title", "icon", "bullet", "list_at", "gap"},
    "story": {"story", "freeze_at", "freeze_at_line", "freeze_at_offset", "freeze_at_end", "freeze_dim"},
}
ANIMS = {"pop", "stamp", "shake", "swing", "wave", "wiggle", "twinkle", "hammer", "float", "confetti", "burst",
         "snow", "sweep", "crawl", "zoom", "drop", "check", "cross", "alert", "checks", "pulse", "retry",
         "confetti2", "sparkle"}
OVERLAY_KEYS = {"emoji", "chapter", "strip", "tag", "icon", "anim", "x", "y", "size", "at", "at_frame", "at_line",
                "at_offset", "at_end", "sound", "to", "dur", "n", "pieces", "count", "points", "gap", "color", "main"}


def moment_keys(prefix):
    # A moment is "<prefix>" in seconds, or "<prefix>_line" (a voice key of the scene) plus "<prefix>_offset"
    # seconds, counted from the line's start, or from its end with "<prefix>_end": true.
    return {prefix, f"{prefix}_line", f"{prefix}_offset", f"{prefix}_end"}


STORY_COMMON = ({"type", "x", "y", "fade", "enter", "from", "rot", "bob", "move_to", "move_for", "scale_to"}
                | moment_keys("at") | moment_keys("until") | moment_keys("move_at") | moment_keys("shake_at"))
STORY_TYPES = {  # type: (its own keys, required keys)
    "avatar": ({"scale", "shirt", "hair", "skin", "name", "stress", "frown_for", "blink"} | moment_keys("frown_at"),
               set()),
    "bubble": ({"text", "dark", "tail", "size"}, {"text"}),
    "text": ({"text", "size", "bold", "color", "align"}, {"text"}),
    "title": ({"text", "sub", "size", "sub_size", "dim", "color"}, {"text"}),
    "card": ({"w", "title", "subtitle", "rows", "row_gap", "note", "note_color", "icon"} | moment_keys("note_at"),
             set()),
    "chip": ({"text", "icon", "style", "size"}, {"text"}),
    "stamp": ({"text", "color", "size"}, {"text"}),
    "sticker": ({"emoji", "size"}, {"emoji"}),
    "dim": ({"alpha"}, set()),
}
ENTERS = {"fade", "pop", "stamp", "slide", "none"}


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def need_nums(where, key, v, n=None):
    if not isinstance(v, list) or not all(is_num(x) for x in v) or (n is not None and len(v) != n):
        fail(where, f"'{key}' must be a list of {n or 'some'} numbers, got {json.dumps(v)}")


def need_num(where, key, v):
    if not is_num(v):
        fail(where, f"'{key}' must be a number, got {json.dumps(v)}")


def need_str(where, key, v):
    if not isinstance(v, str) or not v:
        fail(where, f"'{key}' must be a non-empty string, got {json.dumps(v)}")


def need_color(where, key, v, theme_names=True):
    if theme_names and isinstance(v, str) and v in COLOR_NAMES:
        return
    if not (isinstance(v, list) and len(v) == 3 and all(isinstance(x, int) and 0 <= x <= 255 for x in v)):
        fail(where, f"'{key}' must be [r, g, b] (0-255)" +
             (f" or a theme colour name ({', '.join(COLOR_NAMES)})" if theme_names else "") + f", got {json.dumps(v)}")


def check_keys(where, d, allowed):
    if not isinstance(d, dict):
        fail(where, f"must be an object, got {json.dumps(d)}")
    for k in d:
        if k not in allowed and not k.startswith("_"):  # keys starting with "_" are comments
            fail(where, f"unknown key '{k}' (allowed: {', '.join(sorted(allowed))})")


def check_moments(where, d, voice_keys, prefixes):
    for p in prefixes:
        if p in d:
            need_num(where, p, d[p])
        if f"{p}_offset" in d:
            need_num(where, f"{p}_offset", d[f"{p}_offset"])
        if f"{p}_line" in d and d[f"{p}_line"] not in voice_keys:
            fail(where, f"'{p}_line' is {json.dumps(d[f'{p}_line'])}, which is not a voice of this scene "
                        f"({', '.join(voice_keys) or 'it has none'})")


def scene_kind(sc, where):
    found = [k for k in KINDS if k in sc]
    if len(found) != 1:
        fail(where, f"a scene needs exactly one of {', '.join(KINDS)}; found {found or 'none'}")
    return found[0]


def voice_keys_of(sc, where):
    if "key" in sc and "voices" in sc:
        fail(where, "give 'key' or 'voices', not both")
    if "key" in sc:
        need_str(where, "key", sc["key"])
        return [sc["key"]]
    out = []
    if "voices" in sc:
        if not isinstance(sc["voices"], list) or not sc["voices"]:
            fail(where, "'voices' must be a non-empty list of keys or {\"key\", \"gap\"} objects")
        for j, v in enumerate(sc["voices"]):
            w = f"{where}.voices[{j}]"
            if isinstance(v, dict):
                check_keys(w, v, {"key", "gap"})
                need_str(w, "key", v.get("key"))
                if "gap" in v:
                    need_num(w, "gap", v["gap"])
                out.append(v["key"])
            else:
                need_str(w, "key", v)
                out.append(v)
    return out


def validate_story(where, sc, vk):
    check_moments(where, sc, vk, ["freeze_at"])
    if "freeze_dim" in sc:
        need_num(where, "freeze_dim", sc["freeze_dim"])
    els = sc["story"]
    if not isinstance(els, list) or not els:
        fail(where, "'story' must be a non-empty list of elements")
    for j, el in enumerate(els):
        w = f"{where}.story[{j}]"
        if not isinstance(el, dict) or el.get("type") not in STORY_TYPES:
            fail(w, f"'type' must be one of {', '.join(sorted(STORY_TYPES))}, got "
                    f"{json.dumps(el.get('type') if isinstance(el, dict) else el)}")
        extra, required = STORY_TYPES[el["type"]]
        check_keys(w, el, STORY_COMMON | extra)
        for k in required:
            if k not in el:
                fail(w, f"a {el['type']} needs '{k}'")
        for k in ("text", "sub", "name", "title", "subtitle", "note", "emoji", "icon"):
            if k in el:
                need_str(w, k, el[k])
        check_moments(w, el, vk, ["at", "until", "move_at", "shake_at", "frown_at", "note_at"])
        for k in ("x", "y", "fade", "rot", "bob", "move_for", "scale_to", "size", "scale", "stress",
                  "frown_for", "w", "row_gap", "sub_size", "dim", "alpha"):
            if k in el:
                need_num(w, k, el[k])
        for k in ("from", "move_to"):
            if k in el:
                need_nums(w, k, el[k], 2)
        for k in ("shirt", "hair", "skin", "color", "note_color"):
            if k in el:
                need_color(w, k, el[k])
        if "enter" in el and el["enter"] not in ENTERS:
            fail(w, f"'enter' must be one of {', '.join(sorted(ENTERS))}")
        if "align" in el and el["align"] not in ("left", "center", "right"):
            fail(w, "'align' must be left, center or right")
        if "tail" in el and el["tail"] not in ("left", "right", "none"):
            fail(w, "'tail' must be left, right or none")
        if "style" in el and el["style"] not in ("accent", "dark", "dashed"):
            fail(w, "'style' must be accent, dark or dashed")
        if "move_to" in el and moment(None, el, "move_at", check=True) is None:
            fail(w, "'move_to' needs 'move_at' or 'move_at_line'")
        if "rows" in el and (not isinstance(el["rows"], list) or not all(
                isinstance(r, str) or (isinstance(r, list) and len(r) == 2 and all(isinstance(x, str) for x in r))
                for r in el["rows"])):
            fail(w, "'rows' must be a list of \"text\" or [label, value] string pairs")


def validate(cfg):
    check_keys("top level", cfg, TOP_KEYS)
    for k in ("name", "out", "stills", "before_stills", "voice", "lines", "window_label", "music",
              "before_label", "after_label"):
        if k in cfg and not isinstance(cfg[k], str):
            fail("top level", f"'{k}' must be a string, got {json.dumps(cfg[k])}")
    for k in ("music_rel_lu", "target_lufs", "wipe", "share_max_mb", "pop_db", "chime_db", "scratch_db"):
        if k in cfg:
            need_num("top level", k, cfg[k])
    if "still_size" in cfg:
        need_nums("top level", "still_size", cfg["still_size"], 2)
    if "clip_timing" in cfg:
        need_nums("top level", "clip_timing", cfg["clip_timing"], 4)
    if "accent" in cfg:
        need_color("top level", "accent", cfg["accent"], False)
    if "bg" in cfg:
        if not isinstance(cfg["bg"], list) or len(cfg["bg"]) != 2:
            fail("top level", "'bg' must be [[top r, g, b], [bottom r, g, b]]")
        for c in cfg["bg"]:
            need_color("top level", "bg", c, False)
    if "theme" in cfg:
        th = cfg["theme"]
        check_keys("theme", th, set(THEME_DEFAULT))
        for k, v in th.items():
            if k == "ring_dim":
                need_num("theme", k, v)
            elif k == "confetti":
                if not isinstance(v, list) or not v:
                    fail("theme", "'confetti' must be a list of [r, g, b] colours")
                for c in v:
                    need_color("theme", "confetti", c, False)
            elif not k.startswith("_"):
                need_color("theme", k, v, False)
    scenes = cfg.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        fail("top level", "'scenes' must be a non-empty list")
    for i, sc in enumerate(scenes):
        where = f"scenes[{i}]"
        if not isinstance(sc, dict):
            fail(where, "a scene must be an object")
        kind = scene_kind(sc, where)
        check_keys(where, sc, COMMON | KIND_KEYS[kind])
        vk = voice_keys_of(sc, where)
        if kind == "after" and (i == 0 or "before" not in scenes[i - 1]):
            fail(where, "an 'after' scene must follow a 'before' scene")
        for k in ("dur", "hold", "xf", "chime", "count", "count_at", "list_at", "gap"):
            if k in sc:
                need_num(where, k, sc[k])
        for k in ("still", "before", "after", "url", "dir", "trans", "title"):
            if k in sc:
                need_str(where, k, sc[k])
        if "z" in sc:
            need_nums(where, "z", sc["z"], 2)
        if "ring" in sc:
            need_nums(where, "ring", sc["ring"], 4)
            r = sc["ring"]
            if r[0] >= r[2] or r[1] >= r[3]:
                fail(where, f"'ring' must be [x0, y0, x1, y1] with x0 < x1 and y0 < y1, got {r}")
        if "focus" in sc:
            need_nums(where, "focus", sc["focus"], 2)
        if "hide_below" in sc:
            need_num(where, "hide_below", sc["hide_below"])
        if "paint" in sc:
            if not isinstance(sc["paint"], list):
                fail(where, "'paint' must be a list of [x0, y0, x1, y1] or [x0, y0, x1, y1, sx, sy] boxes")
            for r in sc["paint"]:
                if not (isinstance(r, list) and len(r) in (4, 6) and all(is_num(x) for x in r)):
                    fail(where, f"each 'paint' box must be 4 or 6 numbers, got {json.dumps(r)}")
        if "card" in sc:
            c = sc["card"]
            if not (isinstance(c, list) and 1 <= len(c) <= 2 and all(isinstance(x, str) for x in c)):
                fail(where, f"'card' must be [title] or [title, subtitle], got {json.dumps(c)}")
        if "clip" in sc:
            need_str(where, "clip", sc["clip"])
            if not os.path.isdir(rel(sc["clip"])):
                fail(where, f"'clip' folder not found: {rel(sc['clip'])}")
            if "drop" in sc and not (isinstance(sc["drop"], list) and all(isinstance(x, int) for x in sc["drop"])):
                fail(where, "'drop' must be a list of 1-based frame numbers")
            if "end" in sc and not os.path.isfile(rel(sc["end"])):
                fail(where, f"'end' still not found: {rel(sc['end'])}")
        if "stats" in sc:
            st = sc["stats"]
            if not (isinstance(st, list) and st and all(isinstance(x, list) and len(x) == 2 and
                                                         all(isinstance(y, str) for y in x) for x in st)):
                fail(where, "'stats' must be a list of [value, label] string pairs, e.g. [[\"12\", \"sites\"]]")
        if "list" in sc:
            ls = sc["list"]
            if not (isinstance(ls, list) and ls and all(isinstance(x, str) or (isinstance(x, list) and len(x) == 2)
                                                        for x in ls)):
                fail(where, "'list' must be a list of lines: \"text\" or [icon, \"text\"]")
        if "scratch" in sc:
            v = sc["scratch"]
            if not (is_num(v) or v == "end" or v in vk):
                fail(where, f"'scratch' must be seconds, \"end\" or one of this scene's voice keys, got {json.dumps(v)}")
            if v == "end" and not vk:
                fail(where, "'scratch': \"end\" needs a voiced scene")
        if kind == "story":
            validate_story(where, sc, vk)
        if "overlays" in sc and not isinstance(sc["overlays"], list):
            fail(where, "'overlays' must be a list")
        for j, o in enumerate(sc.get("overlays", [])):
            w = f"{where}.overlays[{j}]"
            check_keys(w, o, OVERLAY_KEYS)
            found = [k for k in ("emoji", "chapter", "strip", "tag") if k in o]
            if len(found) != 1:
                fail(w, f"an overlay needs exactly one of emoji, chapter, strip, tag; found {found or 'none'}")
            need_str(w, found[0], o[found[0]])
            check_moments(w, o, vk, ["at"])
            if "at_frame" in o:
                if kind != "clip":
                    fail(w, "'at_frame' only works on a clip scene")
                if not isinstance(o["at_frame"], int) or o["at_frame"] == 0:
                    fail(w, "'at_frame' must be a frame number: 1 is the first, -1 the last")
            if "emoji" in o:
                anim = o.get("anim", "pop")
                for k in ("x", "y"):
                    if k not in o and anim != "checks":
                        fail(w, f"a sticker needs '{k}' (its centre, in 1920x1080 output pixels)")
                    if k in o:
                        need_num(w, k, o[k])
                if anim not in ANIMS:
                    fail(w, f"unknown anim '{anim}' (one of {', '.join(sorted(ANIMS))})")
                if anim == "checks" and "points" not in o:
                    fail(w, "anim 'checks' needs 'points': [[x, y], ...]")
                for k in ("to",):
                    if k in o:
                        need_nums(w, k, o[k], 2)
                for k in ("size", "dur", "n", "count", "gap"):
                    if k in o:
                        need_num(w, k, o[k])


def moment(sc, d, prefix, check=False):
    # Seconds into the scene for "<prefix>" or "<prefix>_line" (+ "_offset", "_end"); None when not given.
    if f"{prefix}_line" in d:
        if check:
            return 0.0
        key = d[f"{prefix}_line"]
        t = sc["_at"][key] + (sc["_dur"][key] if d.get(f"{prefix}_end") else 0.0)
        return t + float(d.get(f"{prefix}_offset", 0.0))
    if prefix in d:
        return float(d[prefix]) + float(d.get(f"{prefix}_offset", 0.0))
    return None


validate(CFG)
FF, FP = tool("ffmpeg"), tool("ffprobe")

# ---------------------------------------------------------------------------------------------------------
# Settings and theme.

NAME = CFG.get("name", "tour")
OUT = rel(CFG.get("out", "render")); os.makedirs(OUT, exist_ok=True)
WORK = os.path.join(OUT, "work"); os.makedirs(WORK, exist_ok=True)
# Overlay frames are read as numbered sequences, so frames left by an earlier build would play too.
for f in os.listdir(WORK):
    if f.startswith("o") and f.endswith(".png"):
        os.remove(os.path.join(WORK, f))

THEME = dict(THEME_DEFAULT)
if "accent" in CFG:  # older top-level names
    THEME["accent"] = CFG["accent"]
if "bg" in CFG:
    THEME["bg_top"], THEME["bg_bottom"] = CFG["bg"]
THEME.update({k: v for k, v in CFG.get("theme", {}).items() if not k.startswith("_")})
T = {k: tuple(v) for k, v in THEME.items() if isinstance(v, list) and len(v) == 3 and is_num(v[0])}
ACC = T["accent"]
RING = tuple(THEME["ring"]) if THEME["ring"] else ACC
FG, MUTED, DARK = T["fg"], T["muted"], T["dark"]
GREEN, RED = T["good"], T["bad"]
ACC_LIGHT = tuple(round(c + (255 - c) * 0.45) for c in ACC)
PALETTE = [tuple(c) for c in THEME["confetti"]] if THEME["confetti"] else \
    [ACC, (45, 212, 191), (250, 204, 21), (244, 114, 182), (255, 255, 255)]


def color(v, default):
    # A colour from tour.json: [r, g, b] or the name of a theme colour.
    if v is None:
        return default
    return T[v] if isinstance(v, str) else tuple(v)


MUSIC_REL = float(CFG.get("music_rel_lu", -13))  # music sits this many LU under the narration before ducking
TARGET_LUFS = float(CFG.get("target_lufs", -14.5))
WIPE = float(CFG.get("wipe", 0.9))
SHARE_MB = float(CFG.get("share_max_mb", 28))
BEFORE_LABEL, AFTER_LABEL = CFG.get("before_label", "Before"), CFG.get("after_label", "After")

SW, SH = CFG.get("still_size", [1512, 753])  # every still must be captured at this size
WW = 1700 * S
K = WW / SW
WH = round(WW * SH / SW)
BAR = 34 * S
WX, WY = (W * S - WW) // 2, (H * S - (WH + BAR)) // 2

# ---------------------------------------------------------------------------------------------------------
# Fonts.


def font_files():
    reg, bold = os.environ.get("FONT"), os.environ.get("FONT_BOLD")
    if reg:
        for f in (reg, bold):
            if f and not os.path.isfile(f):
                raise SystemExit(f"font not found: {f} (from $FONT / $FONT_BOLD)")
        return (reg, 0), (bold or reg, 0)
    mac = "/System/Library/Fonts/HelveticaNeue.ttc"
    if os.path.exists(mac):
        return (mac, 0), (mac, 1)
    for d, r, b in (("/usr/share/fonts/truetype/dejavu/", "DejaVuSans.ttf", "DejaVuSans-Bold.ttf"),
                    ("/usr/share/fonts/dejavu/", "DejaVuSans.ttf", "DejaVuSans-Bold.ttf"),
                    ("/usr/share/fonts/TTF/", "DejaVuSans.ttf", "DejaVuSans-Bold.ttf"),
                    ("/usr/share/fonts/truetype/liberation/", "LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf"),
                    ("/usr/share/fonts/liberation-sans/", "LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf"),
                    ("/usr/share/fonts/liberation/", "LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf")):
        if os.path.exists(d + r):
            return (d + r, 0), ((d + b) if os.path.exists(d + b) else d + r, 0)
    raise SystemExit("no font found: set FONT (and FONT_BOLD) to a .ttf/.ttc file, "
                     "or install Helvetica Neue (macOS), DejaVu Sans or Liberation Sans")


REG, BOLD = font_files()


@lru_cache(maxsize=None)
def font(size, bold=False):
    f = BOLD if bold else REG
    return ImageFont.truetype(f[0], round(size), index=f[1])


EMOJI_FONTS = ["/System/Library/Fonts/Apple Color Emoji.ttc",
               "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf",
               "/usr/share/fonts/noto/NotoColorEmoji.ttf",
               "/usr/share/fonts/google-noto-emoji/NotoColorEmoji.ttf"]


@lru_cache(maxsize=1)
def emoji_font():
    # Colour emoji fonts are bitmap fonts with fixed sizes: try Apple's largest (160), then Noto's (109).
    path = os.environ.get("EMOJI_FONT") or next((p for p in EMOJI_FONTS if os.path.exists(p)), None)
    if not path:
        raise SystemExit("no colour emoji font: set EMOJI_FONT, or use drawn shapes such as \":check\" instead of emoji")
    for size in (160, 137, 109):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    raise SystemExit(f"cannot load the emoji font {path}")


def emoji(ch, px):
    im = Image.new("RGBA", (220, 220), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((110, 110), ch, font=emoji_font(), embedded_color=True, anchor="mm")
    im = im.crop(im.getbbox() or (0, 0, 220, 220))
    return im.resize((max(1, px), max(1, round(px * im.height / im.width))), Image.LANCZOS)


# ---------------------------------------------------------------------------------------------------------
# Small image helpers.


def textlen(text, f):
    return ImageDraw.Draw(Image.new("RGBA", (1, 1))).textlength(text, font=f)


def with_alpha(im, a):
    if a >= 1:
        return im
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: round(v * max(0.0, a))))
    return im


def blit(base, im, x, y):
    # alpha_composite that accepts positions partly or fully off the canvas.
    x, y = round(x), round(y)
    if x >= base.width or y >= base.height or x + im.width <= 0 or y + im.height <= 0:
        return
    if x < 0 or y < 0:
        im = im.crop((max(0, -x), max(0, -y), im.width, im.height))
        x, y = max(0, x), max(0, y)
    if x + im.width > base.width or y + im.height > base.height:
        im = im.crop((0, 0, min(im.width, base.width - x), min(im.height, base.height - y)))
    base.alpha_composite(im, (x, y))


def ease_out(t):
    return 1 - (1 - min(1.0, max(0.0, t))) ** 3


def find_still(folder, name):
    for ext in ("", ".jpg", ".jpeg", ".png"):
        p = os.path.join(rel(folder), name + ext)
        if os.path.isfile(p):
            return p
    raise SystemExit(f"still not found: {name} in {rel(folder)}")


# A "before" still eases out to the full window and holds through the wipe, so the matching "after" scene
# starts on the same framing; the "after" scene wipes in from the left.
def normalise(sc):
    if "before" in sc:
        out = {k: v for k, v in sc.items() if k != "before"}
        return dict(out, still=sc["before"], dir=CFG.get("before_stills", "before"), z=sc.get("z", [1.04, 1.0]),
                    focus=sc.get("focus", [SW / 2, SH / 2]), label=BEFORE_LABEL, label_kind="before", hold=WIPE)
    if "after" in sc:
        out = {k: v for k, v in sc.items() if k != "after"}
        return dict(out, still=sc["after"], trans="wipeleft", xf=WIPE, label=AFTER_LABEL, label_kind="after")
    return sc


SCENES = [normalise(dict(sc)) for sc in CFG["scenes"]]


def dur(p):
    return float(subprocess.check_output([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]))


def run(args):
    subprocess.run([FF, "-y", "-v", "error", *args], check=True)


def canvas(sx, sy):
    return WX + sx * K, WY + BAR + sy * K


_BG = {}


def background(small=False):
    # The gradient background, at 2x for stills and at output size for drawn scenes.
    if "big" not in _BG:
        bg = Image.new("RGB", (W * S, H * S))
        d = ImageDraw.Draw(bg)
        top, bot = T["bg_top"], T["bg_bottom"]
        for y in range(H * S):
            t = y / (H * S)
            d.line([(0, y), (W * S, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bot)))
        _BG["small"] = bg.resize((W, H), Image.LANCZOS).convert("RGBA")
        _BG["big"] = bg
    return _BG["small" if small else "big"].copy()


def title_for(sc):
    # The text in the window's title bar for one scene: its page URL, so viewers see where each screen lives.
    return sc.get("url") or CFG.get("window_label", "")


def window(still, paint, title):
    im = Image.open(still).convert("RGB")
    if im.size != (SW, SH):
        raise SystemExit(f"{still} is {im.size[0]}x{im.size[1]}, but still_size in tour.json is {SW}x{SH}: "
                         "capture every still at the same size, or fix still_size")
    d = ImageDraw.Draw(im)
    if CFG.get("corner_patch", True):
        # A browser extension's screenshot can show its cursor overlay where the cursor was parked
        # (bottom-right); paint it with the page colour sampled just left of it.
        d.rectangle([SW - 20, SH - 16, SW, SH], fill=im.getpixel((SW - 30, SH - 3)))
    for r in paint or []:
        # Something the shot must not show (a toast, a dev badge): paint it with the colour at the sample
        # point, by default 15 px left of the box's middle.
        sx, sy = (r[4], r[5]) if len(r) >= 6 else (max(0, r[0] - 15), (r[1] + r[3]) // 2)
        d.rectangle(r[:4], fill=im.getpixel((min(SW - 1, sx), min(SH - 1, sy))))
    im = im.resize((WW, WH), Image.LANCZOS)
    win = Image.new("RGB", (WW, WH + BAR), T["window_bar"])
    d = ImageDraw.Draw(win)
    for i, c in enumerate([(236, 106, 94), (244, 191, 79), (98, 197, 84)]):
        cx, cy, r = (20 + i * 22) * S, BAR // 2, 6 * S
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c)
    if title:
        f = font(13 * S)
        d.text(((WW - d.textlength(title, font=f)) / 2, BAR / 2), title, font=f, fill=T["window_text"], anchor="lm")
    win.paste(im, (0, BAR))
    return win


def frame(still, paint, title):
    bg = background()
    win = window(still, paint, title)
    r = 14 * S
    mask = Image.new("L", win.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, win.width - 1, win.height - 1], r, fill=255)
    sh = Image.new("L", bg.size, 0)
    ImageDraw.Draw(sh).rounded_rectangle([WX, WY + 18 * S, WX + win.width, WY + win.height + 18 * S], r, fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(28 * S))
    bg.paste(Image.new("RGB", bg.size, (0, 0, 0)), (0, 0), sh)
    bg.paste(win, (WX, WY), mask)
    return bg


def ring_overlay(box):
    pad = 8 * S
    x0, y0 = canvas(box[0], box[1])
    x1, y1 = canvas(box[2], box[3])
    rect = [x0 - pad, y0 - pad, x1 + pad, y1 + pad]
    dim = int(THEME["ring_dim"])
    ov = Image.new("RGBA", (W * S, H * S), (0, 0, 0, dim))
    hole = Image.new("L", ov.size, 0)
    ImageDraw.Draw(hole).rounded_rectangle(rect, 10 * S, fill=255)
    ov.putalpha(Image.eval(hole, lambda v: dim - v * dim // 255))
    ImageDraw.Draw(ov).rounded_rectangle(rect, 10 * S, outline=RING + (255,), width=3 * S)
    return ov, rect


def card(title, sub, icon=None):
    bg = background()
    if icon:
        ic = sprite(icon, 150 * S)
        bg.paste(ic, (round(W * S / 2 - ic.width / 2), round(H * S / 2 - 330 * S)), ic)
    d = ImageDraw.Draw(bg)
    ft, fs = font(120 * S, bold=True), font(40 * S)
    d.text((W * S / 2, H * S / 2 - 30 * S), title, font=ft, fill=FG, anchor="ms")
    d.rectangle([W * S / 2 - 40 * S, H * S / 2 + 4 * S, W * S / 2 + 40 * S, H * S / 2 + 10 * S], fill=ACC)
    if sub:
        d.text((W * S / 2, H * S / 2 + 80 * S), sub, font=fs, fill=MUTED, anchor="ms")
    return bg


def label(text, kind):
    # The Before/After pill, fixed to the bottom centre of the screen (drawn after the zoom, at output size),
    # so it never covers the URL in the window's title bar, whatever the zoom.
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = font(22, bold=True)
    tw = d.textlength(text, font=f)
    fill = (64, 64, 70, 235) if kind == "before" else ACC + (255,)
    x0, y0 = (W - tw) / 2 - 20, H - 76
    d.rounded_rectangle([x0, y0, x0 + tw + 40, y0 + 40], 20, fill=fill)
    d.text((W / 2, y0 + 20), text, font=f, fill=(255, 255, 255), anchor="mm")
    return im


def pill(text, icon=None, size=30, fill=None, ink=None, dot=True):
    # A rounded pill with an optional emoji or drawn shape before the text, at output size.
    f = font(size, bold=True)
    tw = round(textlen(text, f))
    ic = sprite(icon, round(size * 1.25)) if icon else None
    if not icon and dot:  # a small dot instead of an icon
        r = round(size * 0.24)
        ic = Image.new("RGBA", (r * 2, r * 2), (0, 0, 0, 0))
        ImageDraw.Draw(ic).ellipse([0, 0, r * 2 - 1, r * 2 - 1], fill=(ACC_LIGHT if fill else (255, 255, 255)) + (255,))
    pad, gap = round(size * 0.8), round(size * 0.4)
    h = round(size * 2.0)
    w = pad * 2 + tw + (ic.width + gap if ic else 0)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], h // 2, fill=fill or ACC + (245,))
    x = pad
    if ic:
        im.alpha_composite(ic, (x, (h - ic.height) // 2))
        x += ic.width + gap
    d.text((x, h / 2), text, font=f, fill=ink or FG, anchor="lm")
    return im


# ---------------------------------------------------------------------------------------------------------
# Stickers: emoji, or flat drawn shapes named ":check", ":cross", ":alert", ":retry", ":ring", ":spark",
# ":rect:N", ":circ:N".

_SPRITES = {}


def shape(name, px):
    # ":check:0.6" (stroke drawn to 60 %), ":cross", ":alert", ":retry", ":ring" / ":ring:g" / ":ring:r",
    # ":spark", ":rect:3" / ":circ:1" (confetti in palette colour 3 / 1). Drawn at 2x, then halved.
    parts = name.strip(":").split(":")
    kind, arg = parts[0], (parts[1] if len(parts) > 1 else "1")
    s = px * 2
    im = Image.new("RGBA", (s + 40, s + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c0, c1 = 20, 20 + s
    if kind in ("check", "cross", "alert", "retry"):
        fill = {"check": GREEN, "cross": RED, "alert": RED, "retry": ACC}[kind]
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse([c0 + 4, c0 + 10, c1 + 4, c1 + 10], fill=(0, 0, 0, 90))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
        d.ellipse([c0, c0, c1, c1], fill=fill + (255,))
        w = max(4, s // 11)
        if kind == "check":
            pts = [(c0 + s * 0.28, c0 + s * 0.53), (c0 + s * 0.44, c0 + s * 0.68), (c0 + s * 0.73, c0 + s * 0.36)]
            p = float(arg)
            l1 = 0.4  # share of the stroke in the short leg
            if p > 0:
                a = pts[0]
                b = pts[1] if p >= l1 else (a[0] + (pts[1][0] - a[0]) * p / l1, a[1] + (pts[1][1] - a[1]) * p / l1)
                d.line([a, b], fill="white", width=w, joint="curve")
                if p > l1:
                    q = (p - l1) / (1 - l1)
                    e = (pts[1][0] + (pts[2][0] - pts[1][0]) * q, pts[1][1] + (pts[2][1] - pts[1][1]) * q)
                    d.line([pts[1], e], fill="white", width=w, joint="curve")
                for pt in (a, b):
                    d.ellipse([pt[0] - w / 2, pt[1] - w / 2, pt[0] + w / 2, pt[1] + w / 2], fill="white")
        elif kind == "cross":
            m = s * 0.32
            d.line([(c0 + m, c0 + m), (c1 - m, c1 - m)], fill="white", width=w)
            d.line([(c0 + m, c1 - m), (c1 - m, c0 + m)], fill="white", width=w)
        elif kind == "alert":
            d.rounded_rectangle([c0 + s * 0.45, c0 + s * 0.22, c0 + s * 0.55, c0 + s * 0.6], w, fill="white")
            d.ellipse([c0 + s * 0.44, c0 + s * 0.68, c0 + s * 0.56, c0 + s * 0.8], fill="white")
        else:  # retry: an open circle arrow
            m = s * 0.26
            d.arc([c0 + m, c0 + m, c1 - m, c1 - m], 40, 320, fill="white", width=w)
            tip = (c1 - m + w * 0.2, c0 + s * 0.5 - s * 0.16)
            d.polygon([(tip[0] - s * 0.12, tip[1]), (tip[0] + s * 0.1, tip[1]), (tip[0] - s * 0.01, tip[1] + s * 0.15)],
                      fill="white")
    elif kind == "ring":
        col = {"g": GREEN, "r": RED}.get(arg, ACC)
        d.ellipse([c0, c0, c1, c1], outline=col + (255,), width=max(3, s // 18))
    elif kind == "spark":  # a four-point star
        cx = cy = 20 + s / 2
        pts = []
        for k in range(8):
            r = s / 2 if k % 2 == 0 else s / 9
            a = math.pi / 4 * k
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        d.polygon(pts, fill=(255, 244, 214, 255))
    elif kind in ("rect", "circ"):
        col = PALETTE[int(arg) % len(PALETTE)] + (255,)
        if kind == "rect":
            d.rounded_rectangle([c0, c0 + s * 0.3, c1, c1 - s * 0.3], s // 8, fill=col)
        else:
            d.ellipse([c0 + s * 0.2, c0 + s * 0.2, c1 - s * 0.2, c1 - s * 0.2], fill=col)
    else:
        raise SystemExit(f"unknown drawn shape '{name}' (use :check, :cross, :alert, :retry, :ring, :spark, "
                         ":rect:N or :circ:N)")
    im = im.crop(im.getbbox() or (0, 0, 1, 1))
    return im.resize((max(1, im.width // 2), max(1, im.height // 2)), Image.LANCZOS)


def sprite(ch, px, scale=1.0, rot=0.0, alpha=1.0):
    # One emoji or drawn shape, scaled, turned (degrees, anticlockwise) and faded.
    key = (ch, px)
    if key not in _SPRITES:
        _SPRITES[key] = shape(ch, px) if ch.startswith(":") else emoji(ch, px)
    im = _SPRITES[key]
    if scale != 1.0:
        im = im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), Image.LANCZOS)
    if rot:
        im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    return with_alpha(im, alpha)


def bounce(t):
    # Falls and bounces twice before it settles (t from 0 to 1).
    t = min(1.0, max(0.0, t))
    for edge, height, start in ((0.55, 0, 0), (0.8, 0.18, 0.55), (0.95, 0.06, 0.8), (1.0, 0.0, 0.95)):
        if t <= edge:
            if start == 0:
                return (t / edge) ** 2
            mid = (t - start) / (edge - start)
            return 1 - height * 4 * mid * (1 - mid)
    return 1.0


def animate(o, length):
    # [(char, x, y, size, scale, rot, alpha), ...] per frame for one sticker overlay. Every motion is a function
    # of time; particles use a seed made from the overlay itself, so every rebuild draws the same confetti.
    rnd = random.Random(zlib.crc32(json.dumps(o, sort_keys=True, ensure_ascii=False).encode()))
    ch, x, y, size = o["emoji"], o.get("x", W / 2), o.get("y", H / 2), o.get("size", 140)
    kind = o.get("anim", "pop")
    to = o.get("to", [x, y])
    d = o.get("dur", 1.2)
    main = o.get("main", size > 1)

    def frames(sec):
        return max(1, min(length, round(sec * FPS)))

    out = []
    if kind == "pop":
        return [[(ch, x, y, size, s, 0, 1)] for s in POP]
    if kind == "stamp":  # drops onto the page from big and see-through, then a small thud
        for k in range(frames(0.6)):
            t = k / FPS
            s = 2.4 - 1.4 * ease_out(t / 0.3) if t < 0.3 else 1.0
            dx = 6 * math.sin(t * 90) * math.exp(-(t - 0.3) * 18) if t >= 0.3 else 0
            out.append([(ch, x + dx, y, size, s, 0, min(1, t / 0.18))])
        return out
    if kind == "shake":  # pops in, then shakes its head
        out = [[(ch, x, y, size, s, 0, 1)] for s in POP]
        for k in range(frames(0.7)):
            t = k / FPS
            out.append([(ch, x + 16 * math.sin(t * 38) * math.exp(-t * 4), y, size, 1, 0, 1)])
        return out
    if kind in ("swing", "wave", "wiggle", "twinkle"):  # keeps moving for the whole scene
        amp, speed, decay = {"swing": (14, 3.2, 0.0), "wave": (24, 9.0, 0.0), "wiggle": (12, 7.0, 0.35),
                             "twinkle": (0, 0, 0)}[kind]
        for k in range(length):
            t = k / FPS
            if kind == "twinkle":
                out.append([(ch, x, y, size, 0.6 + 0.4 * abs(math.sin(t * 3)), t * 40, min(1, t / 0.3))])
                continue
            rot = amp * math.sin(t * speed) * (math.exp(-t * decay) if decay else 1)
            if kind == "wave":  # wave twice, rest, wave again
                rot *= 1 if (t % 2.6) < 1.4 else 0
            out.append([(ch, x, y, size, 1, rot, 1)])
        return out
    if kind == "hammer":  # swings down twice
        for k in range(frames(1.4)):
            t = k / FPS
            phase = (t % 0.7) / 0.7
            rot = 40 * (1 - phase) if phase < 0.6 else -10 * math.sin((phase - 0.6) / 0.4 * math.pi)
            out.append([(ch, x, y, size, 1, rot, min(1, t / 0.2))])
        return out
    if kind == "float":  # rises and fades like meeting reactions, a few copies one after another
        n, gap = o.get("n", 3), 0.28
        jit = [rnd.uniform(-60, 60) for _ in range(n)]
        for k in range(frames(1.8 + gap * n)):
            t, row = k / FPS, []
            for c in range(n):
                u = (t - c * gap) / 1.8
                if 0 <= u <= 1:
                    row.append((ch, x + jit[c] + 24 * math.sin(u * 6), y - 300 * ease_out(u), size,
                                0.7 + 0.3 * min(1, u * 4), 0, 1 - max(0, (u - 0.6) / 0.4)))
            out.append(row)
        out.append([])
        return out
    if kind in ("confetti", "burst"):  # pieces shoot out from (x, y), fall with gravity and fade
        pieces = o.get("pieces", ["🎊", "✨", "🎉", "⭐"] if kind == "confetti" else ["💢", "✨", "⚡"])
        count = o.get("count", 22 if kind == "confetti" else 10)
        ps = []
        for c in range(count):
            if kind == "confetti":
                a = rnd.uniform(math.pi * 0.15, math.pi * 0.85)
                v = rnd.uniform(500, 950)
            else:
                a = 2 * math.pi * c / count + rnd.uniform(-0.2, 0.2)
                v = rnd.uniform(380, 560)
            ps.append((rnd.choice(pieces), a, v, rnd.uniform(-300, 300), rnd.randint(34, 60)))
        g = 1300 if kind == "confetti" else 0
        life = 2.0 if kind == "confetti" else 0.9
        for k in range(frames(life)):
            t, row = k / FPS, []
            if main:
                s = (POP + [1.0] * 99)[k] if kind == "confetti" else (0.3 + 1.5 * ease_out(t / 0.2) if t < 0.2 else
                                                                       1.8 - 0.8 * ease_out((t - 0.2) / 0.3))
                row.append((ch, x, y, size, s, 0, 1))
            for p_ch, a, v, spin, px in ps:
                row.append((p_ch, x + math.cos(a) * v * t, y - math.sin(a) * v * t + 0.5 * g * t * t,
                            px, 1, spin * t, 1 - max(0, (t / life - 0.6) / 0.4)))
            out.append(row)
        out.append([(ch, x, y, size, 1, 0, 1)] if main else [])
        return out
    if kind == "snow":  # pieces fall across the whole screen
        pieces, count = o.get("pieces", ["❄️"]), o.get("count", 24)
        ps = [(rnd.choice(pieces), rnd.uniform(80, W - 80), rnd.uniform(-500, -40), rnd.uniform(260, 460),
               rnd.randint(36, 70), rnd.uniform(0, 6)) for _ in range(count)]
        life = o.get("dur", 3.6)
        for k in range(frames(life)):
            t, row = k / FPS, [(ch, x, y, size, (POP + [1.0] * 9999)[k], 0, 1)]
            for p_ch, px0, py0, v, px, ph in ps:
                row.append((p_ch, px0 + 30 * math.sin(t * 2 + ph), py0 + v * t, px, 1, 20 * math.sin(t * 3 + ph),
                            1 - max(0, (t / life - 0.75) / 0.25)))
            out.append(row)
        out.append([(ch, x, y, size, 1, 0, 1)])
        return out
    if kind in ("sweep", "crawl", "zoom"):  # moves from (x, y) to "to"
        for k in range(frames(d)):
            u = k / max(1, frames(d) - 1)
            m = u if kind == "crawl" else ease_out(u) if kind == "sweep" else u * u
            cx, cy = x + (to[0] - x) * m, y + (to[1] - y) * m
            if kind == "crawl":
                row = [(ch, cx, cy + 4 * math.sin(u * 40), size, 1, 0, 1)]
            elif kind == "sweep":
                row = [(ch, cx, cy, size, 1, 18 * math.sin(u * 14), 1 - max(0, (u - 0.85) / 0.15))]
            else:  # a rocket with two fading copies behind it
                row = [(ch, cx - (to[0] - x) * 0.05 * g, cy - (to[1] - y) * 0.05 * g, size, 1, -20, 0.35 / g)
                       for g in (2, 1.4)] + [(ch, cx, cy, size, 1, -20, 1)]
            out.append(row)
        out.append([] if kind != "crawl" else out[-1])
        return out
    if kind == "drop":  # falls from above and bounces
        for k in range(frames(0.9)):
            u = k / max(1, frames(0.9) - 1)
            out.append([(ch, x, y - 420 * (1 - bounce(u)), size, 1, 0, 1)])
        return out

    # Flat badges that draw themselves, rings that pulse out, confetti made of shapes.
    def badge(name, cx, cy, t, px, stroke=True):
        # Scales in with a small overshoot; the check stroke draws itself after it lands; one ring pulses out.
        s = 0.0 if t < 0 else 1.12 * ease_out(t / 0.22) if t < 0.22 else 1.12 - 0.12 * ease_out((t - 0.22) / 0.15)
        p = min(1.0, max(0.0, (t - 0.12) / 0.3)) if stroke else 1
        row = []
        if 0.05 < t < 0.75:
            u = (t - 0.05) / 0.7
            ring = {"check": "g", "cross": "r", "alert": "r"}.get(name, "a")
            row.append((f":ring:{ring}", cx, cy, px, 1 + 0.9 * ease_out(u), 0, 0.7 * (1 - u)))
        if s > 0:
            row.append((f":{name}:{round(p, 2)}" if name == "check" else f":{name}", cx, cy, px, s, 0, 1))
        return row

    if kind in ("check", "cross", "alert"):
        for k in range(frames(0.9)):
            t = k / FPS
            row = badge(kind, x, y, t, size)
            if kind != "check" and t > 0.35:  # a short "no" shake
                dx = 12 * math.sin((t - 0.35) * 40) * math.exp(-(t - 0.35) * 6)
                row = [(c, cx if c.startswith(":ring") else cx + dx, cy, px, s, r, a) for c, cx, cy, px, s, r, a in row]
            out.append(row)
        return out
    if kind == "checks":  # one check per point, one after another (for example one per table row)
        pts, gap = o["points"], o.get("gap", 0.3)
        for k in range(frames(0.9 + gap * len(pts))):
            t, row = k / FPS, []
            for c, (px_, py_) in enumerate(pts):
                row += badge("check", px_, py_, t - c * gap, size)
            out.append(row)
        return out
    if kind == "pulse":  # rings pulse out of a point, to point at something
        n = o.get("n", 2)
        for k in range(frames(0.5 * n + 0.6)):
            t, row = k / FPS, []
            for c in range(n):
                u = (t - c * 0.5) / 0.8
                if 0 <= u <= 1:
                    row.append((f":ring:{o.get('color', 'a')}", x, y, size, 0.5 + 1.2 * ease_out(u), 0, 0.85 * (1 - u)))
            out.append(row)
        out.append([])
        return out
    if kind == "retry":  # the retry arrow spins once, then turns into a check
        for k in range(frames(1.5)):
            t = k / FPS
            if t < 0.85:
                out.append([(":retry", x, y, size, ease_out(t / 0.2), -360 * ease_out(t / 0.85), 1)])
            else:
                out.append(badge("check", x, y, t - 0.85, size))
        return out
    if kind == "confetti2":  # theme-colour shapes burst up from (x, y), spin and fall
        count = o.get("count", 34)
        ps = [(f":{rnd.choice(['rect', 'rect', 'circ'])}:{rnd.randrange(len(PALETTE))}",
               rnd.uniform(math.pi * 0.12, math.pi * 0.88), rnd.uniform(520, 1000), rnd.uniform(-540, 540),
               rnd.randint(14, 26)) for _ in range(count)]
        life = 2.2
        for k in range(frames(life)):
            t = k / FPS
            out.append([(c, x + math.cos(a) * v * t * (1 - 0.25 * t), y - math.sin(a) * v * t + 650 * t * t,
                         px, 1, spin * t, 1 - max(0, (t / life - 0.65) / 0.35)) for c, a, v, spin, px in ps])
        out.append([])
        return out
    if kind == "sparkle":  # a few soft four-point stars twinkle around (x, y)
        pts = o.get("points") or [(x + rnd.uniform(-220, 220), y + rnd.uniform(-120, 120)) for _ in range(o.get("count", 5))]
        ph = [rnd.uniform(0, 1.2) for _ in pts]
        life = o.get("dur", 2.4)
        for k in range(frames(life)):
            t, row = k / FPS, []
            for (px_, py_), p0 in zip(pts, ph):
                u = (t - p0) / 0.9
                if 0 <= u <= 1:
                    row.append((":spark", px_, py_, size, math.sin(u * math.pi), u * 90, 1))
            out.append(row)
        out.append([])
        return out
    raise SystemExit(f"unknown anim: {kind}")


# ---------------------------------------------------------------------------------------------------------
# Overlays, fixed to the screen (drawn after the zoom), placed at a moment of their scene:
#   {"emoji": "🎉", "anim": "pop", "x": 1500, "y": 300, "size": 150}   a sticker (x, y = its centre)
#   {"chapter": "Step one", "icon": "🏷️"}     a pill at the top left
#   {"strip": "Attempts 3  ·  Broken 0"}       a dark pill at the bottom centre
#   {"tag": "Simulated failure"}               a dark pill at the top right


def overlay_frames(o, i, j, length=None):
    # The overlay's frames (full-screen RGBA PNGs).
    def place(im, cx, cy):
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        layer.alpha_composite(im, (round(cx - im.width / 2), round(cy - im.height / 2)))
        return layer
    if "emoji" in o:
        ims = []
        for row in animate(o, length or FPS * 10):
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            for ch, cx, cy, px, s, rot, a in row:
                if a > 0 and s > 0:
                    im = sprite(ch, px, s, rot, a)
                    blit(layer, im, cx - im.width / 2, cy - im.height / 2)
            ims.append(layer)
    elif "chapter" in o:
        p = pill(o["chapter"], o.get("icon"), 30)
        ims = [place(p, 60 + p.width / 2, 58)]
    elif "strip" in o:
        p = pill(o["strip"], o.get("icon"), 34, fill=DARK + (235,))
        ims = [place(p, W / 2, H - 62)]
    else:
        p = pill(o["tag"], o.get("icon"), 26, fill=DARK + (235,))
        ims = [place(p, W - 60 - p.width / 2, 58)]
    paths = []
    for k, im in enumerate(ims):
        paths.append(os.path.join(WORK, f"o{i}-{j}-{k:03}.png"))
        im.save(paths[-1], compress_level=1)
    return paths


def overlay_at(p, o):
    # Seconds into the scene: "at", "at_line" (a voice line of the scene), or "at_frame" (1-based frame of a clip
    # scene, negative counts from the end) plus "at".
    if "at_frame" in o and p.get("frames"):
        k = o["at_frame"]
        k = k - 1 if k > 0 else len(p["frames"]) + k
        return sum(t for _, t in p["frames"][:max(0, k)]) + o.get("at", 0.0)
    return moment(p["sc"], o, "at") or 0.0


def add_overlays(p, clip):
    sc, i = p["sc"], p["i"]
    inputs, fc, last = ["-i", clip], [], "0:v"
    for j, o in enumerate(sc["overlays"]):
        at = overlay_at(p, o)
        paths = overlay_frames(o, i, j, max(1, p["n"] - round(at * FPS)))
        if len(paths) > 1:
            fade = ""
            inputs += ["-framerate", str(FPS), "-start_number", "0", "-i", os.path.join(WORK, f"o{i}-{j}-%03d.png")]
        else:
            # One image, looped for the scene so it stays on screen and a fade-in has frames to work on.
            fade = "" if "emoji" in o else ",fade=t=in:st=0:d=0.3:alpha=1"
            inputs += ["-framerate", str(FPS), "-loop", "1", "-t", f"{p['n'] / FPS:.2f}", "-i", paths[0]]
        fc.append(f"[{j + 1}:v]format=rgba{fade},setpts=PTS-STARTPTS+{at}/TB[ov{j}]")
        fc.append(f"[{last}][ov{j}]overlay=eof_action=repeat:format=auto[m{j}]")
        last = f"m{j}"
    out = os.path.join(WORK, f"c{i}o.mp4")
    run([*inputs, "-filter_complex", ";".join(fc), "-map", f"[{last}]", "-frames:v", str(p["n"]),
         "-pix_fmt", "yuv420p", "-c:v", "libx264", "-crf", "14", "-preset", "fast", out])
    return out


# ---------------------------------------------------------------------------------------------------------
# Drawn scenes: stats, list, story.


def encode_frames(i, n, pattern):
    clip = os.path.join(WORK, f"c{i}.mp4")
    run(["-framerate", str(FPS), "-i", os.path.join(WORK, pattern), "-frames:v", str(n),
         "-pix_fmt", "yuv420p", "-c:v", "libx264", "-crf", "14", "-preset", "fast", clip])
    return clip


def encode_list(i, n, lst):
    # A concat list of stills with durations; the last one holds until the scene ends.
    clip = os.path.join(WORK, f"c{i}.mp4")
    run(["-f", "concat", "-safe", "0", "-i", lst, "-vf",
         f"fps={FPS},tpad=stop_mode=clone:stop_duration={n / FPS + 1:.2f},format=yuv420p",
         "-frames:v", str(n), "-c:v", "libx264", "-crf", "14", "-preset", "fast", clip])
    return clip


def stats_card(sc, i, n):
    # A title and a row of numbers that count up from zero, then hold.
    items = sc["stats"]
    count = max(1, round(FPS * sc.get("count", 1.4)))
    t0 = max(1, round(FPS * sc.get("count_at", 0.6)))
    fn, fl, ft = font(108, bold=True), font(34), font(54, bold=True)
    head = sprite(sc["icon"], 70) if sc.get("icon") else None
    col = W / len(items)
    lst = os.path.join(WORK, f"c{i}.txt")
    with open(lst, "w") as fh:
        for k in range(t0 + count + 1):
            e = ease_out(min(1.0, max(0.0, (k - t0) / count)))
            im = background(small=True)
            d = ImageDraw.Draw(im)
            if head:
                im.alpha_composite(head, (round(W / 2 - head.width / 2), 170))
            d.text((W / 2, 330), sc.get("title", ""), font=ft, fill=FG, anchor="mm")
            d.rectangle([W / 2 - 40, 372, W / 2 + 40, 378], fill=ACC)
            for c, (val, lab) in enumerate(items):
                num = "".join(ch for ch in val if ch.isdigit())
                shown = val.replace(num, str(round(int(num) * e))) if num and num in val else val
                cx = col * (c + 0.5)
                d.text((cx, 560), shown, font=fn, fill=FG, anchor="mm")
                d.text((cx, 650), lab, font=fl, fill=MUTED, anchor="mm")
            path = os.path.join(WORK, f"c{i}-{k:03}.png")
            im.convert("RGB").save(path)
            if k == 0:
                fh.write(f"file '{path}'\nduration {t0 / FPS:.3f}\n")
            elif k == t0 + count:
                fh.write(f"file '{path}'\nduration 0.500\n")
            elif k > t0:
                fh.write(f"file '{path}'\nduration {1 / FPS:.4f}\n")
        fh.write(f"file '{path}'\n")
    return encode_list(i, n, lst)


def list_times(sc):
    # When each line of a list card appears, in seconds into the scene.
    return [sc.get("list_at", 1.0) + k * sc.get("gap", 1.6) for k in range(len(sc["list"]))]


def list_card(sc, i, n):
    # A title, then lines that appear one at a time, each with its icon.
    fl, ft = font(40), font(54, bold=True)
    head = sprite(sc["icon"], 70) if sc.get("icon") else None
    times = list_times(sc)
    texts = [line[1] if isinstance(line, list) else line for line in sc["list"]]
    x0 = round((W - 90 - max(textlen(t, fl) for t in texts)) / 2)  # centre the block
    lst = os.path.join(WORK, f"c{i}.txt")
    with open(lst, "w") as fh:
        for k in range(len(times) + 1):
            im = background(small=True)
            d = ImageDraw.Draw(im)
            if head:
                im.alpha_composite(head, (round(W / 2 - head.width / 2), 110))
            d.text((W / 2, 260), sc.get("title", ""), font=ft, fill=FG, anchor="mm")
            d.rectangle([W / 2 - 40, 302, W / 2 + 40, 308], fill=ACC)
            for r, line in enumerate(sc["list"][:k]):
                icon, text = line if isinstance(line, list) else (sc.get("bullet"), line)
                y = 410 + r * 110
                if icon:
                    ic = sprite(icon, 44)
                    im.alpha_composite(ic, (x0 + 28 - ic.width // 2, round(y - ic.height / 2)))
                d.text((x0 + 90, y), text, font=fl, fill=FG, anchor="lm")
            path = os.path.join(WORK, f"c{i}-{k:03}.png")
            im.convert("RGB").save(path)
            t = (times[k] - (times[k - 1] if k else 0)) if k < len(times) else 0.5
            fh.write(f"file '{path}'\nduration {t:.3f}\n")
        fh.write(f"file '{path}'\n")
    return encode_list(i, n, lst)


def avatar(d, cx, cy, k, stress, blink, shirt, hair, skin):
    # A flat drawn person from the chest up, face centred on (cx, cy), scale k. stress 0..1 turns the smile
    # into a frown and adds a sweat drop.
    d.rounded_rectangle([cx - 95 * k, cy + 70 * k, cx + 95 * k, cy + 230 * k], 60 * k, fill=shirt)
    d.ellipse([cx - 70 * k, cy - 80 * k, cx + 70 * k, cy + 80 * k], fill=skin)
    d.chord([cx - 74 * k, cy - 92 * k, cx + 74 * k, cy + 40 * k], 180, 360, fill=hair)
    ey = cy + 5 * k
    for ex in (cx - 26 * k, cx + 26 * k):
        if blink:
            d.line([ex - 9 * k, ey, ex + 9 * k, ey], fill=(40, 40, 40), width=max(2, round(4 * k)))
        else:
            d.ellipse([ex - 8 * k, ey - 9 * k, ex + 8 * k, ey + 9 * k], fill=(40, 40, 40))
    bend = 18 * k * (1 - 2 * min(1.0, stress))  # mouth: a curve that bends from smile (+) to frown (-)
    pts = [(cx - 26 * k + 52 * k * u, cy + 42 * k + bend * math.sin(math.pi * u)) for u in [j / 12 for j in range(13)]]
    d.line(pts, fill=(120, 50, 50), width=max(2, round(5 * k)), joint="curve")
    if stress > 0.55:  # a sweat drop
        sx, sy = cx + 66 * k, cy - 30 * k
        d.polygon([(sx, sy - 22 * k), (sx - 11 * k, sy), (sx + 11 * k, sy)], fill=(125, 200, 255))
        d.ellipse([sx - 11 * k, sy - 11 * k, sx + 11 * k, sy + 11 * k], fill=(125, 200, 255))


def bubble(text, dark=False, tail="left", size=34):
    # A rounded speech bubble with its tail at the bottom left or right. Returns (image, anchor = body centre).
    f = font(size, bold=True)
    sc = size / 34
    w, h = round(textlen(text, f) + 56 * sc), round(76 * sc)
    im = Image.new("RGBA", (w, h + round(26 * sc)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    fill = DARK + (235,) if dark else (255, 255, 255, 245)
    d.rounded_rectangle([0, 0, w - 1, h - 1], round(30 * sc), fill=fill)
    if tail != "none":
        tx = 40 * sc if tail == "left" else w - 40 * sc
        d.polygon([(tx - 14 * sc, h - 2), (tx + 14 * sc, h - 2), (tx + (-18 if tail == "left" else 18) * sc, h + 22 * sc)],
                  fill=fill)
    d.text((w / 2, h / 2), text, font=f, fill=FG if dark else T["ink"], anchor="mm")
    return im, (w / 2, h / 2)


def card_img(w, h, radius=28, fill=None):
    # A light card with a soft shadow. Returns (image, anchor = card centre); the card starts at (40, 40).
    im = Image.new("RGBA", (w + 80, h + 100), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([40, 52, w + 40, h + 52], radius, fill=(0, 0, 0, 110))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(18)))
    ImageDraw.Draw(im).rounded_rectangle([40, 40, w + 39, h + 39], radius, fill=(fill or T["card"]) + (255,))
    return im, (40 + w / 2, 40 + h / 2)


# Story elements. Each renderer returns (RGBA image, anchor): the anchor is the point of the image that sits on
# the element's (x, y). story_card animates entry, exit, movement and shake around that.

def el_avatar(sc, el, t, t0):
    k = el.get("scale", 1.0)
    stress = el.get("stress", 0.0)
    f0 = moment(sc, el, "frown_at")
    if f0 is not None:
        stress = max(stress, min(1.0, max(0.0, (t - f0) / max(0.1, el.get("frown_for", 3.0)))))
    phase = (zlib.crc32(json.dumps(el, sort_keys=True).encode()) % 100) / 37  # people don't blink together
    blink = el.get("blink", True) and ((t + phase) % 2.9) < 0.12
    aw, ah = round(200 * k) + 20, round(325 * k) + 20
    tag = pill(el["name"], None, 24, fill=DARK + (235,)) if el.get("name") else None
    cw = max(aw, tag.width if tag else 0)
    ch = ah + (tag.height + round(12 * k) if tag else 0)
    im = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    cx, cy = cw / 2, 92 * k + 10
    avatar(ImageDraw.Draw(im), cx, cy, k, stress, blink, color(el.get("shirt"), ACC),
           color(el.get("hair"), T["hair"]), color(el.get("skin"), T["skin"]))
    if tag:
        im.alpha_composite(tag, (round(cw / 2 - tag.width / 2), ah + round(12 * k) - 10))
    return im, (cx, cy)


def el_text(sc, el, t, t0):
    size = el.get("size", 40)
    f = font(size, el.get("bold", False))
    lines = el["text"].split("\n")
    lh = round(size * 1.3)
    w = round(max(textlen(s, f) for s in lines)) + 8
    im = Image.new("RGBA", (w, lh * len(lines)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x, anchor = {"left": (0, "lm"), "center": (w / 2, "mm"), "right": (w, "rm")}[el.get("align", "center")]
    for r, s in enumerate(lines):
        d.text((x, lh * r + lh / 2), s, font=f, fill=color(el.get("color"), FG), anchor=anchor)
    return im, (x, im.height / 2)


def el_title(sc, el, t, t0):
    # A big line (and an optional smaller one) over a full-screen dim.
    im = Image.new("RGBA", (W, H), (0, 0, 0, round(el.get("dim", 170))))
    d = ImageDraw.Draw(im)
    x, y = el.get("x", W / 2), el.get("y", H / 2)
    size = el.get("size", 72)
    d.text((x, y), el["text"], font=font(size, True), fill=color(el.get("color"), FG), anchor="mm")
    if el.get("sub"):
        d.text((x, y + size * 1.25), el["sub"], font=font(el.get("sub_size", 40)), fill=ACC_LIGHT, anchor="mm")
    return im, (x, y)


def el_dim(sc, el, t, t0):
    return Image.new("RGBA", (W, H), (0, 0, 0, round(el.get("alpha", 160)))), (el.get("x", W / 2), el.get("y", H / 2))


def el_card(sc, el, t, t0):
    # A light card: a title, a subtitle, rows that appear one at a time, and a note at the bottom.
    rows = el.get("rows", [])
    w = round(el.get("w", 760))
    head = (96 if el.get("title") else 0) + (44 if el.get("subtitle") else 0)
    h = 40 + head + len(rows) * 90 + (70 if el.get("note") else 0) + 10
    im, anchor = card_img(w, h)
    d = ImageDraw.Draw(im)
    ox = oy = 40
    ink, grey = T["ink"], T["card_muted"]
    x = ox + 40
    if el.get("icon"):
        ic = sprite(el["icon"], 48)
        im.alpha_composite(ic, (x, oy + 66 - ic.height // 2))
        x += ic.width + 16
    if el.get("title"):
        d.text((x, oy + 66), el["title"], font=font(44, True), fill=ink, anchor="lm")
    if el.get("subtitle"):
        d.text((ox + 40, oy + (110 if el.get("title") else 66)), el["subtitle"], font=font(28), fill=grey, anchor="lm")
    gap = el.get("row_gap", 0.35)
    for r, row in enumerate(rows):
        u = ease_out((t - t0 - el.get("fade", 0.35) - r * gap) / 0.4) if gap > 0 else 1.0
        if u <= 0:
            continue
        y = oy + 40 + head + 45 + r * 90 + round((1 - u) * 30)
        layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        if isinstance(row, list):
            ld.text((ox + 40, y), row[0], font=font(28), fill=grey, anchor="lm")
            vx = ox + round(w * 0.4)
            ld.rounded_rectangle([vx, y - 26, ox + w - 40, y + 26], 12, fill=(234, 232, 228))
            ld.text((vx + 22, y), row[1], font=font(28), fill=ink, anchor="lm")
        else:
            ld.text((ox + 40, y), row, font=font(30), fill=ink, anchor="lm")
        im.alpha_composite(with_alpha(layer, u))
    n0 = moment(sc, el, "note_at")
    if el.get("note") and t >= (n0 if n0 is not None else t0):
        d.text((ox + 40, oy + h - 45), el["note"], font=font(28, True), fill=color(el.get("note_color"), RED), anchor="lm")
    return im, anchor


def el_chip(sc, el, t, t0):
    size, style = el.get("size", 30), el.get("style", "accent")
    if style == "accent":
        im = pill(el["text"], el.get("icon"), size, dot=False)
    elif style == "dark":
        im = pill(el["text"], el.get("icon"), size, fill=DARK + (235,), dot=False)
    else:  # dashed: a dark chip with a dashed outline, for something that has nowhere to live yet
        f = font(size, True)
        h = round(size * 2.1)
        w = round(textlen(el["text"], f)) + 2 * size
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, w - 1, h - 1], h // 2, fill=DARK + (230,))
        for x in range(h // 4, w - h // 4, 18):
            d.line([(x, 1), (x + 9, 1)], fill=ACC_LIGHT, width=3)
            d.line([(x, h - 2), (x + 9, h - 2)], fill=ACC_LIGHT, width=3)
        d.text((w / 2, h / 2), el["text"], font=f, fill=FG, anchor="mm")
    return im, (im.width / 2, im.height / 2)


def el_stamp(sc, el, t, t0):
    size = el.get("size", 56)
    col = color(el.get("color"), RED)
    f = font(size, True)
    w, h = round(textlen(el["text"], f) + size * 1.4), round(size * 2.6)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([6, 6, w - 6, h - 6], 18, outline=col + (255,), width=max(4, size // 7))
    d.text((w / 2, h / 2), el["text"], font=f, fill=col + (255,), anchor="mm")
    return im, (w / 2, h / 2)


def el_sticker(sc, el, t, t0):
    im = sprite(el["emoji"], round(el.get("size", 120)))
    return im, (im.width / 2, im.height / 2)


def el_bubble(sc, el, t, t0):
    return bubble(el["text"], el.get("dark", False), el.get("tail", "left"), el.get("size", 34))


RENDER = {"avatar": el_avatar, "text": el_text, "title": el_title, "dim": el_dim, "card": el_card,
          "chip": el_chip, "stamp": el_stamp, "sticker": el_sticker, "bubble": el_bubble}
STATIC = {"text", "title", "dim", "chip", "stamp", "sticker", "bubble"}  # drawn once, then reused
DEFAULT_ENTER = {"stamp": "stamp", "sticker": "pop"}
DEFAULT_ROT = {"stamp": -8}


def draw_element(im, sc, el, j, t, t0, t1, cache):
    # Draws one story element at scene time t: entry ("enter"), exit after "until", movement, shake, bob.
    fade = el.get("fade", 0.35)
    if t < t0 or (t1 is not None and t >= t1 + fade):
        return
    enter = el.get("enter", DEFAULT_ENTER.get(el["type"], "fade"))
    u = (t - t0) / max(0.01, fade)
    a, s, dx, dy = 1.0, 1.0, 0.0, 0.0
    if enter == "fade":
        a = min(1.0, u)
    elif enter == "slide":
        a = min(1.0, u * 2)
        fx, fy = el.get("from", [0, 40])
        m = 1 - ease_out(u)
        dx, dy = fx * m, fy * m
    elif enter == "pop":
        v = (t - t0) / 0.35
        s = 1.12 * ease_out(v / 0.6) if v < 0.6 else 1.12 - 0.12 * ease_out((v - 0.6) / 0.4)
    elif enter == "stamp":
        v = (t - t0) / 0.25
        s, a = 1.6 - 0.6 * ease_out(v), min(1.0, v * 2)
    if t1 is not None and t > t1:
        a *= 1 - min(1.0, (t - t1) / max(0.01, fade))
    if a <= 0 or s <= 0.01:
        return
    x, y = el.get("x", W / 2), el.get("y", H / 2)
    m0 = moment(sc, el, "move_at")
    if m0 is not None and "move_to" in el:
        m = ease_out((t - m0) / max(0.01, el.get("move_for", 0.6)))
        x, y = x + (el["move_to"][0] - x) * m, y + (el["move_to"][1] - y) * m
        s *= 1 + (el.get("scale_to", 1.0) - 1) * m
    s0 = moment(sc, el, "shake_at")
    if s0 is not None and t > s0:
        dx += 12 * math.sin((t - s0) * 40) * math.exp(-(t - s0) * 5)
    if el.get("bob"):
        dy += el["bob"] * math.sin(t * 3 + j)
    if el["type"] in STATIC:
        if j not in cache:
            cache[j] = RENDER[el["type"]](sc, el, t, t0)
        img, (ax, ay) = cache[j]
    else:
        img, (ax, ay) = RENDER[el["type"]](sc, el, t, t0)
    full = img.size == (W, H)  # full-screen layers (title, dim) are not scaled or turned
    if not full and abs(s - 1) > 0.005:
        img = img.resize((max(1, round(img.width * s)), max(1, round(img.height * s))), Image.LANCZOS)
        ax, ay = ax * s, ay * s
    rot = el.get("rot", DEFAULT_ROT.get(el["type"], 0))
    if rot and not full:
        cw, ch = img.size
        img = img.rotate(rot, resample=Image.BICUBIC, expand=True)
        ax, ay = ax + (img.width - cw) / 2, ay + (img.height - ch) / 2
    blit(im, with_alpha(img, a), x - ax + dx, y - ay + dy)


def story_card(p):
    # A drawn scene: each element appears at its moment and leaves at "until"; later elements draw on top.
    # With "freeze_at" the picture stops there and dims; elements that start after the freeze play over the dim.
    sc, i, n = p["sc"], p["i"], p["n"]
    els = sc["story"]
    times = []
    for el in els:
        t0 = moment(sc, el, "at")
        times.append((t0 if t0 is not None else 0.0, moment(sc, el, "until")))
    freeze = moment(sc, sc, "freeze_at")
    cache = {}
    for k in range(n):
        t = k / FPS
        im = background(small=True)
        tt = t if freeze is None else min(t, freeze)
        for j, (el, (t0, t1)) in enumerate(zip(els, times)):
            if freeze is None or t0 < freeze:
                draw_element(im, sc, el, j, tt, t0, t1, cache)
        if freeze is not None and t >= freeze:
            dim = sc.get("freeze_dim", 120) * min(1.0, (t - freeze) / 0.15)
            im.alpha_composite(Image.new("RGBA", im.size, (0, 0, 0, round(dim))))
            for j, (el, (t0, t1)) in enumerate(zip(els, times)):
                if t0 >= freeze:
                    draw_element(im, sc, el, j, t, t0, t1, cache)
        im.convert("RGB").save(os.path.join(WORK, f"c{i}-{k:04}.png"), compress_level=1)
    return encode_frames(i, n, f"c{i}-%04d.png")


def view(z, px, py):
    vw, vh = W * S / z, H * S / z
    x = max(0, min(W * S - vw, px - vw / 2))
    y = max(0, min(H * S - vh, py - vh / 2))
    return x, y, x + vw, y + vh


# A clip scene plays recorded frames (a folder of f01.png, f02.png …) inside the same window. Frames where only
# the cursor moved get GLIDE seconds, frames where the screen changed get STEP, the last frame gets LAST; a frame
# counts as changed when its mean grey-level change to the next is at least CHANGED. "drop" removes frames by
# number (a reload spinner), "end" appends a still.
GLIDE, STEP, LAST, CHANGED = CFG.get("clip_timing", [0.12, 0.5, 0.9, 1.5])


def clip_frames(sc, where):
    folder = rel(sc["clip"])
    names = sorted(f for f in os.listdir(folder) if f.lower().endswith((".png", ".jpg", ".jpeg")))
    drop = set(sc.get("drop", []))
    paths = [os.path.join(folder, f) for k, f in enumerate(names, 1) if k not in drop]
    if sc.get("end"):
        paths.append(rel(sc["end"]))
    if not paths:
        fail(where, f"clip {folder} has no frames (.png or .jpg)")
    thumbs = [Image.open(p).convert("L").resize((160, 85)) for p in paths]
    out = []
    for k, p in enumerate(paths):
        if k == len(paths) - 1:
            out.append((p, LAST))
            continue
        diff = ImageStat.Stat(ImageChops.difference(thumbs[k], thumbs[k + 1])).mean[0]
        out.append((p, GLIDE if diff < CHANGED else STEP))
    return out


# ---------------------------------------------------------------------------------------------------------
# Plan the timeline first so the music can be composed while the clips render.

VOICE = rel(CFG.get("voice", "voice"))
LINES_PATH = rel(CFG.get("lines", "script/lines.json"))
try:
    LINES = json.load(open(LINES_PATH))
except (OSError, ValueError) as e:
    raise SystemExit(f"cannot read the lines file {LINES_PATH}: {e}")
plan, end = [], 0.0
for i, sc in enumerate(SCENES):
    where = f"scenes[{i}]"
    # A scene speaks one line ("key") or several in turn ("voices": keys, or {"key", "gap"} with the pause after
    # that line), for example a narrator and a second voice. sc["_at"] maps each key to its start in the scene.
    keys = sc.get("voices") or ([sc["key"]] if sc.get("key") else [])
    keys = [k if isinstance(k, dict) else {"key": k} for k in keys]
    xf = sc.get("xf", XF) if i else 0.0
    # A longer transition starts the line later by the difference, so the gap between lines stays the same.
    lead = LEAD + max(0.0, xf - XF)
    said, at = [], lead
    for k in keys:
        path = os.path.join(VOICE, f"{k['key']}.mp3")
        if not os.path.isfile(path):
            fail(where, f"missing narration for key '{k['key']}': {path}")
        if k["key"] not in LINES:
            fail(where, f"key '{k['key']}' is not in {LINES_PATH} (the captions need its text)")
        said.append((k["key"], path, at, dur(path)))
        at += said[-1][3] + k.get("gap", 0.45)
    sc["_at"] = {k: a for k, _, a, _ in said}
    sc["_dur"] = {k: d for k, _, _, d in said}
    d = sc["dur"] if "dur" in sc else (at - (keys[-1].get("gap", 0.45) if keys else 0)) + sc.get("hold", 0) + TAIL
    frames = clip_frames(sc, where) if "clip" in sc else None
    if frames:
        # The scene lasts the longer of its line and its recording; the last frame holds for the rest.
        d = max(d, xf + sum(t for _, t in frames) + TAIL)
    n = max(1, round(d * FPS))
    if i and n / FPS <= xf + 0.05:
        fail(where, f"the scene lasts {n / FPS:.2f} s, not longer than its transition ({xf} s): raise 'dur'")
    start = end - xf
    plan.append(dict(i=i, sc=sc, n=n, start=start, xf=xf, lead=lead, said=said, frames=frames))
    end = start + n / FPS
total = end
music_raw = os.path.join(WORK, "music-raw.wav")
music = None
if CFG.get("music"):
    music_src = rel(CFG["music"])
    if not os.path.isfile(music_src):
        fail("top level", f"'music' file not found: {music_src}")
else:
    music_src = music_raw
    music = subprocess.Popen([sys.executable, os.path.join(HERE, "music.py"), f"{total:.2f}", music_raw],
                             stdout=subprocess.DEVNULL)

warnings = []


def build_clip(p):
    i, sc, n = p["i"], p["sc"], p["n"]
    lst = os.path.join(WORK, f"c{i}.txt")
    with open(lst, "w") as fh:
        for k, (src, t) in enumerate(p["frames"]):
            out = os.path.join(WORK, f"c{i}-{k:03}.png")
            frame(src, sc.get("paint"), title_for(sc)).resize((W, H), Image.LANCZOS).save(out)
            fh.write(f"file '{out}'\nduration {t}\n")
        fh.write(f"file '{out}'\n")
    # Hold the last frame until the scene ends (the narration can outlast the recording).
    return encode_list(i, n, lst)


def build(p):
    clip = build_base(p)
    return add_overlays(p, clip) if p["sc"].get("overlays") else clip


def build_base(p):
    i, sc, n = p["i"], p["sc"], p["n"]
    if p.get("frames"):
        return build_clip(p)
    if "stats" in sc:
        return stats_card(sc, i, n)
    if "list" in sc:
        return list_card(sc, i, n)
    if "story" in sc:
        return story_card(p)
    base = os.path.join(WORK, f"f{i}.png")
    clip = os.path.join(WORK, f"c{i}.mp4")
    if "card" in sc:
        c = sc["card"]
        card(c[0], c[1] if len(c) > 1 else "", icon=sc.get("icon")).save(base)
        z0, z1, px, py, ring = 1.0, 1.03, W * S / 2, H * S / 2, None
    else:
        frame(find_still(sc.get("dir", CFG.get("stills", "stills")), sc["still"]), sc.get("paint"), title_for(sc)).save(base)
        z0, z1 = sc.get("z", [1.0, 1.15])
        ring = sc.get("ring")
        focus = sc.get("focus") or ([(ring[0] + ring[2]) / 2, (ring[1] + ring[3]) / 2] if ring else [SW / 2, SH / 2])
        px, py = canvas(*focus)
    # A wiped-in scene holds still until the wipe lands; a scene wiped out of holds still through it.
    wiped_in = sc.get("trans", "fade") != "fade"
    a = round(p["xf"] * FPS) if wiped_in else 0
    b = n - round(sc.get("hold", 0) * FPS)
    ring_at = RING_AT + (p["xf"] if wiped_in else 0)
    inputs = ["-framerate", str(FPS), "-loop", "1", "-i", base]
    pre = "[0:v]"
    if ring:
        ov, rect = ring_overlay(ring)
        ov.save(os.path.join(WORK, f"r{i}.png"))
        inputs += ["-framerate", str(FPS), "-loop", "1", "-i", os.path.join(WORK, f"r{i}.png")]
        pre = f"[1:v]format=rgba,fade=t=in:st={ring_at}:d={RING_FADE}:alpha=1[o];[0:v][o]overlay=format=rgb,"
        for z in (z0, z1):
            vx0, vy0, vx1, vy1 = view(z, px, py)
            if rect[0] < vx0 or rect[1] < vy0 or rect[2] > vx1 or rect[3] > vy1:
                warnings.append(f"scene {i} {sc['still']}: ring outside the view at zoom {z}")
    if sc.get("hide_below"):
        limit = canvas(0, sc["hide_below"])[1]
        for z in (z0, z1):
            if view(z, px, py)[3] > limit:
                warnings.append(f"scene {i} {sc['still']}: rows below {sc['hide_below']} visible at zoom {z}")
    z = f"{z0}+({z1}-{z0})*(0.5-0.5*cos(PI*min(1,max(0,(on-{a})/{max(1, b - a)}))))"
    vf = (f"{pre}zoompan=z='{z}':x='max(0,min(iw-iw/zoom,{px:.1f}-iw/zoom/2))':"
          f"y='max(0,min(ih-ih/zoom,{py:.1f}-ih/zoom/2))':d=1:s={W}x{H}:fps={FPS}")
    if sc.get("label"):
        li = inputs.count("-i")
        label(sc["label"], sc["label_kind"]).save(os.path.join(WORK, f"l{i}.png"))
        inputs += ["-framerate", str(FPS), "-loop", "1", "-i", os.path.join(WORK, f"l{i}.png")]
        fade = "fade=t=in:st=0.15:d=0.35:alpha=1" if sc["label_kind"] == "before" else "fade=t=out:st=3.2:d=0.5:alpha=1"
        vf += f"[zp];[{li}:v]format=rgba,{fade}[lb];[zp][lb]overlay=format=auto"
    vf += ",format=yuv420p"
    run([*inputs, "-filter_complex", vf, "-frames:v", str(n), "-c:v", "libx264", "-crf", "14", "-preset", "fast", clip])
    return clip


with ThreadPoolExecutor(4) as ex:
    clips = list(ex.map(build, plan))
for w in warnings:
    print("WARN", w)

# Video: chain the clips with crossfades (or wipes).
args, fc, last = [], [], "0:v"
for c in clips:
    args += ["-i", c]
for p in plan[1:]:
    trans = p["sc"].get("trans", "fade")
    fc.append(f"[{last}][{p['i']}:v]xfade=transition={trans}:duration={p['xf']}:offset={p['start']:.3f}[v{p['i']}]")
    last = f"v{p['i']}"
video = os.path.join(WORK, "video.mp4")
if fc:
    run([*args, "-filter_complex", ";".join(fc), "-map", f"[{last}]", "-c:v", "libx264", "-crf", "16",
         "-preset", "medium", "-pix_fmt", "yuv420p", video])
else:
    shutil.copy(clips[0], video)

# Narration track, then the sound effects, all placed on the same timeline.
voices = [(path, p["start"] + at) for p in plan for _, path, at, _ in p["said"]]
if not voices:
    raise SystemExit("no narrated scenes: give at least one scene a 'key' (voice/<key>.mp3)")
args, fc = [], []
for j, (v, at) in enumerate(voices):
    args += ["-i", v]
    fc.append(f"[{j}:a]aresample=48000,adelay={int(at * 1000)}:all=1[a{j}]")


def add_effect(wav, times, gain_db):
    for at in times:
        j = len(voices)
        args.extend(["-i", wav])
        fc.append(f"[{j}:a]aresample=48000,volume={gain_db}dB,adelay={int(at * 1000)}:all=1[a{j}]")
        voices.append((wav, at))


# A soft pop under each sticker and each list line: a short falling sine with a fast decay, well under the voice.
pops = [p["start"] + overlay_at(p, o) for p in plan for o in p["sc"].get("overlays", [])
        if ("emoji" in o and o.get("sound", True)) or o.get("sound")]
pops += [p["start"] + t for p in plan if "list" in p["sc"] for t in list_times(p["sc"])]
if pops:
    pop = os.path.join(WORK, "pop.wav")
    run(["-f", "lavfi", "-i", "aevalsrc='0.5*sin(2*PI*(900-500*t/0.09)*t)*exp(-38*t)':s=48000:d=0.12", pop])
    add_effect(pop, pops, CFG.get("pop_db", -9))
# A soft two-note chime where a scene asks for one ("chime": seconds into the scene), e.g. on a title card.
chimes = [p["start"] + p["sc"]["chime"] for p in plan if "chime" in p["sc"]]
if chimes:
    chime = os.path.join(WORK, "chime.wav")
    run(["-f", "lavfi", "-i", "aevalsrc='0.32*sin(2*PI*659*t)*exp(-3.2*t)+0.26*sin(2*PI*988*max(0,t-0.16))*"
         "exp(-2.6*max(0,t-0.16))*gte(t,0.16)':s=48000:d=1.6", chime])
    add_effect(chime, chimes, CFG.get("chime_db", -6))


def scratch_at(p):
    # A record scratch: seconds into the scene, "end" (0.25 s after the scene's last line), or a line's key
    # (0.25 s after that line).
    v = p["sc"]["scratch"]
    if v == "end":
        _, _, at, d = p["said"][-1]
        return p["start"] + at + d + 0.25
    if isinstance(v, str):
        return p["start"] + p["sc"]["_at"][v] + p["sc"]["_dur"][v] + 0.25
    return p["start"] + v


scratches = [scratch_at(p) for p in plan if "scratch" in p["sc"]]
if scratches:
    scratch = os.path.join(WORK, "scratch.wav")
    run(["-f", "lavfi", "-i", "aevalsrc='(0.35*sin(2*PI*(520-900*t+1600*t*t)*t)+0.18*(random(0)*2-1))*exp(-7*t)'"
         ":s=48000:d=0.45", scratch])
    add_effect(scratch, scratches, CFG.get("scratch_db", -4))
fc.append("".join(f"[a{j}]" for j in range(len(voices))) +
          f"amix=inputs={len(voices)}:normalize=0,apad=whole_dur={total:.3f},atrim=0:{total:.3f}")
vox = os.path.join(WORK, "voice.wav")
run([*args, "-filter_complex", ";".join(fc), "-ar", "48000", "-ac", "1", "-c:a", "pcm_f32le", vox])


def loudness(p):
    meter = subprocess.run([FF, "-hide_banner", "-nostats", "-i", p, "-af", "ebur128", "-f", "null", "-"],
                           capture_output=True, text=True).stderr
    return float(meter.rsplit("I:", 1)[1].split("LUFS")[0])


# Music: set relative to the narration, with a little room and width, ducked under each line.
if music and music.wait() != 0:
    raise SystemExit("music.py failed")
gain_db = loudness(vox) + MUSIC_REL - loudness(music_src)
# Music can start at a scene ("music_start": true), so the part before it plays with voices only.
music_at = next((p["start"] for p in plan if p["sc"].get("music_start")), 0.0)
pre = os.path.join(WORK, "audio-pre.wav")
run(["-i", vox, "-stream_loop", "-1", "-i", music_src, "-filter_complex", ";".join([
    "[0:a]asplit=2[v][sc]",
    f"[1:a]atrim=0:{total:.3f},aresample=48000,aformat=channel_layouts=mono,lowpass=f=10000,"
    f"aecho=0.8:0.6:60|110:0.18|0.12,pan=stereo|c0=c0|c1=c0,"
    f"aecho=1:1:12:0.5,volume={gain_db:.2f}dB,apad=whole_dur={total:.3f},atrim=0:{total:.3f},"
    f"afade=t=in:st={music_at:.3f}:d=0.25,afade=t=out:st={max(0.0, total - 2.5):.3f}:d=2.5[m]",
    "[sc]pan=stereo|c0=c0|c1=c0[scs]",
    "[m][scs]sidechaincompress=threshold=0.03:ratio=3:attack=80:release=500:makeup=1[md]",
    "[v]pan=stereo|c0=c0|c1=c0[vs]",
    "[vs][md]amix=inputs=2:normalize=0:duration=first[a]"]),
    "-map", "[a]", "-ar", "48000", "-ac", "2", "-c:a", "pcm_f32le", pre])
# One fixed gain to the target loudness, then a limiter for the peaks. A dynamic loudnorm would lift the quiet
# gaps and push the music up between lines.
audio = os.path.join(WORK, "audio.wav")
run(["-i", pre, "-af", f"volume={TARGET_LUFS - loudness(pre):.2f}dB,alimiter=limit=0.80:level=false",
     "-ar", "48000", "-ac", "2", "-c:a", "pcm_f32le", audio])

master = os.path.join(OUT, f"{NAME}.mp4")
run(["-i", video, "-i", audio, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
     "-shortest", "-movflags", "+faststart", master])
share = os.path.join(OUT, f"{NAME}-share.mp4")
run(["-i", master, "-c:v", "libx264", "-crf", "24", "-preset", "slow", "-c:a", "aac", "-b:a", "128k",
     "-movflags", "+faststart", share])
share_mb = os.path.getsize(share) / 1e6
if share_mb > SHARE_MB:
    print(f"WARN share copy is {share_mb:.1f} MB, over {SHARE_MB} MB: raise the CRF or scale to 720p")


# Captions from the same timeline, for a room watching with the sound low.
def ts(x):
    h, r = divmod(x, 3600)
    m, s = divmod(r, 60)
    ms = min(999, int(round((s % 1) * 1000)))
    return f"{int(h):02}:{int(m):02}:{int(s):02},{ms:03}"


srt = os.path.join(OUT, f"{NAME}.srt")
with open(srt, "w") as fh:
    said = [(key, p["start"] + at, d) for p in plan for key, _, at, d in p["said"]]
    for j, (key, a, d) in enumerate(said, 1):
        fh.write(f"{j}\n{ts(a)} --> {ts(a + d)}\n{LINES[key]}\n\n")


def scene_name(sc):
    return sc.get("still") or sc.get("clip") or next(k for k in KINDS if k in sc)


print(json.dumps({"duration": round(total, 2), "music_gain_db": round(gain_db, 2),
                  "scenes": [(scene_name(p["sc"]), round(p["start"], 2), round(p["n"] / FPS, 2)) for p in plan],
                  "master": master, "master_mb": round(os.path.getsize(master) / 1e6, 1),
                  "share": share, "share_mb": round(share_mb, 1), "captions": srt}, ensure_ascii=False))
