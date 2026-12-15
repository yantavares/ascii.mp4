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


def test_clean_path_handles_paste_and_drag():
    from calab.menu import clean_path

    assert str(clean_path("'/tmp/meu video.mp4' ")) == "/tmp/meu video.mp4"
    assert str(clean_path('"/tmp/a.mp4"')) == "/tmp/a.mp4"
    assert str(clean_path("file:///tmp/meu%20video.mp4")) == "/tmp/meu video.mp4"
    assert str(clean_path("/tmp/meu\\ video.mp4")) == "/tmp/meu video.mp4"


def test_visible_window_follows_selection():
    from calab.menu import visible_window

    assert visible_window(0, 5, 10) == (0, 5)
    assert visible_window(0, 30, 10) == (0, 10)
    start, end = visible_window(25, 30, 10)
    assert start <= 25 < end and end - start == 10 and end <= 30
    assert visible_window(29, 30, 10) == (20, 30)


def test_menu_errors_return_to_menu(monkeypatch, capsys):
    from calab import cli, menu

    choices = iter([menu.Choice("play", path=__import__("pathlib").Path("/nao/existe.mp4")), menu.Choice("quit")])
    shown = []
    monkeypatch.setattr(menu, "next_choice", lambda: next(choices))
    monkeypatch.setattr(menu, "show_error", lambda msg: shown.append(msg))
    assert cli.main([]) == 0
    assert shown and "Arquivo não encontrado" in shown[0]
