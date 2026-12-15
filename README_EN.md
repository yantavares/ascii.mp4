ℹ️ Versão em Português: [README](README.md)

```
             ▝   ▝                ▄
 ▄▖  ▄▖  ▄▖ ▗▄  ▗▄      ▗▄▄ ▗▄▖  ▗▜
▝ ▐ ▐ ▝ ▐▘▝  ▐   ▐      ▐▐▐ ▐▘▜  ▛▐
▗▀▜  ▀▚ ▐    ▐   ▐      ▐▐▐ ▐ ▐ ▐▄▟▖
▝▄▜ ▝▄▞ ▝▙▞ ▗▟▄ ▗▟▄  ▐  ▐▐▐ ▐▙▛   ▐
                            ▐
                            ▝
```

> [!NOTE]
> This branch holds **calab**, the new version of calabreso.txt. The original C++ version with a Makefile is still on the [`main`](https://github.com/yantavares/ascii.mp4/tree/main) branch.

**Thank you for your support 🌠**

---

calab is a terminal program that turns video into text art. It plays the result in your terminal with the original audio in sync. You can use it to:

1. Play a video file in the terminal, with sound.
2. Show your webcam live in the terminal.
3. Save the text-art version of a video as a new `.mp4` file, with the original audio.

**Example** (takes a few seconds to load):
![Example](docs/demo.gif)

---

## Requirements

- Linux. calab was built and tested on Linux.
- [uv](https://docs.astral.sh/uv/), the Python package manager. The install script below installs it for you if it is missing.

You do not need to install Python, OpenCV, FFmpeg or a compiler yourself. uv downloads a compatible Python (3.12 to 3.14) when your system has none, and every other dependency ships prebuilt, FFmpeg included.

> [!TIP]
> We recommend the [kitty](https://sw.kovidgoyal.net/kitty/) terminal. It draws the screen on the GPU and supports 24-bit color, so video plays more smoothly and with accurate colors.

---

## Installation

Install with one command:

```bash
curl -LsSf https://raw.githubusercontent.com/yantavares/ascii.mp4/calab/install.sh | sh
```

If you already have uv, this does the same thing:

```bash
uv tool install git+https://github.com/yantavares/ascii.mp4@calab
```

To install from a local clone instead:

```bash
git clone -b calab https://github.com/yantavares/ascii.mp4.git
cd ascii.mp4
uv tool install .
```

> [!WARNING]
> If your shell says `calab: command not found` after installing, the folder `~/.local/bin` is not on your `PATH`. Run `uv tool update-shell` and open a new terminal.

---

## How to use

The quickest way to see calab working is the demo. It plays a bundled sample video on a loop:

```bash
calab demo
```

To choose everything from a menu, run `calab` with no arguments. Use the arrow keys to move and enter to confirm:

```bash
calab
```

### Commands

| Command | What it does |
|---|---|
| `calab` | Opens the menu. |
| `calab demo` | Plays the bundled sample video on a loop. |
| `calab play video.mp4` | Plays a video file with its audio. Add `--loop` to repeat it. |
| `calab cams` | Lists your cameras with a small live preview of each, so you can pick one. |
| `calab cam` | Opens the default webcam right away. Use `--device N` to pick camera number N. |
| `calab render video.mp4` | Prepares the video in `hq` mode ahead of time, then plays it. |
| `calab export video.mp4` | Saves the text-art video as an `.mp4` file, with the audio. |

These options work with every command:

| Option | Effect |
|---|---|
| `--mode MODE` | Picks the render mode. See the next section. |
| `--mono` | Renders without color. |
| `--motion` | Paints the parts of the picture that are moving in red. |
| `--no-audio` | Plays without sound. |
| `--width N` | Limits the picture to N columns. |
| `--font file.ttf` | Changes the font used by `hq` mode and by `export`. |

> [!TIP]
> The webcam picture is mirrored by default, like a selfie camera. Add `--no-mirror` to `calab cam` or `calab cams` to turn that off.

### Modes

| Mode | What it looks like | Plays live? |
|---|---|---|
| `ascii` (default) | Plain ASCII characters, like the original version. | Yes |
| `color` | ASCII characters, each one in the color of that part of the picture. | Yes |
| `blocks` | Colored `▀` half blocks, two pixels per character. Has the most accurate colors. | Yes |
| `braille` | Braille dots, eight per character. Has the most detail. | Yes |
| `hq` | For each part of the picture, picks the character whose shape matches it best, so edges become `/`, `\`, `-`, `_` and so on. This is the closest to the original version's engine. | Depends on terminal size |

> [!NOTE]
> `hq` is the best-looking mode and also the slowest. Before playing a video in `hq`, calab measures how fast it can render at your terminal size. If it can't keep up, calab prepares the whole video first, shows a progress bar, and then plays it. The prepared video is saved in `~/.cache/calab`, so the next time it starts immediately. On the webcam there is nothing to prepare ahead of time, so `hq` shrinks the picture until it plays smoothly instead.

### Keys while playing

| Key | Action |
|---|---|
| `space` | Pause or resume. |
| `←` / `→` | Go back or forward 5 seconds (video files only). |
| `m` | Switch to the next mode. |
| `c` | Turn color on or off. |
| `d` | Turn the motion highlight on or off. |
| `h` | Hide or show the status bar. |
| `q` | Quit. |

### Outputs

- `calab play`, `calab demo` and `calab cam` only show the video in the terminal. They don't write any files.
- `calab export` writes a new file next to the original, named `<name>_calab.mp4`. Use `-o` to choose a different path. The original video is never changed.

---

## Tips

> [!TIP]
> More characters on screen means more detail. Make the terminal window big and the font small: `Ctrl` + `-` shrinks the font in most terminals.

> [!TIP]
> Use a terminal with 24-bit color for the colored modes, such as kitty, WezTerm, Ghostty, Alacritty or GNOME Terminal.

> [!TIP]
> If the picture looks stretched or squashed, set the character aspect ratio yourself, for example `CALAB_CELL_ASPECT=0.45 calab demo`. Smaller values make the picture flatter and larger values make it taller. Without this variable, calab reads the character size from your terminal, or uses 0.5 if the terminal doesn't report it.

---

## Development

```bash
uv run calab demo
uv run pytest
```

---

## License

This project is licensed under the MIT License.

---

## Contributions

Contributions are very welcome! Open an issue or send a pull request with any improvements or suggestions. 😄
