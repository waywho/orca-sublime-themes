"""Convert Sublime Text's built-in color schemes into Orca theme and terminal theme files.

Usage: python3 tools/convert.py ["/Applications/Sublime Text.app/Contents/MacOS/Packages/Color Scheme - Default.sublime-package"]
"""

import colorsys
import json
import re
import sys
import zipfile
from pathlib import Path

DEFAULT_PACKAGE = "/Applications/Sublime Text.app/Contents/MacOS/Packages/Color Scheme - Default.sublime-package"
NAMED_COLORS = {"black": "#000000", "white": "#ffffff"}
FONT_STYLES = {"bold", "italic", "underline", "strikethrough"}
# Sublime's "Default" UI theme draws the same light sidebar for every color scheme
# (Theme - Default.sublime-package, Default.sublime-theme: sidebar_bg, sidebar_label, sidebar_row_selected).
SIDEBAR_TOKENS = {
    "--sidebar": "hsl(215, 10%, 93%)",
    "--sidebar-foreground": "hsl(0, 0%, 20%)",
    "--sidebar-accent": "hsl(215, 10%, 80%)",
    "--sidebar-accent-foreground": "hsl(0, 0%, 5%)",
    "--sidebar-border": "hsl(215, 10%, 85%)",
}
ANSI_HUES = {"red": 0, "yellow": 55, "green": 120, "cyan": 180, "blue": 215, "magenta": 300}


def to_hex(color):
    color = color.strip()
    if color in NAMED_COLORS:
        return NAMED_COLORS[color]
    if match := re.fullmatch(r"color\((.+?)\s+(?:alpha|a)\(([\d.]+)\)\)", color):
        return to_hex(match[1])[:7] + f"{round(float(match[2]) * 255):02x}"
    if match := re.fullmatch(r"hsla?\(([\d.]+),\s*([\d.]+)%,\s*([\d.]+)%(?:,\s*([\d.]+))?\)", color):
        hue, saturation, lightness, alpha = match.groups()
        rgb = colorsys.hls_to_rgb(float(hue) / 360, float(lightness) / 100, float(saturation) / 100)
        hex_color = "#" + "".join(f"{round(channel * 255):02x}" for channel in rgb)
        return hex_color + (f"{round(float(alpha) * 255):02x}" if alpha and float(alpha) < 1 else "")
    if match := re.fullmatch(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})", color):
        digits = match[1].lower()
        return "#" + ("".join(c * 2 for c in digits) if len(digits) == 3 else digits)
    raise ValueError(f"Unsupported color: {color}")


def token_scopes(selector):
    """Sublime selectors allow exclusions ("string - meta.key") and "|"; TextMate scopes do not, so keep the included part."""
    return [part.split(" - ")[0].strip() for part in re.split(r"[,|]", selector) if part.split(" - ")[0].strip()]


def rgb(hex_color):
    return [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]


def is_dark(hex_color):
    red, green, blue = rgb(hex_color)
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue < 0.5


def blend(hex_color, other, amount):
    return "#" + "".join(
        f"{round((channel * (1 - amount) + other_channel * amount) * 255):02x}"
        for channel, other_channel in zip(rgb(hex_color), rgb(other))
    )


def ansi_color(hue, candidates, fallback):
    def hue_distance(hex_color):
        distance = abs(colorsys.rgb_to_hls(*rgb(hex_color))[0] * 360 - hue)
        return min(distance, 360 - distance)

    near = [c for c in candidates if hue_distance(c) <= 45]
    return min(near, key=hue_distance) if near else fallback


def convert_scheme(text):
    text = re.sub(r"^\s*//.*$", "", text, flags=re.M)
    scheme = json.loads(re.sub(r",(\s*[}\]])", r"\1", text))
    variables = scheme.get("variables", {})

    def resolve(value):
        while "var(" in value:
            value = re.sub(r"var\(([\w-]+)\)", lambda m: variables[m[1]], value)
        return to_hex(value)

    globals_ = scheme["globals"]
    background, foreground = resolve(globals_["background"]), resolve(globals_["foreground"])
    accent = resolve(globals_.get("accent") or globals_["caret"])
    dark = is_dark(background)

    token_colors = []
    for rule in scheme["rules"]:
        if not isinstance(rule.get("foreground"), str):
            continue
        settings = {"foreground": resolve(rule["foreground"])}
        styles = [s for s in rule.get("font_style", "").split() if s in FONT_STYLES]
        if styles:
            settings["fontStyle"] = " ".join(styles)
        token_colors.append({"scope": token_scopes(rule["scope"]), "settings": settings})

    comment = next((t["settings"]["foreground"] for t in token_colors if "comment" in t["scope"]), foreground)[:7]
    saturated = [
        c[:7] for c in [t["settings"]["foreground"] for t in token_colors] + [accent]
        if max(rgb(c)) - min(rgb(c)) >= 0.12
    ]

    # Default.sublime-theme: tabset_dark_bg and tabset_light_bg.
    tab_bar = blend(background, "#ffffff", 0.28) if dark else blend(background, "#000000", 0.25)
    theme = {
        "schemaVersion": 1,
        "base": "dark" if dark else "light",
        "tokens": {
            "--background": background,
            "--editor-surface": background,
            "--foreground": foreground,
            "--primary": accent[:7],
            "--primary-foreground": "#000000" if not is_dark(accent) else "#ffffff",
            "--muted-foreground": comment,
            "--editor-selection": resolve(globals_["selection"]) if "selection" in globals_ else blend(background, foreground, 0.2),
            **{token: to_hex(color) for token, color in SIDEBAR_TOKENS.items()},
            "--tab-bar": tab_bar,
            "--tab-active": background,
            "--tab-active-foreground": "#ffffff" if dark else "#333333",
            "--tab-inactive": tab_bar,
            "--tab-inactive-foreground": "#ffffff" if dark else "#333333",
            "--tab-active-indicator": accent[:7],
        },
        "tokenColors": token_colors,
    }

    colors = {name: ansi_color(hue, saturated, to_hex(f"hsl({hue}, 60%, {60 if dark else 45}%)")) for name, hue in ANSI_HUES.items()}
    terminal = {
        "schemaVersion": 1,
        "mode": theme["base"],
        "terminal": {
            "foreground": foreground,
            "background": background,
            "cursor": resolve(globals_.get("caret", globals_["foreground"]))[:7],
            "black": "#000000" if dark else foreground,
            **colors,
            "white": foreground if dark else comment,
            "brightBlack": comment,
            **{f"bright{name.capitalize()}": color for name, color in colors.items()},
            "brightWhite": "#ffffff",
        },
    }
    return theme, terminal


def main(package_path):
    root = Path(__file__).resolve().parent.parent
    with zipfile.ZipFile(package_path) as package:
        for filename in sorted(package.namelist()):
            if not filename.endswith(".sublime-color-scheme"):
                continue
            slug = "sublime-" + Path(filename).stem.lower()
            theme, terminal = convert_scheme(package.read(filename).decode())
            for folder, data in (("themes", theme), ("terminal", terminal)):
                (root / folder).mkdir(exist_ok=True)
                (root / folder / f"{slug}.json").write_text(json.dumps(data, indent=2) + "\n")
            print(f"{slug}: {theme['base']}, {len(theme['tokenColors'])} token rules")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PACKAGE)
