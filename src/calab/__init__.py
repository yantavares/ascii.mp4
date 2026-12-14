"""calab — vídeo e webcam como arte de texto no terminal."""

import os
from pathlib import Path

# avisos do OpenCV ao procurar câmeras sujariam a tela
os.environ.setdefault("OPENCV_LOG_LEVEL", "OFF")
os.environ.setdefault("OPENCV_VIDEOIO_DEBUG", "0")

__version__ = "0.1.0"

_ASSETS = Path(__file__).parent / "assets"


def assets_path(name: str) -> Path:
    """Caminho de um arquivo embutido em ``calab/assets``."""
    return _ASSETS / name
