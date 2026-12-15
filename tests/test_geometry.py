from calab.geometry import fit


def test_fit_landscape_limited_by_width():
    assert fit(1280, 720, 160, 100, 0.5) == (160, 45)


def test_fit_landscape_limited_by_height():
    assert fit(1280, 720, 160, 40, 0.5) == (142, 40)


def test_fit_portrait():
    assert fit(720, 1280, 160, 40, 0.5) == (45, 40)


def test_fit_never_zero():
    assert fit(1280, 720, 1, 1, 0.5) == (1, 1)


def test_env_cell_aspect_overrides_terminal_pixels(monkeypatch):
    from calab import geometry

    monkeypatch.setattr(geometry, "_winsize", lambda fd: (50, 100, 1000, 1000))  # terminal diz 0.5
    monkeypatch.setenv("CALAB_CELL_ASPECT", "0.45")
    assert geometry.cell_aspect() == 0.45
    monkeypatch.delenv("CALAB_CELL_ASPECT")
    assert geometry.cell_aspect() == 0.5
