"""Menu interativo com setas: escolhe fonte, câmera (com pré-visualização ao vivo), modo e opções."""

from __future__ import annotations

import re
import shlex
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote, urlparse

from calab import assets_path, logo
from calab.cells import encode
from calab.errors import CalabError
from calab.geometry import cell_aspect, fit, terminal_size
from calab.renderers import DEFAULT_MODE, MODE_LABELS, MODES, REALTIME_MODES, get_renderer
from calab.sources import CameraInfo, CameraSource, list_cameras
from calab.terminal import Screen

VIDEO_EXTS = {".mp4", ".mkv", ".mov", ".webm", ".avi", ".m4v"}
ACCENT = "\x1b[38;2;255;95;210m"
DIM = "\x1b[38;2;130;138;150m"
BOLD = "\x1b[1m"
RESET = "\x1b[0m"


def move(index: int, key: str, n: int) -> int:
    if n <= 0:
        return 0
    if key in ("up", "k"):
        return (index - 1) % n
    if key in ("down", "j"):
        return (index + 1) % n
    return index


def clean_path(text: str) -> Path:
    """Caminho digitado, colado ou arrastado para o terminal (aspas, '\\ ', file://)."""
    text = text.strip()
    if text.startswith("file://"):
        return Path(unquote(urlparse(text).path))
    try:
        parts = shlex.split(text)
    except ValueError:
        parts = [text.strip("'\"")]
    if len(parts) == 1:
        text = parts[0]
    return Path(text).expanduser()


