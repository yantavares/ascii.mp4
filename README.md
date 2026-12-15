ℹ️ English Version: [README_EN](README_EN.md)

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

**Esta é a nova versão do calabreso.txt. A versão original (C++ com Makefile) continua na branch [`main`](https://github.com/yantavares/ascii.mp4/tree/main).**

**Obrigado pelo suporte 🌠**

---

O calab transforma vídeos e a webcam em arte de texto e mostra o resultado direto no terminal, com o áudio sincronizado. Dá para usar de três jeitos:

1. Tocar um vídeo no terminal, com som.
2. Ver a webcam ao vivo.
3. Salvar o vídeo renderizado como `.mp4`, com o áudio original.

**Exemplo** (leva alguns segundos para carregar):
![Exemplo](docs/demo.gif)

---

## Requisitos

Você só precisa do [uv](https://docs.astral.sh/uv/), e o script de instalação baixa ele se ainda não estiver aí. Não é preciso instalar OpenCV, FFmpeg nem compilador: as dependências vêm prontas e o FFmpeg já vem embutido.

O calab roda com Python 3.12 a 3.14. Se a sua máquina não tiver nenhum desses, o uv baixa um sozinho. Ele foi feito e testado no Linux.

---

## Instalação

Em um comando:

```bash
curl -LsSf https://raw.githubusercontent.com/yantavares/ascii.mp4/calab/install.sh | sh
```

Se você já tem o uv:

```bash
uv tool install git+https://github.com/yantavares/ascii.mp4@calab
```

Para instalar a partir do código:

```bash
git clone -b calab https://github.com/yantavares/ascii.mp4.git
cd ascii.mp4
uv tool install .
```

---

## Como usar

Rode `calab` sem nada para abrir o menu. As setas escolhem e o enter confirma.

```bash
calab
```

Para ver funcionando sem escolher nada, rode a demo. Ela toca o vídeo de exemplo em loop, e a tecla `m` troca o modo:

```bash
calab demo
```

### Comandos

| comando | o que faz |
|---|---|
| `calab` | abre o menu |
| `calab demo` | toca o vídeo de exemplo em loop |
| `calab play video.mp4` | toca um vídeo com áudio |
| `calab cams` | procura as câmeras e mostra cada uma ao vivo para você escolher |
| `calab cam` | abre a webcam direto (`--device N` escolhe qual) |
| `calab render video.mp4` | pré-processa o vídeo no modo `hq` e depois toca |
| `calab export video.mp4` | salva o vídeo renderizado em `.mp4`, com o áudio |

Opções que valem para todos os comandos:

- `--mode` escolhe o modo (veja abaixo).
- `--mono` tira a cor.
- `--motion` pinta de vermelho o que está se mexendo.
- `--no-audio` toca sem som.
- `--width N` limita a largura em colunas.
- `--font arquivo.ttf` troca a fonte usada pelo modo `hq` e pela exportação.

### Modos

| modo | como fica | tempo real |
|---|---|---|
| `ascii` (padrão) | ASCII sem cor, como na versão original | sim |
| `blocks` | meio-blocos `▀` coloridos, com dois pixels por caractere. É o mais fiel às cores. | sim |
| `braille` | pontos braille, oito por caractere. É o de maior resolução. | sim |
| `color` | ASCII colorido | sim |
| `hq` | compara cada pedaço da imagem com os caracteres da fonte e escolhe o mais parecido, como fazia o motor da versão original | depende |

O `hq` é o mais bonito, só que nem sempre consegue acompanhar o vídeo. Antes de tocar, o calab mede a velocidade dele no tamanho atual do terminal. Se ficar lento, ele pré-processa o vídeo com uma barra de progresso e toca logo depois. O resultado fica guardado em `~/.cache/calab`, então da segunda vez o vídeo começa na hora. Na webcam, o `hq` diminui a imagem até ela ficar fluida.

### Teclas durante o vídeo

- `espaço` pausa
- `←` e `→` voltam e avançam 5 segundos
- `m` troca o modo
- `c` liga e desliga a cor
- `d` liga e desliga o destaque de movimento
- `h` esconde a barra de baixo
- `q` sai

### Saídas

- `calab play`, `calab demo` e `calab cam` mostram o vídeo no terminal.
- `calab export` salva o arquivo ao lado do vídeo original, com o nome `<nome>_calab.mp4`. Use `-o` para escolher outro nome.

---

## Dicas

- Quanto menor a fonte do terminal, mais detalhe aparece. `Ctrl -` diminui a fonte na maioria dos terminais.
- Deixe a janela do terminal grande.
- Terminais com cor de 24 bits ficam melhores, como kitty, WezTerm, Ghostty, Alacritty e GNOME Terminal.
- Se a imagem parecer esticada ou achatada, ajuste a proporção: `CALAB_CELL_ASPECT=0.45 calab demo`.

---

## Desenvolvimento

```bash
uv run calab demo
uv run pytest
```

---

## Licença

Esse projeto está sob a licença MIT.

---

## Contribuições

Contribuições são super bem-vindas! Abra uma issue ou envie um pull request para qualquer melhoria ou sugestão. 😄
