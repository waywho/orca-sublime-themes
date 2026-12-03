# Sublime Text Themes for Orca

The five color schemes that ship with Sublime Text 4, as Orca app themes and terminal themes:

- Sublime Mariana (Sublime 4) (dark, the Sublime Text 4 default)
- Sublime Monokai (Sublime 4) (dark)
- Sublime Breakers (Sublime 4) (light)
- Sublime Celeste (Sublime 4) (light)
- Sublime Sixteen (Sublime 4) (light)

## Install

```sh
orca plugin install waywho/orca-sublime-themes
```

Choose a theme under Settings → Appearance. Its terminal colors are offered with it.

## Regenerate

`tools/convert.py` reads the schemes from the installed Sublime Text app and writes `themes/` and `terminal/`:

```sh
python3 tools/convert.py
python3 -m unittest discover -s tools
orca plugin validate .
orca plugin dev watch .    # loads this folder into Orca; Ctrl-C unloads it
```

Sublime color schemes have no terminal palette. The converter picks each ANSI color from the scheme color with the nearest hue.

## Attribution

The colors come from the color schemes in Sublime Text's `Color Scheme - Default` package. Each scheme names its authors:

| Theme | Authors |
|---|---|
| Mariana | Sublime HQ Pty Ltd, Dmitri Voronianski |
| Monokai | Sublime HQ Pty Ltd, Wimer Hazenberg |
| Breakers | Sublime HQ Pty Ltd, Dmitri Voronianski |
| Celeste | Sublime HQ Pty Ltd |
| Sixteen | Sublime HQ Pty Ltd, Chris Kempson |

The light sidebar and the tab bar colors come from Sublime Text's `Default.sublime-theme`, © Sublime HQ Pty Ltd. This project is not made or endorsed by Sublime HQ.

## License

The converter and the plugin files are released under the [MIT License](LICENSE). The MIT License does not cover the original color schemes, which stay with their authors.