def visible_window(index: int, n: int, height: int) -> tuple[int, int]:
    """Faixa [início, fim) da lista que cabe em ``height`` linhas, sempre contendo ``index``."""
    height = max(1, height)
    if n <= height:
        return 0, n
    start = min(max(0, index - height // 2), n - height)
    return start, start + height


def find_videos(dirs: list[Path]) -> list[Path]:
    found: list[Path] = []
    for d in dirs:
        try:
            entries = sorted(Path(d).iterdir(), key=lambda p: p.name.lower())
        except OSError:
            continue
        found += [p for p in entries if p.is_file() and p.suffix.lower() in VIDEO_EXTS]
    return found


_ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def _width(line: str) -> int:
    return len(_ANSI.sub("", line))


def _center(lines: list[str], cols: int) -> list[str]:
    """Desloca um bloco de linhas para o centro horizontal, mantendo-as alinhadas entre si."""
    pad = " " * max(0, (cols - max((_width(l) for l in lines), default=0)) // 2)
    return [pad + l if l else l for l in lines]


def _header(cols: int, rows: int | None = None) -> list[str]:
    return [""] + _center(logo.lines(max(10, cols - 2), rows), cols) + [""]


def _draw_list(screen: Screen, title: str, options: list[tuple[str, str]], index: int, footer: str) -> int:
    """Desenha cabeçalho + lista; devolve a próxima linha livre (1-based)."""
    text, next_row = _compose_list(title, options, index, footer)
    screen.write(text)
    return next_row


def _compose_list(title: str, options: list[tuple[str, str]], index: int, footer: str,
                  extra: list[str] | None = None, middle: bool = True) -> tuple[str, int]:
    """Tela com logo + título + lista, centralizada. Devolve o texto e a próxima linha livre (1-based).

    ``middle`` centraliza também na vertical; a escolha de câmera desliga isso para sobrar espaço
    para a prévia embaixo.
    """
    cols, rows = terminal_size()
    header = _header(cols, rows)
    body = [f"{BOLD}{title}{RESET}", ""] + (extra or [])
    pad = max((len(label) for label, _ in options), default=0) + 3
    start, end = visible_window(index, len(options), rows - len(header) - len(body) - 3)
    if (start, end) != (0, len(options)):
        footer = f"{footer} · {index + 1}/{len(options)}"
    for i, (label, desc) in list(enumerate(options))[start:end]:
        text = label.ljust(pad) if desc else label
        if i == index:
            line = f"{ACCENT}› {BOLD}{text}{RESET}"
        else:
            line = f"  {text}"
        if desc:
            line += f"{DIM}{desc}{RESET}"
        body.append(line[: cols + 40])
    if footer:
        body += ["", f"{DIM}{footer}{RESET}"]
    lines = header + _center(body, cols)
    top = max(0, (rows - len(lines)) // 2) if middle else 0
    lines = [""] * top + lines
    return "\x1b[H\x1b[2J" + "\r\n".join(lines), len(lines) + 1


def select(screen: Screen, title: str, options: list[tuple[str, str]], index: int = 0) -> int | None:
    footer = "↑/↓ escolher · enter confirmar · esc voltar"
    drawn = None
    while True:
        if drawn != (index, terminal_size()):
            _draw_list(screen, title, options, index, footer)
            drawn = (index, terminal_size())
        key = screen.read_key(0.2)
        if key is None:
            continue
        if key == "enter":
            return index
        if key in ("esc", "q"):
            return None
        if key.isdigit() and 1 <= int(key) <= len(options):
            return int(key) - 1
        index = move(index, key, len(options))


def ask_text(screen: Screen, title: str, prompt: str) -> str | None:
    text = ""
    while True:
        line = f"{prompt}{ACCENT}{text}{RESET}█"
        screen.write(_compose_list(title, [], 0, "enter confirmar · esc voltar", extra=[line])[0])
        key = screen.read_key(1.0)
        if key is None:
            continue
        if key == "enter":
            return text.strip() or None
        if key == "esc":
            return None
        if key == "backspace":
            text = text[:-1]
        elif key == "space":
            text += " "
        elif len(key) == 1 and key.isprintable():
            text += key


CAMERA_TITLE = "Webcam · passo 1 de 3: escolha a câmera"
CAMERA_HINT = [f"{DIM}A imagem abaixo é só uma prévia para reconhecer cada câmera.{RESET}",
               f"{DIM}Depois você escolhe o modo e a câmera abre em tela cheia.{RESET}", ""]
CAMERA_FOOTER = "↑/↓ trocar de câmera · enter escolher esta e continuar · esc voltar"
PREVIEW_SHARE = 0.6  # fração da largura do terminal que a prévia pode ocupar


def preview_size(src_w: int, src_h: int, cols: int, avail: int, aspect: float) -> tuple[int, int]:
    """Tamanho da prévia (sem a moldura): cresce com o terminal, mas fica menor que a tela cheia."""
    return fit(src_w, src_h, max(1, int(cols * PREVIEW_SHARE)), max(1, avail - 2), aspect)


def preview_box(left: int, top: int, width: int, height: int, label: str) -> str:
    """Moldura em volta da prévia; ``left``/``top`` (base 0) são do canto, a imagem vai em +1/+1."""
    label = f" {label} "[: max(0, width - 2)]
    bar = "─" * max(0, width - 1 - len(label))
    out = [f"\x1b[{top + 1};{left + 1}H{DIM}╭─{ACCENT}{label}{DIM}{bar}╮"]
    for y in range(height):
        out.append(f"\x1b[{top + 2 + y};{left + 1}H│\x1b[{top + 2 + y};{left + width + 2}H│")
    out.append(f"\x1b[{top + height + 2};{left + 1}H╰{'─' * width}╯{RESET}")
    return "".join(out)


def pick_camera(screen: Screen, cams: list[CameraInfo], mirror: bool = True) -> int | None:
    """Lista as câmeras com pré-visualização ao vivo da selecionada; devolve o índice escolhido."""
    index, current, source, frames, size = 0, None, None, None, None
    renderer = get_renderer(DEFAULT_MODE)
    options = [(f"{c.name}", f"#{c.index} · {c.width}×{c.height}") for c in cams]
    try:
        while True:
            if current != index:
                if source is not None:
                    source.close()
                source, frames, current = None, None, index
                try:
                    source = CameraSource(cams[index].index, mirror=mirror)
                except CalabError:
                    source = None
            text, top = _compose_list(CAMERA_TITLE, options, index, CAMERA_FOOTER,
                                      extra=CAMERA_HINT, middle=False)
            cols, rows = terminal_size()
            avail = rows - top
            if source is not None and avail >= 6:
                pc, pr = preview_size(source.width, source.height, cols, avail, cell_aspect())
                if frames is None or size != (pc, pr):
                    frames, size = source.frames(*renderer.pixel_size(pc, pr)), (pc, pr)
                left = max(0, (cols - pc) // 2 - 1)
                cam = cams[index]
                text += preview_box(left, top, pc, pr, f"prévia · câmera #{cam.index}")
                try:
                    _, rgb = next(frames)
                    text += encode(renderer.render(rgb), left=left + 1, top=top + 1)
                except StopIteration:
                    frames = None
            elif source is None:
                msg = "não consegui abrir esta câmera"
                text += f"\x1b[{top + 1};{max(1, (cols - len(msg)) // 2 + 1)}H{DIM}{msg}{RESET}"
            screen.write(text)
            key = screen.read_key(0.01 if source is not None else 0.5)
            if key == "enter":
                return cams[index].index
            if key in ("esc", "q"):
                return None
            if key:
                index = move(index, key, len(cams))
    finally:
        if source is not None:
            source.close()


@dataclass
class Choice:
    action: str  # "play" | "cam" | "export" | "quit"
    path: Path | None = None
    camera: int | None = None
    mode: str = DEFAULT_MODE
    color: bool = True
    motion: bool = False
    loop: bool = False


def _choose_mode(screen: Screen, live: bool) -> str | None:
    options = []
    for m in MODES:
        kind = "tempo real" if m in REALTIME_MODES else ("ao vivo, reduz a grade se precisar" if live
                                                          else "alta qualidade · pode pré-processar")
        options.append((m, f"{MODE_LABELS[m]} — {kind}"))
    i = select(screen, "Modo de renderização", options, MODES.index(DEFAULT_MODE))
    return None if i is None else MODES[i]


def _choose_options(screen: Screen, choice: Choice) -> Choice | None:
    index = 0
    while True:
        yes = lambda b: "sim" if b else "não"  # noqa: E731
        options = [
            ("▶ Começar", f"modo {choice.mode}"),
            (f"Cor: {yes(choice.color)}", "texto colorido ou monocromático"),
            (f"Movimento: {yes(choice.motion)}", "destaca em vermelho o que se mexe"),
        ]
        i = select(screen, "Opções", options, index)
        if i is None:
            return None
        if i == 0:
            return choice
        if i == 1:
            choice.color = not choice.color
        if i == 2:
            choice.motion = not choice.motion
        index = i


def _choose_video(screen: Screen) -> Path | None:
    home = Path.home()
    videos = find_videos([Path.cwd(), home / "Videos", home / "Vídeos"])
    options = [(p.name, str(p.parent)) for p in videos]
    options.append(("Vídeo de exemplo", "SampleVideo.mp4 (5 s, com áudio)"))
    options.append(("Digitar caminho…", ""))
    i = select(screen, "Qual vídeo?", options)
    if i is None:
        return None
    if i < len(videos):
        return videos[i]
    if i == len(videos):
        return assets_path("SampleVideo.mp4")
    text = ask_text(screen, "Caminho do vídeo (pode arrastar o arquivo para cá)", "› ")
    return clean_path(text) if text else None


def _flow(screen: Screen) -> Choice:
    main_options = [
        ("Tocar vídeo", "arquivo com áudio"),
        ("Webcam", "escolhe a câmera (com prévia) e mostra ao vivo"),
        ("Demo", "vídeo de exemplo em loop — m troca o modo"),
        ("Exportar MP4", "grava o vídeo renderizado, com áudio"),
        ("Sair", ""),
    ]
    while True:
        i = select(screen, "O que vamos ver?", main_options)
        if i is None or i == 4:
            return Choice("quit")
        if i == 2:
            return Choice("play", path=assets_path("SampleVideo.mp4"), loop=True)
        if i in (0, 3):
            path = _choose_video(screen)
            if path is None:
                continue
            mode = _choose_mode(screen, live=False)
            if mode is None:
                continue
            choice = _choose_options(screen, Choice("play" if i == 0 else "export", path=path, mode=mode))
            if choice:
                return choice
            continue
        if i == 1:
            _draw_list(screen, "Procurando câmeras…", [], 0, "")
            cams = list_cameras()
            if not cams:
                select(screen, "Nenhuma câmera encontrada", [("Voltar", "")])
                continue
            index = pick_camera(screen, cams)
            if index is None:
                continue
            mode = _choose_mode(screen, live=True)
            if mode is None:
                continue
            choice = _choose_options(screen, Choice("cam", camera=index, mode=mode))
            if choice:
                return choice


def show_error(message: str) -> None:
    with Screen() as screen:
        select(screen, f"\x1b[38;2;255;110;110merro:{RESET}{BOLD} {message}", [("Voltar ao menu", "")])


def next_choice() -> Choice:
    with Screen() as screen:
        return _flow(screen)
