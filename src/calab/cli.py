from __future__ import annotations

import argparse
import sys

from rich.console import Console

from calab import __version__
from calab.errors import CalabError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="calab", description="Vídeo e webcam como arte de texto no terminal."
    )
    parser.add_argument("--version", action="version", version=f"calab {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    try:
        parser.parse_args(argv)
    except SystemExit as exc:
        if exc.code == 0:
            return 0
        raise
    try:
        return 0
    except CalabError as exc:
        Console(stderr=True).print(f"[bold red]erro:[/] {exc}")
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
