from fractions import Fraction
from pathlib import Path

import av
import numpy as np
import pytest


def make_silent_video(directory: Path, frames: int = 10) -> Path:
    """MP4 de quadros pretos 64×36 sem faixa de áudio."""
    path = Path(directory) / "silent.mp4"
    with av.open(str(path), "w") as out:
        stream = out.add_stream("libx264", rate=10)
        ctx = stream.codec_context
        ctx.width, ctx.height, ctx.pix_fmt = 64, 36, "yuv420p"
        for i in range(frames):
            frame = av.VideoFrame.from_ndarray(np.zeros((36, 64, 3), np.uint8), format="rgb24")
            frame.pts = i
            frame.time_base = Fraction(1, 10)
            for packet in stream.encode(frame):
                out.mux(packet)
        for packet in stream.encode():
            out.mux(packet)
    return path


@pytest.fixture
def silent_video(tmp_path):
    return make_silent_video(tmp_path)


def make_vfr_video(directory: Path) -> tuple[Path, list[float]]:
    """MP4 de taxa variável: 20 quadros a 10 fps e depois 5 quadros a 2 fps. Devolve (caminho, tempos)."""
    path = Path(directory) / "vfr.mp4"
    times = [i / 10 for i in range(20)] + [2.0 + i / 2 for i in range(5)]
    with av.open(str(path), "w") as out:
        stream = out.add_stream("libx264", rate=10)
        ctx = stream.codec_context
        ctx.width, ctx.height, ctx.pix_fmt = 64, 36, "yuv420p"
        stream.time_base = Fraction(1, 1000)
        for i, t in enumerate(times):
            img = np.full((36, 64, 3), (i * 10) % 256, np.uint8)
            frame = av.VideoFrame.from_ndarray(img, format="rgb24")
            frame.pts = round(t * 1000)
            frame.time_base = Fraction(1, 1000)
            for packet in stream.encode(frame):
                out.mux(packet)
        for packet in stream.encode():
            out.mux(packet)
    return path, times
