from __future__ import annotations

import argparse
import sys
from pathlib import Path

from rich.console import Console

from calab import __version__, assets_path
from calab.errors import CalabError
from calab.player import play
from calab.renderers import DEFAULT_MODE, MODES
from calab.sources import CameraSource, FileSource, list_cameras

HELP_EPILOG = """\
exemplos:
  calab                         menu interativo
  calab demo                    vídeo de exemplo em loop (m troca o modo)
  calab play video.mp4 --mode hq
  calab cams                    testa as câmeras com pré-visualização
  calab export video.mp4 -o saida.mp4 --mode hq
"""


def _common() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument("--mode", choices=MODES, default=DEFAULT_MODE, help=f"modo de renderização (padrão: {DEFAULT_MODE})")
    p.add_argument("--mono", action="store_true", help="sem cor")
    p.add_argument("--motion", action="store_true", help="destaca em vermelho o que se mexe")
    p.add_argument("--no-audio", action="store_true", help="não toca o áudio")
    p.add_argument("--width", type=int, metavar="N", help="largura máxima em colunas")
    p.add_argument("--font", type=Path, metavar="TTF", help="fonte .ttf para o modo hq e a exportação")
    return p


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="calab",
        description="Vídeo e webcam como arte de texto no terminal.",
        epilog=HELP_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="version", version=f"calab {__version__}")
    sub = parser.add_subparsers(dest="command", metavar="comando")
    common = _common()

    p = sub.add_parser("play", parents=[common], help="toca um vídeo com áudio")
    p.add_argument("video", type=Path)
    p.add_argument("--loop", action="store_true", help="repete ao terminar")

    p = sub.add_parser("cam", parents=[common], help="webcam ao vivo")
    p.add_argument("--device", type=int, default=None, metavar="N", help="índice da câmera (padrão: a primeira)")
    p.add_argument("--no-mirror", action="store_true", help="não espelhar a imagem")

    p = sub.add_parser("cams", parents=[common], help="lista e testa as câmeras com pré-visualização")
    p.add_argument("--no-mirror", action="store_true", help="não espelhar a imagem")

    p = sub.add_parser("render", parents=[common], help="pré-processa em alta qualidade (hq) e toca")
    p.add_argument("video", type=Path)

    p = sub.add_parser("export", parents=[common], help="grava o vídeo renderizado em MP4, com áudio")
    p.add_argument("video", type=Path)
    p.add_argument("-o", "--output", type=Path, help="arquivo de saída (padrão: <nome>_calab.mp4)")

    sub.add_parser("demo", parents=[common], help="vídeo de exemplo em loop")
    return parser


def _check_font(font: Path | None) -> Path | None:
    if font is not None and not font.is_file():
        raise CalabError(f"Fonte não encontrada: {font}")
    return font


def _play_file(path: Path, args, *, mode: str | None = None, loop: bool = False, force: bool = False) -> None:
    source = FileSource(path)
    play(
        source,
        mode or args.mode,
        not args.mono,
        args.motion,
        path.name,
        loop=loop,
        audio=not args.no_audio,
        max_cols=args.width,
        font=args.font,
        force_prerender=force,
    )


def _play_camera(index: int, mode: str, color: bool, motion: bool, mirror: bool, max_cols=None, font=None) -> None:
    play(CameraSource(index, mirror=mirror), mode, color, motion, f"Câmera {index}",
         audio=False, max_cols=max_cols, font=font)


def _export(path: Path, out: Path | None, mode: str, color: bool, motion: bool, cols: int | None, font) -> Path:
    from rich.progress import BarColumn, Progress, TaskProgressColumn, TextColumn, TimeRemainingColumn

    from calab.export import export

    if out is None:
        # ao lado do original, a menos que seja o vídeo embutido (pasta de instalação): aí, na pasta atual
        folder = Path.cwd() if path.resolve().parent == assets_path("").resolve() else path.parent
        out = folder / f"{path.stem}_calab.mp4"
    console = Console(stderr=True)
    with Progress(
        TextColumn(f"[bold magenta]Exportando[/] {path.name} [dim]({mode})"),
        BarColumn(bar_width=None),
        TaskProgressColumn(),
        TextColumn("· restam"),
        TimeRemainingColumn(),
        console=console,
        transient=True,
    ) as progress:
        task = progress.add_task("export", total=None)
        export(path, out, mode, color, motion, cols=cols or 160, font=font,
               progress=lambda i, n: progress.update(task, completed=i, total=n))
    console.print(f"[bold green]Pronto:[/] {out}")
    return out


def _run_menu() -> None:
    from calab import menu

    while True:
        choice = menu.next_choice()
        if choice.action == "quit":
            return
        try:
            if choice.action == "play":
                play(FileSource(choice.path), choice.mode, choice.color, choice.motion, choice.path.name,
                     loop=choice.loop)
            elif choice.action == "cam":
                _play_camera(choice.camera, choice.mode, choice.color, choice.motion, True)
            elif choice.action == "export":
                _export(choice.path, None, choice.mode, choice.color, choice.motion, None, None)
                input("Enter para voltar ao menu…")
        except CalabError as exc:
            menu.show_error(str(exc))  # volta ao menu em vez de fechar o programa


def _dispatch(args) -> int:
    cmd = args.command
    if cmd is None:
        _run_menu()
        return 0
    font = _check_font(args.font)
    if cmd == "play":
        _play_file(args.video, args, loop=args.loop)
    elif cmd == "demo":
        _play_file(assets_path("SampleVideo.mp4"), args, loop=True)
    elif cmd == "render":
        _play_file(args.video, args, mode="hq", force=True)
    elif cmd == "export":
        FileSource(args.video).close()  # valida antes de começar
        _export(args.video, args.output, args.mode, not args.mono, args.motion, args.width, font)
    elif cmd == "cam":
        index = args.device
        if index is None:
            cams = list_cameras()
            if not cams:
                raise CalabError("Nenhuma câmera encontrada")
            index = cams[0].index
        _play_camera(index, args.mode, not args.mono, args.motion, not args.no_mirror, args.width, font)
    elif cmd == "cams":
        from calab.menu import pick_camera
        from calab.terminal import Screen

        cams = list_cameras()
        if not cams:
            raise CalabError("Nenhuma câmera encontrada")
        with Screen() as screen:
            index = pick_camera(screen, cams, mirror=not args.no_mirror)
        if index is not None:
            _play_camera(index, args.mode, not args.mono, args.motion, not args.no_mirror, args.width, font)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        if exc.code == 0:
            return 0
        raise
    try:
        return _dispatch(args)
    except CalabError as exc:
        Console(stderr=True).print(f"[bold red]erro:[/] {exc}")
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
