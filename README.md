ℹ️ English version: [README_EN](README_EN.md)

# calab

Vídeo e webcam como arte de texto, direto no terminal, **com áudio**.

![demo](docs/demo.gif)

Reescrita do [calabreso.txt](https://github.com/yantavares/ascii.mp4/tree/main) (branch `main`): uma ferramenta só no
lugar das várias versões antigas, instalação em um comando, sem compilar nada.

## Instalação

```bash
curl -LsSf https://raw.githubusercontent.com/yantavares/ascii.mp4/calab/install.sh | sh
```

Ou, com o [uv](https://docs.astral.sh/uv/) já instalado:

```bash
uv tool install git+https://github.com/yantavares/ascii.mp4@calab
```

De um clone local: `CALAB_SOURCE=. ./install.sh` (ou `uv tool install .`).

Não precisa de OpenCV, FFmpeg, compilador nem pacotes do sistema: tudo vem pronto
(o FFmpeg está embutido). O `uv` baixa um Python compatível (3.12–3.14) se precisar.

## Uso

```bash
calab            # menu interativo (setas + enter)
calab demo       # vídeo de exemplo em loop — aperte m para trocar o modo
```

| comando | o que faz |
|---|---|
| `calab play video.mp4` | toca o vídeo com áudio sincronizado |
| `calab cams` | encontra as câmeras e mostra cada uma ao vivo para você escolher |
| `calab cam [--device N]` | webcam ao vivo |
| `calab render video.mp4` | pré-processa em alta qualidade (`hq`) e toca |
| `calab export video.mp4 [-o saida.mp4]` | grava o vídeo renderizado em MP4, com o áudio original |

Opções: `--mode {ascii,color,blocks,braille,hq}` · `--mono` · `--motion` (destaca o que se
mexe) · `--no-audio` · `--width N` · `--font arquivo.ttf` · `--loop` (play) · `--no-mirror` (câmera).

### Modos

| modo | como fica | tempo real |
|---|---|---|
| `blocks` *(padrão)* | meio-blocos `▀` coloridos, 2 pixels por caractere: o mais fiel | sim |
| `braille` | pontos braille 2×4, a maior resolução | sim |
| `color` | ASCII clássico colorido | sim |
| `ascii` | ASCII clássico sem cor | sim |
| `hq` | cada trecho vira o caractere da fonte cujo desenho mais se parece com ele | depende |

O `hq` é a evolução do motor original. Antes de tocar, o calab mede se ele aguenta o FPS do
vídeo no tamanho do seu terminal; se não aguentar, **pré-processa** (com barra de progresso)
e toca em seguida. O resultado fica em cache (`~/.cache/calab`), então a segunda vez é imediata.
Na webcam, o `hq` reduz a grade até manter a imagem fluida.

### Teclas durante a reprodução

`espaço` pausa · `←/→` volta/avança 5 s · `m` troca o modo · `c` cor · `d` destaque de movimento ·
`h` esconde a barra · `q` sai

### Dicas

- **Fonte menor no terminal = mais resolução.** `Ctrl -` em quase todos os terminais.
- Terminais com cor 24-bit e *synchronized output* (kitty, WezTerm, Ghostty, Alacritty, GNOME
  Terminal recente, Windows Terminal) dão o melhor resultado.
- Se a imagem parecer esticada, ajuste a proporção da célula: `CALAB_CELL_ASPECT=0.45 calab ...`.

## Desenvolvimento

```bash
uv run calab demo
uv run pytest
```

## Licença

MIT
