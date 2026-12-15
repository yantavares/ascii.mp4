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


def test_camera_preview_scales_but_stays_a_preview():
    from calab.menu import preview_size

    # cresce com o terminal, mas fica bem menor que a tela cheia: é só uma prévia
    pc, pr = preview_size(640, 480, cols=440, avail=250, aspect=0.5)
    assert 0.45 * 440 <= pc <= 0.6 * 440 and pr <= 250
    small = preview_size(640, 480, cols=100, avail=30, aspect=0.5)
    assert small[0] < pc
    # terminal baixo: limitada pela altura disponível (menos a moldura)
    pc, pr = preview_size(640, 480, cols=440, avail=40, aspect=0.5)
    assert pr <= 38


def test_preview_box_has_label_and_corners():
    from calab.menu import preview_box

    text = _plain(preview_box(left=10, top=5, width=30, height=4, label="prévia · câmera #2"))
    assert "╭" in text and "╮" in text and "╰" in text and "╯" in text
    assert "prévia · câmera #2" in text


def test_camera_picker_says_it_is_a_preview(monkeypatch):
    from calab import menu

    monkeypatch.setattr(menu, "terminal_size", lambda: (120, 40))
    text, _ = menu._compose_list(menu.CAMERA_TITLE, [("Cam", "#0")], 0, menu.CAMERA_FOOTER,
                                 extra=menu.CAMERA_HINT, middle=False)
    plain = _plain(text)
    assert "passo 1 de 3" in plain and "prévia" in plain and "continuar" in plain


def _plain(text):
    import re

    return re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", text)


def test_logo_scales_with_terminal():
    from calab.logo import lines

    small = [_plain(l) for l in lines(80, 24)]
    big = [_plain(l) for l in lines(440, 270)]
    assert len(small) == 4  # 3 linhas de letras + slogan, como antes
    width = max(len(l) for l in big)
    assert 100 <= width <= 440
    assert len(big) >= 3 * 3 + 1  # letras pelo menos 3x maiores


def test_menu_is_centered_in_big_terminal(monkeypatch):
    from calab import menu

    monkeypatch.setattr(menu, "terminal_size", lambda: (300, 90))
    text, _ = menu._compose_list("Escolha", [("Demo", "toca o exemplo"), ("Sair", "")], 0, "rodapé")
    rows = _plain(text).split("\r\n")
    title = next(i for i, r in enumerate(rows) if "Escolha" in r)
    assert title > 10  # centralizado na vertical
    assert len(rows[title]) - len(rows[title].lstrip()) > 100  # e na horizontal
