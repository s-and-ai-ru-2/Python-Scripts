"""Contract regression tests for Font Art/FontArt.py (Task R35-T051)."""

import importlib.util
import io
import os
import runpy
import sys
import types
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

DEFAULT_MODULE_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "FontArt.py"
)

# Preconditions established by Font Art/FontArt.py source lines:
# - Font Art/FontArt.py:1 -> import os
# - Font Art/FontArt.py:2 -> from pyfiglet import Figlet
# - Font Art/FontArt.py:3 -> text = Figlet(font="slant")
# - Font Art/FontArt.py:4 -> os.system("cls")
# - Font Art/FontArt.py:5 -> os.system("mode con: cols=75 lines=30")
# - Font Art/FontArt.py:6 -> print(text.renderText("Dhanush N"))


def get_module_path():
    return os.environ.get("FONT_ART_MODULE_PATH", DEFAULT_MODULE_PATH)


def make_fake_figlet_class(call_log):
    """Build a deterministic Figlet stand-in that records calls without pyfiglet."""

    class FakeFiglet:
        def __init__(self, font="slant"):
            self.font = font
            call_log.append(("init", font))

        def renderText(self, text):
            call_log.append(("renderText", text))
            if text == "":
                return ""
            return f"<{self.font}:{text}>"

    return FakeFiglet


def load_font_art_module(module_path=None):
    """Load FontArt.py with pyfiglet and os.system mocked."""
    target = module_path or get_module_path()
    figlet_calls = []
    system_calls = []
    fake_cls = make_fake_figlet_class(figlet_calls)
    fake_pyfiglet = types.ModuleType("pyfiglet")
    fake_pyfiglet.Figlet = fake_cls

    spec = importlib.util.spec_from_file_location("font_art_under_test", target)
    mod = importlib.util.module_from_spec(spec)
    stdout_buf = io.StringIO()
    with (
        patch.dict(sys.modules, {"pyfiglet": fake_pyfiglet}),
        patch("os.system", side_effect=lambda cmd: system_calls.append(cmd) or 0),
        redirect_stdout(stdout_buf),
    ):
        spec.loader.exec_module(mod)
    return mod, fake_cls, figlet_calls, system_calls, stdout_buf.getvalue()


