import os
import select
import termios

import pytest

from calab.terminal import Screen, parse_keys


def test_parse_keys():
    assert parse_keys(b"\x1b[Cq \r\x1b") == ["right", "q", "space", "enter", "esc"]


def test_parse_more_keys():
    assert parse_keys(b"\x1b[A\x1b[B\x1b[D\x7f\n") == ["up", "down", "left", "backspace", "enter"]
    assert parse_keys(b"\x1bOA") == ["up"]  # modo de aplicação do cursor
    assert parse_keys("ç".encode()) == ["ç"]


def drain(fd: int) -> bytes:
    """Lê tudo o que o pty tiver (ele pode entregar a saída em vários pedaços)."""
    out = b""
    while select.select([fd], [], [], 0.1)[0]:
        chunk = os.read(fd, 65536)
        if not chunk:
            break
        out += chunk
    return out


@pytest.fixture
def pty_pair():
    master, slave = os.openpty()
    yield master, slave
    os.close(master)
    os.close(slave)


def test_screen_restores_on_exception(pty_pair):
    master, slave = pty_pair
    before = termios.tcgetattr(slave)
    with pytest.raises(RuntimeError):
        with Screen(fd_in=slave, fd_out=slave):
            assert termios.tcgetattr(slave) != before
            raise RuntimeError
    assert termios.tcgetattr(slave) == before
    out = drain(master)
    assert b"\x1b[?1049h" in out and b"\x1b[?1049l" in out and b"\x1b[?25h" in out


def test_screen_write_is_synchronized(pty_pair):
    master, slave = pty_pair
    with Screen(fd_in=slave, fd_out=slave) as screen:
        screen.write("oi")
    out = drain(master)
    assert b"\x1b[?2026hoi\x1b[?2026l" in out


def test_read_key_timeout_and_input(pty_pair):
    master, slave = pty_pair
    with Screen(fd_in=slave, fd_out=slave) as screen:
        assert screen.read_key(0.01) is None
        os.write(master, b"\x1b[D")
        assert screen.read_key(0.5) == "left"


def test_restore_cancels_partial_sequence_and_sync(pty_pair):
    master, slave = pty_pair
    with Screen(fd_in=slave, fd_out=slave):
        pass
    out = drain(master)
    # CAN (0x18) aborta uma sequência cortada no meio; depois encerra o synchronized output
    assert b"\x18\x1b[?2026l" in out


def test_autowrap_disabled_while_active(pty_pair):
    master, slave = pty_pair
    with Screen(fd_in=slave, fd_out=slave):
        pass
    out = drain(master)
    assert b"\x1b[?7l" in out and out.rindex(b"\x1b[?7h") > out.index(b"\x1b[?7l")
