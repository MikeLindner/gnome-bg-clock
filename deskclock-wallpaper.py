#!/usr/bin/env python3
"""BGInfo-style desk clock: bake time/date/Zulu + CPU/RAM/temp into the wallpaper.

Runs every minute via deskclock-wallpaper.timer. Reads the current
picture-uri; if it points at a previously generated file, the stored
original is used as the base instead (so text never accumulates).
Alternates wp-a.png/wp-b.png so the URI change forces a GNOME reload.
"""
import json
import re
import subprocess  # nosec B404 -- fixed-argv calls to /usr/bin/gsettings only
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ---- tweakables ----------------------------------------------------------
MARGIN_PCT = 0.045      # gap from screen edge, fraction of image height
TIME_PCT = 0.085        # clock digits, fraction of image height
ZULU_PCT = 0.022
DATE_PCT = 0.028
STAT_PCT = 0.020
GAP_PCT = 0.012         # vertical gap between lines
SHOW_DATE = True
SHOW_ZULU = True
SHOW_STATS = True       # CPU% · RAM · Tctl, one LED colour each
TIME_24H = False        # False -> 12h with small AM/PM suffix
TIME_FILL = (255, 255, 255, 235)
TIME_DIM = (255, 255, 255, 150)
FILL_DIM = (255, 255, 255, 170)
SHADOW = (0, 0, 0, 110)
CPU_COL = (80, 255, 140, 235)    # LED green
RAM_COL = (255, 175, 50, 235)    # LED amber
TEMP_COL = (90, 220, 255, 235)   # LED cyan
STOPS_DOWN = 2                  # photographic stops; 2 = 1/4 opacity
# ---------------------------------------------------------------------------

def paste_run(img, x, baseline, text, font, fill):
    """Draw a text run onto a transparent tile, scale its alpha by
    (fill alpha * 2^-STOPS_DOWN), and composite onto img. ImageDraw.text
    ignores fill alpha, so translucency has to go through a layer."""
    scale = (fill[3] / 255) / (2 ** STOPS_DOWN)
    tile = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(tile).text((x, baseline), text, font=font,
                              fill=fill[:3] + (255,), anchor="ls")
    a = tile.getchannel("A").point(lambda v, s=scale: int(v * s))
    tile.putalpha(a)
    img.alpha_composite(tile)

CACHE = Path.home() / ".cache/deskclock"
ORIG_FILE = CACHE / "orig_uri"
OUTS = [CACHE / "wp-a.png", CACHE / "wp-b.png"]
CPU_PREV = CACHE / "cpu_prev.json"

SCHEMA = "org.gnome.desktop.background"
GSETTINGS = "/usr/bin/gsettings"
FONT_DIR = Path.home() / ".local/share/fonts/dseg"
FONT_SANS = "/usr/share/fonts/Adwaita/AdwaitaSans-Regular.ttf"
FONT_SEG7 = FONT_DIR / "DSEG7Classic-Bold.ttf"
FONT_SEG14 = FONT_DIR / "DSEG14Classic-Regular.ttf"


def gsettings(*args):
    out = subprocess.run(  # nosec B603 -- argv list, no shell, fixed binary
        [GSETTINGS, *args], capture_output=True, text=True
    ).stdout.strip()
    return out.strip("'")


def uri_to_path(uri):
    if not uri or uri == "none":
        return None
    if uri.startswith("file://"):
        return Path(urllib.parse.unquote(uri[7:]))
    return Path(uri)


def read(path):
    try:
        return Path(path).read_text()
    except OSError:
        return None


def resolve_base():
    """Return path of the pristine wallpaper image."""
    current = uri_to_path(gsettings("get", SCHEMA, "picture-uri"))
    if current and str(current).startswith(str(CACHE)):
        stored = ORIG_FILE.read_text().strip() if ORIG_FILE.exists() else ""
        p = uri_to_path(stored)
        return p if p and p.exists() else None
    if current and current.exists():
        ORIG_FILE.write_text("file://" + urllib.parse.quote(str(current)))
        return current
    return None


