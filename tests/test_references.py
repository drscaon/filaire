"""Every asset has reference values (tests/golden/every.json), so that no release changes one unseen."""

import json
from pathlib import Path

from filaire.cable import PRESETS


def test_every_asset_has_a_reference():
    cases = json.loads((Path(__file__).parent / "golden" / "cases.json").read_text(encoding="utf-8"))
    names = sorted(cases["every"]["names"])
    # missing: add it to "every" in cases.json, then PRIMVARIA_GOLDEN_UPDATE=1 pytest tests/test_golden.py
    assert names == sorted(PRESETS)
