"""calab — vídeo e webcam como arte de texto no terminal."""

from pathlib import Path

__version__ = "0.1.0"

_ASSETS = Path(__file__).parent / "assets"


def assets_path(name: str) -> Path:
    """Caminho de um arquivo embutido em ``calab/assets``."""
    return _ASSETS / name