def cpu_pct():
    try:
        fields = read("/proc/stat").split("\n")[0].split()[1:]
        vals = [int(f) for f in fields]
        total, idle = sum(vals), vals[3] + vals[4]
    except (AttributeError, ValueError, IndexError):
        return None
    prev = None
    try:
        prev = json.loads(CPU_PREV.read_text())
    except (OSError, ValueError):
        pass
    CPU_PREV.write_text(json.dumps([total, idle]))
    if not prev:
        return None
    dt, di = total - prev[0], idle - prev[1]
    return round(100 * (1 - di / dt)) if dt > 0 else None


def ram_str():
    mem = read("/proc/meminfo") or ""
    grab = lambda k: int(m.group(1)) if (m := re.search(rf"{k}:\s+(\d+)", mem)) else 0
    total, avail = grab("MemTotal"), grab("MemAvailable")
    if not total:
        return None
    return f"{(total - avail) // 1048576}/{total // 1048576}G"


def cpu_temp():
    for h in sorted(Path("/sys/class/hwmon").glob("hwmon*")):
        if (h / "name").exists() and read(h / "name").strip() == "k10temp":
            t = read(h / "temp1_input")
            if t:
                return f"{int(t) // 1000}°C"
    return None


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    base = resolve_base()
    if base:
        img = Image.open(base).convert("RGBA")
    else:
        img = Image.new("RGBA", (3840, 2160), (18, 18, 20, 255))

    W, H = img.size
    f_time = ImageFont.truetype(str(FONT_SEG7), int(H * TIME_PCT))
    f_ampm = ImageFont.truetype(str(FONT_SEG14), int(H * ZULU_PCT * 0.9))
    f_zulu = ImageFont.truetype(str(FONT_SEG14), int(H * ZULU_PCT))
    f_date = ImageFont.truetype(str(FONT_SEG14), int(H * DATE_PCT))
    f_stat = ImageFont.truetype(str(FONT_SEG14), int(H * STAT_PCT))

    now = datetime.now().astimezone()
    zulu = now.astimezone(timezone.utc)

    # Each line is a list of runs: (text, font, fill, led?)
    lines = []
    if TIME_24H:
        lines.append([(now.strftime("%H:%M"), f_time, TIME_FILL, True)])
    else:
        lines.append([
            (now.strftime("%-I:%M"), f_time, TIME_FILL, True),
            (" " + now.strftime("%p"), f_ampm, TIME_DIM, True),
        ])
    if SHOW_ZULU:
        lines.append([(zulu.strftime("%H:%M ZULU"), f_zulu, FILL_DIM, True)])
    if SHOW_DATE:
        lines.append([(now.strftime("%a %-d %b").upper(), f_date,
                       FILL_DIM, True)])
    if SHOW_STATS:
        runs = []
        if (c := cpu_pct()) is not None:
            runs.append((f"CPU {c}%   ", f_stat, CPU_COL, True))
        if (r := ram_str()):
            runs.append((f"RAM {r}   ", f_stat, RAM_COL, True))
        if (t := cpu_temp()):
            runs.append((t, f_stat, TEMP_COL, True))
        if runs:
            lines.append(runs)

    def render(target):
        margin = int(H * MARGIN_PCT)
        gap = int(H * GAP_PCT)
        y = H - margin
        for line in reversed(lines):
            asc = max(f.getmetrics()[0] for _, f, _, _ in line)
            desc = max(f.getmetrics()[1] for _, f, _, _ in line)
            y -= asc + desc
            baseline = y + asc
            x = W - margin - sum(f.getlength(t) for t, f, _, _ in line)
            for text, font, fill, _led in line:
                paste_run(target, x, baseline, text, font, fill)
                x += font.getlength(text)
            y -= gap

    # soft halo layer, blurred then composited under the sharp text
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    render(glow)
    glow = glow.filter(ImageFilter.GaussianBlur(max(2, int(H * 0.006))))
    img.alpha_composite(glow)
    render(img)

    current = uri_to_path(gsettings("get", SCHEMA, "picture-uri"))
    out = OUTS[1] if current and current.name == OUTS[0].name else OUTS[0]
    img.convert("RGB").save(out, "PNG")

    uri = "file://" + urllib.parse.quote(str(out))
    gsettings("set", SCHEMA, "picture-uri", uri)
    gsettings("set", SCHEMA, "picture-uri-dark", uri)


if __name__ == "__main__":
    main()
