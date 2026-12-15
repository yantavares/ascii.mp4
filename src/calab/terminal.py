"""Controle do terminal: tela alternativa, leitura de teclas sem eco e escrita sem flicker."""

from __future__ import annotations

import os
import select
import signal
import termios
import threading
import tty
from collections import deque

ENTER_ALT = "\x1b[?1049h"
LEAVE_ALT = "\x1b[?1049l"
HIDE_CURSOR = "\x1b[?25l"
NO_WRAP = "\x1b[?7l"  # linha que passe da largura não rola a tela
WRAP = "\x1b[?7h"
SHOW_CURSOR = "\x1b[?25h"
SYNC_BEGIN = "\x1b[?2026h"
SYNC_END = "\x1b[?2026l"
CLEAR = "\x1b[0m\x1b[2J\x1b[H"

_CSI_KEYS = {"A": "up", "B": "down", "C": "right", "D": "left", "H": "home", "F": "end"}


def parse_keys(data: bytes) -> list[str]:
    """Traduz bytes lidos do terminal em nomes de teclas."""
    text = data.decode("utf-8", errors="ignore")
    keys: list[str] = []
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == "\x1b":
            if i + 2 < len(text) and text[i + 1] in "[O":
                j = i + 2
                while j < len(text) and not text[j].isalpha() and text[j] != "~":
                    j += 1
                final = text[j] if j < len(text) else ""
                keys.append(_CSI_KEYS.get(final, "unknown"))
                i = j + 1
                continue
            keys.append("esc")
        elif ch == " ":
            keys.append("space")
        elif ch in "\r\n":
            keys.append("enter")
        elif ch in "\x7f\x08":
            keys.append("backspace")
        elif ch == "\x03":
            keys.append("ctrl-c")
        else:
            keys.append(ch)
        i += 1
    return keys


class Screen:
    """Context manager que prepara o terminal para animação e o restaura sempre ao sair."""

    def __init__(self, fd_in: int = 0, fd_out: int = 1):
        self.fd_in, self.fd_out = fd_in, fd_out
        self._saved: list | None = None
        self._keys: deque[str] = deque()
        self._old_sigterm = None

    def __enter__(self) -> Screen:
        if os.isatty(self.fd_in):
            self._saved = termios.tcgetattr(self.fd_in)
            tty.setcbreak(self.fd_in)
        self._raw_write(ENTER_ALT + HIDE_CURSOR + NO_WRAP + CLEAR)
        if threading.current_thread() is threading.main_thread():
            self._old_sigterm = signal.signal(signal.SIGTERM, self._on_sigterm)
        return self

    def __exit__(self, *exc) -> None:
        self.restore()

    @staticmethod
    def _on_sigterm(signum, frame):
        raise SystemExit(143)

    def restore(self) -> None:
        try:
            self._raw_write("\x18" + SYNC_END + "\x1b[0m" + WRAP + SHOW_CURSOR + LEAVE_ALT)
        finally:
            if self._saved is not None:
                termios.tcsetattr(self.fd_in, termios.TCSADRAIN, self._saved)
                self._saved = None
            if self._old_sigterm is not None:
                signal.signal(signal.SIGTERM, self._old_sigterm)
                self._old_sigterm = None

    def _raw_write(self, s: str) -> None:
        data = memoryview(s.encode("utf-8"))
        while data:
            try:
                n = os.write(self.fd_out, data)
            except BlockingIOError:
                select.select([], [self.fd_out], [], 0.05)
                continue
            data = data[n:]

    def write(self, s: str) -> None:
        """Escreve um quadro inteiro de uma vez, dentro de synchronized output."""
        self._raw_write(SYNC_BEGIN + s + SYNC_END)

    def clear(self) -> None:
        self._raw_write(CLEAR)

    def read_key(self, timeout: float) -> str | None:
        """Próxima tecla, esperando no máximo ``timeout`` segundos; None se nada chegar."""
        if not self._keys:
            ready, _, _ = select.select([self.fd_in], [], [], max(0.0, timeout))
            if ready:
                try:
                    data = os.read(self.fd_in, 1024)
                except OSError:
                    data = b""
                self._keys.extend(parse_keys(data))
        if self._keys:
            key = self._keys.popleft()
            if key == "ctrl-c":
                raise KeyboardInterrupt
            return key
        return None
