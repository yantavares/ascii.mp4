ℹ️ Versão em Português: [README](README.md)

# calab

```
             ▝   ▝                ▄
 ▄▖  ▄▖  ▄▖ ▗▄  ▗▄      ▗▄▄ ▗▄▖  ▗▜
▝ ▐ ▐ ▝ ▐▘▝  ▐   ▐      ▐▐▐ ▐▘▜  ▛▐
▗▀▜  ▀▚ ▐    ▐   ▐      ▐▐▐ ▐ ▐ ▐▄▟▖
▝▄▜ ▝▄▞ ▝▙▞ ▗▟▄ ▗▟▄  ▐  ▐▐▐ ▐▙▛   ▐
                            ▐
                            ▝
```

**This is the new version of calabreso.txt. The original version (C++ with a Makefile) is still on the [`main`](https://github.com/yantavares/ascii.mp4/tree/main) branch.**

**Thank you for your support 🌠**

---

calab turns videos and your webcam into text art and shows it right in the terminal, with the audio in sync. You can use it in three ways:

1. Play a video in the terminal, with sound.
2. Watch your webcam live.
3. Save the rendered video as an `.mp4`, with the original audio.

**Example** (takes a few seconds to load):
![Example](docs/demo.gif)

---

## Requirements

All you need is [uv](https://docs.astral.sh/uv/), and the install script downloads it if you don't have it yet. You don't need to install OpenCV, FFmpeg or a compiler: the dependencies come prebuilt and FFmpeg is bundled.

calab runs on Python 3.12 to 3.14. If your machine has none of those, uv downloads one for you. It was built and tested on Linux.

---

## Installation

In one command:

```bash
curl -LsSf https://raw.githubusercontent.com/yantavares/ascii.mp4/calab/install.sh | sh
```

If you already have uv:

```bash
uv tool install git+https://github.com/yantavares/ascii.mp4@calab
```

To install from source:

```bash
git clone -b calab https://github.com/yantavares/ascii.mp4.git
cd ascii.mp4
uv tool install .
```

---

## How to use

Run `calab` with no arguments to open the menu. Arrow keys pick an option and enter confirms it.

```bash
calab
```

To see it working without picking anything, run the demo. It plays the sample video on a loop, and the `m` key switches the mode:

```bash
calab demo
```

### Commands

| command | what it does |
|---|---|
| `calab` | opens the menu |
| `calab demo` | plays the sample video on a loop |
| `calab play video.mp4` | plays a video with audio |
| `calab cams` | finds your cameras and shows each one live so you can pick |
| `calab cam` | opens the webcam right away (`--device N` picks which one) |
| `calab render video.mp4` | pre-renders the video in `hq` mode, then plays it |
| `calab export video.mp4` | saves the rendered video as `.mp4`, with the audio |

Options that work with every command:

- `--mode` picks the mode (see below).
- `--mono` turns color off.
- `--motion` paints whatever is moving in red.
- `--no-audio` plays without sound.
- `--width N` caps the width in columns.
- `--font file.ttf` changes the font used by `hq` mode and by export.

### Modes

| mode | what it looks like | real time |
|---|---|---|
| `ascii` (default) | plain ASCII, like the original version | yes |
| `blocks` | colored `▀` half blocks, two pixels per character. The most faithful colors. | yes |
| `braille` | braille dots, eight per character. The highest resolution. | yes |
| `color` | colored ASCII | yes |
| `hq` | compares each piece of the picture with the font's characters and picks the closest one, like the original version's engine did | depends |

`hq` looks the best, but it can't always keep up with the video. Before playing, calab measures its speed at your current terminal size. If it's too slow, calab pre-renders the video with a progress bar and plays it right after. The result is saved in `~/.cache/calab`, so the second time the video starts right away. On the webcam, `hq` shrinks the picture until it plays smoothly.

### Keys while playing

- `space` pauses
- `←` and `→` go back and forward 5 seconds
- `m` switches the mode
- `c` turns color on and off
- `d` turns the motion highlight on and off
- `h` hides the bottom bar
- `q` quits

### Outputs

- `calab play`, `calab demo` and `calab cam` show the video in the terminal.
- `calab export` saves the file next to the original video, named `<name>_calab.mp4`. Use `-o` to pick another name.

---

## Tips

- The smaller your terminal font, the more detail you get. `Ctrl -` shrinks the font in most terminals.
- Make the terminal window big.
- Terminals with 24-bit color look best, such as kitty, WezTerm, Ghostty, Alacritty and GNOME Terminal.
- If the picture looks stretched or squashed, adjust the aspect ratio: `CALAB_CELL_ASPECT=0.45 calab demo`.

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
