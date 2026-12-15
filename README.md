# gnome-bg-clock

A BGInfo-style desk clock for GNOME (and friends): it bakes a clock, date,
Zulu/UTC time and live CPU stats directly into your desktop wallpaper, so the
info lives *in the background* — behind every window, no widgets, no
extensions, no layer-shell hacks.

Made for a spare monitor that mostly sits there showing the wallpaper.

[![Security](https://github.com/MikeLindner/gnome-bg-clock/actions/workflows/security.yml/badge.svg)](https://github.com/MikeLindner/gnome-bg-clock/actions/workflows/security.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![style](https://img.shields.io/badge/style-LED%20segments-brightgreen)

```
                                                10:58 PM
                                              12:28 ZULU
                                              TUE 15 DEC
                                    CPU 3%   RAM 17/30G   46°C
```

Rendered in [DSEG](https://github.com/keshikan/DSEG) 7/14-segment fonts with a
soft LED glow, bottom-right corner, colors per stat.

## How it works

- A `systemd --user` timer runs the script every minute, on the minute.
- The script reads the current `picture-uri`, composites the text with Pillow,
  and writes the result to an alternating pair of files (`wp-a.png`/`wp-b.png`
  in `~/.cache/deskclock/`) so the URI change forces a reload.
- It keeps track of your *original* wallpaper (`orig_uri`), so text never
  accumulates — and if you change wallpaper normally, it adopts the new one.
- Works on Wayland and X11, GNOME or anything else that respects
  `org.gnome.desktop.background`. It is, after all, just a picture.
- Translucency is real: each text run is drawn to its own layer and composited
  at `fill_alpha × 2^-STOPS_DOWN` (Pillow ignores fill alpha on `draw.text`,
  so naive approaches can't actually dim).

## Requirements

- `python3` + `python-pillow`
- `gsettings` (you have a GNOME desktop, so you have this)
- The [DSEG fonts](https://github.com/keshikan/DSEG) (OFL) — install script
  fetches them for you

## Install

```bash
./install.sh
```

or manually:

```bash
install -Dm755 deskclock-wallpaper.py ~/.local/bin/deskclock-wallpaper.py
install -Dm644 systemd/deskclock-wallpaper.{service,timer} -t ~/.config/systemd/user/

mkdir -p ~/.local/share/fonts/dseg
curl -fsSL -o /tmp/dseg.zip \
  https://github.com/keshikan/DSEG/releases/download/v0.46/fonts-DSEG_v046.zip
unzip -o -j /tmp/dseg.zip \
  '*/DSEG7-Classic/DSEG7Classic-Bold.ttf' \
  '*/DSEG14-Classic/DSEG14Classic-Regular.ttf' \
  -d ~/.local/share/fonts/dseg/

systemctl --user daemon-reload
systemctl --user enable --now deskclock-wallpaper.timer
```

## Uninstall

```bash
systemctl --user disable --now deskclock-wallpaper.timer
gsettings set org.gnome.desktop.background picture-uri      "$(cat ~/.cache/deskclock/orig_uri)"
gsettings set org.gnome.desktop.background picture-uri-dark "$(cat ~/.cache/deskclock/orig_uri)"
rm ~/.local/bin/deskclock-wallpaper.py
rm ~/.config/systemd/user/deskclock-wallpaper.{service,timer}
rm -rf ~/.cache/deskclock
```

## Configuration

Tweakables live at the top of `deskclock-wallpaper.py`:

| Setting | Meaning | Default |
|---|---|---|
| `TIME_24H` | 24h digits, or 12h + small AM/PM suffix | `False` |
| `SHOW_ZULU` / `SHOW_DATE` / `SHOW_STATS` | line on/off | all on |
| `STOPS_DOWN` | photographic stops of dimming; `2` = ¼ opacity | `2` |
| `TIME_FILL`, `CPU_COL`, `RAM_COL`, `TEMP_COL` | RGBA colors | white / green / amber / cyan |
| `MARGIN_PCT`, `*_PCT` sizes | fractions of image height | tuned for 1080p+ |
| `CORNER` | — | bottom-right (hardcoded, easy to extend) |

## Notes / limitations

- Minute granularity — it's a wallpaper, not a widget. Seconds would mean a
  wallpaper reload every second; not worth it.
- `picture-options: stretched` puts the block bottom-right on *every* monitor.
- Text glyphs are limited to what DSEG covers (digits, letters, `: - . / % °`),
  which is everything used here.

## Security

Every push runs **Bandit** (Python SAST), **ShellCheck**, **Gitleaks** and
**CodeQL** via [`.github/workflows/security.yml`](.github/workflows/security.yml),
plus Dependabot for deps and actions. See [SECURITY.md](SECURITY.md).

## License

MIT — see [LICENSE](LICENSE).

---

Made by Michael Lindner using [Devin](https://devin.ai).
