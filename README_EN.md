ℹ️ Versão em português: [README](README.md)

# calab

Video and webcam as text art, right in your terminal, **with audio**.

![demo](docs/demo.gif)

A rewrite of [calabreso.txt](https://github.com/yantavares/ascii.mp4/tree/main) (`main` branch): one tool instead of the
old scattered versions, one-command install, nothing to compile.

## Install

```bash
curl -LsSf https://raw.githubusercontent.com/yantavares/ascii.mp4/calab/install.sh | sh
```

Or, with [uv](https://docs.astral.sh/uv/) already installed:

```bash
uv tool install git+https://github.com/yantavares/ascii.mp4@calab
```

From a local clone: `CALAB_SOURCE=. ./install.sh` (or `uv tool install .`).

No OpenCV, FFmpeg, compiler or system packages needed: everything ships prebuilt (FFmpeg is
bundled). `uv` fetches a compatible Python (3.12–3.14) if needed.

## Usage

```bash
calab            # interactive menu (arrows + enter)
calab demo       # sample video on loop — press m to switch modes
```

| command | what it does |
|---|---|
| `calab play video.mp4` | plays the video with synced audio |
| `calab cams` | finds your cameras and previews each one live so you can pick |
| `calab cam [--device N]` | live webcam |
| `calab render video.mp4` | pre-renders in high quality (`hq`) and plays |
| `calab export video.mp4 [-o out.mp4]` | writes the rendered video to MP4, with the original audio |

Options: `--mode {ascii,color,blocks,braille,hq}` · `--mono` · `--motion` (highlights movement) ·
`--no-audio` · `--width N` · `--font file.ttf` · `--loop` (play) · `--no-mirror` (camera).

### Modes

| mode | looks like | real time |
|---|---|---|
| `blocks` *(default)* | colored `▀` half blocks, 2 pixels per character: most faithful | yes |
| `braille` | 2×4 braille dots, highest resolution | yes |
| `color` | classic colored ASCII | yes |
| `ascii` | classic monochrome ASCII | yes |
| `hq` | each cell becomes the font glyph whose shape best matches it | depends |

`hq` is the evolution of the original engine. Before playing, calab measures whether it can keep
up with the video's frame rate at your terminal size; if not, it **pre-renders** (with a progress
bar) and then plays. Results are cached (`~/.cache/calab`), so the second time is instant. On the
webcam, `hq` shrinks the grid until the picture stays smooth.

### Keys while playing

`space` pause · `←/→` seek 5 s · `m` switch mode · `c` color · `d` motion highlight ·
`h` hide the status bar · `q` quit

### Tips

- **Smaller terminal font = more resolution.** `Ctrl -` in most terminals.
- Terminals with 24-bit color and synchronized output (kitty, WezTerm, Ghostty, Alacritty, recent
  GNOME Terminal, Windows Terminal) look best.
- If the picture looks stretched, tune the cell aspect: `CALAB_CELL_ASPECT=0.45 calab ...`.

## Development

```bash
uv run calab demo
uv run pytest
```

## License

MIT
