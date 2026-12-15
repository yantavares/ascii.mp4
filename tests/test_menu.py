from calab.logo import render as render_logo
from calab.menu import find_videos, move


def test_menu_move_wraps():
    assert move(0, "up", 4) == 3 and move(3, "down", 4) == 0 and move(1, "x", 4) == 1
    assert move(1, "k", 4) == 0 and move(1, "j", 4) == 2


def test_find_videos(tmp_path):
    (tmp_path / "a.mp4").write_bytes(b"")
    (tmp_path / "b.MKV").write_bytes(b"")
    (tmp_path / "nota.txt").write_bytes(b"")
    names = [p.name for p in find_videos([tmp_path, tmp_path / "nao-existe"])]
    assert names == ["a.mp4", "b.MKV"]


def test_logo_fits_width():
    import re

    for cols in (30, 80, 200):
        plain = re.sub(r"\x1b\[[0-9;]*m", "", render_logo(cols))
        assert max(len(line) for line in plain.splitlines()) <= cols
