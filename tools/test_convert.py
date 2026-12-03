import unittest

from convert import convert_scheme, to_hex, token_scopes

SCHEME = """{
    // a comment
    "name": "Sample",
    "variables": { "bg": "hsl(210, 15%, 22%)", "fg": "var(bg2)", "bg2": "#ffffff", },
    "globals": { "background": "var(bg)", "foreground": "var(fg)", "accent": "hsl(210, 60%, 60%)",
                 "caret": "hsl(32, 93%, 66%)", "selection": "hsla(210, 13%, 40%, 0.7)" },
    "rules": [
        { "scope": "comment, punctuation.definition.comment", "foreground": "hsl(0, 100%, 50%)", "font_style": "italic" },
        { "scope": "string - meta.mapping.key | constant", "foreground": "color(var(bg2) alpha(0.5))" },
        { "scope": "invalid", "background": "#ff0000" },
        { "scope": "variable", "foreground": "#d8dee9" },
        { "scope": "support", "foreground": "#6699cc" },
    ],
}"""


class ConvertTest(unittest.TestCase):
    def test_to_hex(self):
        self.assertEqual(to_hex("hsl(0, 100%, 50%)"), "#ff0000")
        self.assertEqual(to_hex("hsla(0, 100%, 50%, 0.5)"), "#ff000080")
        self.assertEqual(to_hex("#fff"), "#ffffff")
        self.assertEqual(to_hex("black"), "#000000")
        self.assertEqual(to_hex("color(#333 a(0.08))"), "#33333314")

    def test_token_scopes_drops_exclusions_and_splits_alternatives(self):
        self.assertEqual(token_scopes("string - meta.mapping.key | constant, comment"), ["string", "constant", "comment"])

    def test_convert_scheme(self):
        theme, terminal = convert_scheme(SCHEME)
        self.assertEqual(theme["base"], "dark")
        self.assertEqual(theme["tokens"]["--background"], "#303841")
        self.assertEqual(theme["tokens"]["--foreground"], "#ffffff")
        self.assertEqual(theme["tokens"]["--sidebar"], "#272e35")
        self.assertNotIn("--sidebar-foreground", theme["tokens"])
        self.assertEqual(theme["tokens"]["--tab-bar"], "#6a7076")
        self.assertEqual(theme["tokens"]["--tab-active"], "#303841")
        self.assertEqual(theme["tokenColors"][0], {
            "scope": ["comment", "punctuation.definition.comment"],
            "settings": {"foreground": "#ff0000", "fontStyle": "italic"},
        })
        self.assertEqual(theme["tokenColors"][1]["settings"], {"foreground": "#ffffff80"})
        self.assertEqual(len(theme["tokenColors"]), 4)
        self.assertEqual(terminal["mode"], "dark")
        self.assertEqual(terminal["terminal"]["background"], "#303841")
        self.assertEqual(terminal["terminal"]["red"], "#ff0000")
        self.assertEqual(terminal["terminal"]["blue"], "#6699cc")


    def test_light_scheme_uses_sublime_default_sidebar(self):
        theme, _ = convert_scheme('{"globals": {"background": "#ffffff", "foreground": "#333333", "caret": "#333333"}, "rules": []}')
        self.assertEqual(theme["base"], "light")
        self.assertEqual(theme["tokens"]["--sidebar"], "#ebedef")
        self.assertEqual(theme["tokens"]["--muted-foreground"], "#666666")


if __name__ == "__main__":
    unittest.main()
