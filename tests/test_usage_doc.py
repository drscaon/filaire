"""docs/usage.md and `filaire generate --help` describe the same options, and the examples run.

The options table of docs/usage.md is written by hand, with more detail than the help; this test
fails when an option is added to or removed from the command line without the page, or the
reverse, and when an example of the help no longer parses.
"""

import re
import shlex
from pathlib import Path

from filaire.cli import GENERATE_EXAMPLES, build_parser

USAGE = Path(__file__).resolve().parents[1] / "docs" / "usage.md"


def generate_parser():
    sub = next(a for a in build_parser()._actions if a.__class__.__name__ == "_SubParsersAction")
    return sub.choices["generate"]


def documented_options() -> set[str]:
    text = USAGE.read_text(encoding="utf-8")
    section = text.split("## Options of `filaire generate`", 1)[1].split("\n## ", 1)[0]
    rows = [line for line in section.splitlines() if line.startswith("|") and not line.startswith("|---")]
    first = [row.split("|")[1] for row in rows[1:]]  # the header row left out
    return {o for cell in first for o in re.findall(r"--[a-z][a-z0-9-]*", cell)}


def test_the_usage_page_lists_every_option_of_generate_and_no_other():
    options = {s for a in generate_parser()._actions for s in a.option_strings if s.startswith("--")}
    options.discard("--help")
    documented = documented_options()
    assert options - documented == set(), "options missing from docs/usage.md"
    assert documented - options == set(), "options in docs/usage.md that generate does not take"


def test_every_example_of_the_help_parses():
    for command, _ in GENERATE_EXAMPLES:
        words = shlex.split(command)
        assert words[:2] == ["filaire", "generate"]
        build_parser().parse_args(words[1:])