class TestFontArtContract(unittest.TestCase):
    """Regression suite locking down FontArt.py contract, values, and side effects."""

    def test_ordinary_default_script_execution(self):
        """Ordinary script run ('Dhanush N', font='slant') emits expected output and system calls."""
        figlet_calls = []
        system_calls = []
        fake_cls = make_fake_figlet_class(figlet_calls)
        fake_pyfiglet = types.ModuleType("pyfiglet")
        fake_pyfiglet.Figlet = fake_cls
        stdout_buf = io.StringIO()

        with (
            patch.dict(sys.modules, {"pyfiglet": fake_pyfiglet}),
            patch("os.system", side_effect=lambda cmd: system_calls.append(cmd) or 0),
            redirect_stdout(stdout_buf),
        ):
            ns = runpy.run_path(get_module_path(), run_name="__main__")

        # Returned/printed output verified separately from observable os.system mutations
        self.assertEqual(stdout_buf.getvalue(), "<slant:Dhanush N>\n")
        self.assertEqual(system_calls, ["cls", "mode con: cols=75 lines=30"])
        self.assertEqual(
            figlet_calls,
            [("init", "slant"), ("renderText", "Dhanush N")],
        )
        self.assertIn("text", ns)

    def test_smallest_valid_empty_input(self):
        """Smallest supported string input ('') returns '' and still emits exact side effects."""
        mod, _, _, _, _ = load_font_art_module()
        self.assertTrue(
            hasattr(mod, "render_font_art"),
            "render_font_art helper must exist to accept smallest valid input ''",
        )
        figlet_calls = []
        system_calls = []
        printed = []
        fake_cls = make_fake_figlet_class(figlet_calls)
        raw_input = ""

        returned = mod.render_font_art(
            raw_input,
            font="slant",
            figlet_factory=fake_cls,
            system_fn=lambda cmd: system_calls.append(cmd) or 0,
            output_fn=lambda s: printed.append(s),
        )

        # Returned value checked separately from observable side effects
        self.assertEqual(returned, "")
        self.assertEqual(printed, [""])
        self.assertEqual(system_calls, ["cls", "mode con: cols=75 lines=30"])
        self.assertEqual(figlet_calls, [("init", "slant"), ("renderText", "")])
        self.assertEqual(raw_input, "")

    def test_smallest_nonempty_input(self):
        """Smallest non-empty input ('A') produces '<slant:A>' and exact console commands."""
        mod, _, _, _, _ = load_font_art_module()
        self.assertTrue(
            hasattr(mod, "render_font_art"),
            "render_font_art helper must exist to accept smallest non-empty input 'A'",
        )
        figlet_calls = []
        system_calls = []
        printed = []
        fake_cls = make_fake_figlet_class(figlet_calls)

        returned = mod.render_font_art(
            "A",
            font="slant",
            figlet_factory=fake_cls,
            system_fn=lambda cmd: system_calls.append(cmd) or 0,
            output_fn=lambda s: printed.append(s),
        )

        self.assertEqual(returned, "<slant:A>")
        self.assertEqual(printed, ["<slant:A>"])
        self.assertEqual(system_calls, ["cls", "mode con: cols=75 lines=30"])
        self.assertEqual(figlet_calls, [("init", "slant"), ("renderText", "A")])

    def test_repeated_value_and_whitespace_boundary(self):
        """Repeated character input ('AAA'), whitespace (' '), and repeated calls stay isolated."""
        mod, _, _, _, _ = load_font_art_module()
        self.assertTrue(
            hasattr(mod, "render_font_art"),
            "render_font_art helper must exist for repeated-value contract checks",
        )
        calls_one, sys_one, out_one = [], [], []
        calls_two, sys_two, out_two = [], [], []
        calls_ws, sys_ws, out_ws = [], [], []

        r1 = mod.render_font_art(
            "AAA",
            figlet_factory=make_fake_figlet_class(calls_one),
            system_fn=lambda cmd: sys_one.append(cmd) or 0,
            output_fn=lambda s: out_one.append(s),
        )
        r2 = mod.render_font_art(
            "AAA",
            figlet_factory=make_fake_figlet_class(calls_two),
            system_fn=lambda cmd: sys_two.append(cmd) or 0,
            output_fn=lambda s: out_two.append(s),
        )
        r_ws = mod.render_font_art(
            " ",
            figlet_factory=make_fake_figlet_class(calls_ws),
            system_fn=lambda cmd: sys_ws.append(cmd) or 0,
            output_fn=lambda s: out_ws.append(s),
        )

        self.assertEqual(r1, "<slant:AAA>")
        self.assertEqual(r2, "<slant:AAA>")
        self.assertEqual(out_one, ["<slant:AAA>"])
        self.assertEqual(out_two, ["<slant:AAA>"])
        self.assertEqual(sys_one, ["cls", "mode con: cols=75 lines=30"])
        self.assertEqual(sys_two, ["cls", "mode con: cols=75 lines=30"])
        self.assertEqual(r_ws, "<slant: >")
        self.assertEqual(out_ws, ["<slant: >"])
        self.assertEqual(sys_ws, ["cls", "mode con: cols=75 lines=30"])

    def test_repeated_script_execution_isolation(self):
        """Running FontArt.py twice as __main__ gives identical output and system calls."""
        outputs = []
        sys_logs = []
        for _ in range(2):
            figlet_calls = []
            system_calls = []
            fake_pyfiglet = types.ModuleType("pyfiglet")
            fake_pyfiglet.Figlet = make_fake_figlet_class(figlet_calls)
            stdout_buf = io.StringIO()
            with (
                patch.dict(sys.modules, {"pyfiglet": fake_pyfiglet}),
                patch("os.system", side_effect=lambda cmd, s=system_calls: s.append(cmd) or 0),
                redirect_stdout(stdout_buf),
            ):
                runpy.run_path(get_module_path(), run_name="__main__")
            outputs.append(stdout_buf.getvalue())
            sys_logs.append(system_calls)

        self.assertEqual(outputs, ["<slant:Dhanush N>\n", "<slant:Dhanush N>\n"])
        self.assertEqual(
            sys_logs,
            [
                ["cls", "mode con: cols=75 lines=30"],
                ["cls", "mode con: cols=75 lines=30"],
            ],
        )


if __name__ == "__main__":
    unittest.main()
