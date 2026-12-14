from calab import assets_path
from calab.cli import main


def test_version(capsys):
    assert main(["--version"]) == 0
    assert "calab 0.1.0" in capsys.readouterr().out


def test_assets_exist():
    assert assets_path("ComicMono.ttf").is_file()
    assert assets_path("SampleVideo.mp4").is_file()
