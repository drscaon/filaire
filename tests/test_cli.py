import json

import pytest

from filaire import __version__
from filaire.cli import main


def test_list_and_ends(capsys):
    assert main(["list"]) == 0
    out = capsys.readouterr().out
    assert "usb_c" in out and "Jackets" in out
    assert main(["ends"]) == 0
    assert "c13_inline" in capsys.readouterr().out


def test_version(capsys):
    with pytest.raises(SystemExit):
        main(["--version"])
    assert __version__ in capsys.readouterr().out


def test_generate_options(tmp_path, capsys):
    code = main(
        [
            "generate",
            "--preset",
            "audio_jack",
            "--count",
            "2",
            "--length",
            "0.5",
            "--end-a",
            "cut",
            "--end-b",
            "jack35_inline",
            "--layout",
            "straight",
            "--out",
            str(tmp_path),
        ]
    )
    assert code == 0
    out = capsys.readouterr().out
    summary = json.loads(out[: out.rindex("}") + 1])
    assert summary["end_a"] == {"cut": 2} and summary["end_b"] == {"jack35_inline": 2}
    assert summary["length_m"] == {"min": 0.5, "max": 0.5}
    assert (tmp_path / "audio_jack" / "filaire_audio_jack.usdc").exists()


def test_bad_options():
    for argv in (
        ["generate", "--count", "0"],
        ["generate", "--end-a", "banana"],
        ["generate", "--length", "-1"],
    ):
        with pytest.raises(SystemExit):
            main(argv)


@pytest.mark.slow
def test_preview_and_connectors(tmp_path):
    pytest.importorskip("matplotlib")
    main(["generate", "--preset", "ribbon_idc", "--count", "2", "--out", str(tmp_path)])
    assert main(["preview", str(tmp_path / "ribbon_idc")]) == 0
    assert (tmp_path / "ribbon_idc" / "sheet.png").exists()
    assert main(["connectors", "--out", str(tmp_path / "c.png")]) == 0


def test_no_physics_and_addon(tmp_path, capsys):
    from pxr import Usd, UsdPhysics

    assert (
        main(["generate", "--preset", "usb_c", "--count", "1", "--no-physics", "--out", str(tmp_path)]) == 0
    )
    stage = Usd.Stage.Open(str(tmp_path / "usb_c" / "filaire_usb_c.usdc"))
    assert not any(p.HasAPI(UsdPhysics.RigidBodyAPI) for p in stage.Traverse())
    assert main(["blender-addon", "--out", str(tmp_path / "a.zip")]) == 0
    assert (tmp_path / "a.zip").exists()


def test_list_prints_on_a_console_that_is_not_utf8():
    """cp1252 has no diameter or ohm sign: the command must still print."""
    import os
    import subprocess
    import sys

    env = dict(os.environ, PYTHONIOENCODING="cp1252")
    done = subprocess.run([sys.executable, "-m", "filaire", "list"], env=env, capture_output=True)
    assert done.returncode == 0, done.stderr.decode("cp1252", "replace")
    assert done.stdout


@pytest.mark.parametrize("command", ["preview", "sim-test", "blender-test"])
def test_a_folder_that_does_not_exist_is_named(tmp_path, capsys, command):
    missing = tmp_path / "output" / "nothing"
    with pytest.raises(SystemExit) as stop:
        main([command, str(missing)])
    assert stop.value.code == 2
    message = capsys.readouterr().err
    assert f"{missing} does not exist" in message and "filaire generate" in message
    assert not missing.exists()
