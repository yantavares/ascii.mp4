>[!IMPORTANT]
>English Version: [README_EN](README_EN.md)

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
> Esta branch tem o **calab**, a nova versão do calabreso.txt. A versão original, em C++ com Makefile, continua na branch [`main`](https://github.com/yantavares/ascii.mp4/tree/main).

**Obrigado pelo suporte 🌠**

---

O calab é um programa de terminal que transforma vídeo em arte de texto. Ele mostra o resultado no próprio terminal, com o áudio original sincronizado. Dá para usar de três jeitos:

1. Tocar um arquivo de vídeo no terminal, com som.
2. Ver a webcam ao vivo no terminal.
3. Salvar a versão em texto de um vídeo como um novo `.mp4`, com o áudio original.

**Exemplo** (leva alguns segundos para carregar:

![Exemplo](docs/demo.gif)

---

## Requisitos

- Linux. O calab foi feito e testado no Linux.
- [uv](https://docs.astral.sh/uv/), o gerenciador de pacotes Python. O script de instalação abaixo instala ele se ainda não estiver aí.

> [!TIP]
> Recomendamos usar o [kitty](https://sw.kovidgoyal.net/kitty/) como terminal. Ele desenha a tela pela placa de vídeo e tem cor de 24 bits, então o vídeo roda mais liso e com as cores certas.

---

## Instalação

Em um comando:

```bash
curl -LsSf https://raw.githubusercontent.com/yantavares/ascii.mp4/calab/install.sh | sh
```

Se você já tem o uv, este comando faz a mesma coisa:

```bash
uv tool install git+https://github.com/yantavares/ascii.mp4@calab
```

Para instalar a partir de um clone local:

```bash
git clone -b calab https://github.com/yantavares/ascii.mp4.git
cd ascii.mp4
uv tool install .
```

> [!WARNING]
> Se depois de instalar o terminal disser `calab: command not found`, a pasta `~/.local/bin` não está no seu `PATH`. Rode `uv tool update-shell` e abra um terminal novo.

---

## Como usar

O jeito mais rápido de ver funcionando é a demo. Ela toca um vídeo de exemplo em loop:

```bash
calab demo
```

Para escolher tudo por um menu, rode `calab` sem nada. As setas escolhem e o enter confirma:

```bash
calab
```

### Comandos

| Comando | O que faz |
|---|---|
| `calab` | Abre o menu. |
| `calab demo` | Toca o vídeo de exemplo em loop. |
| `calab play video.mp4` | Toca um arquivo de vídeo com o áudio. Use `--loop` para repetir. |
| `calab cams` | Lista as câmeras com uma pequena prévia ao vivo de cada uma, para você escolher. |
| `calab cam` | Abre a webcam padrão direto. Use `--device N` para escolher a câmera N. |
| `calab render video.mp4` | Prepara o vídeo no modo `hq` antes e depois toca. |
| `calab export video.mp4` | Salva o vídeo em texto como `.mp4`, com o áudio. |

Opções que valem para todos os comandos:

| Opção | Efeito |
|---|---|
| `--mode MODO` | Escolhe o modo de renderização. Veja a próxima seção. |
| `--mono` | Renderiza sem cor. |
| `--motion` | Pinta de vermelho o que está se mexendo. |
| `--no-audio` | Toca sem som. |
| `--width N` | Limita a imagem a N colunas. |
| `--font arquivo.ttf` | Troca a fonte usada pelo modo `hq` e pelo `export`. |

> [!TIP]
> A imagem da webcam vem espelhada, como câmera de selfie. Use `--no-mirror` no `calab cam` ou no `calab cams` para desligar.

### Modos

| Modo | Como fica | Roda ao vivo? |
|---|---|---|
| `ascii` (padrão) | Caracteres ASCII sem cor, como na versão original. | Sim |
| `color` | Caracteres ASCII, cada um com a cor daquele pedaço da imagem. | Sim |
| `blocks` | Meio-blocos `▀` coloridos, dois pixels por caractere. É o mais fiel às cores. | Sim |
| `braille` | Pontos braille, oito por caractere. É o com mais detalhe. | Sim |
| `hq` | Para cada pedaço da imagem, escolhe o caractere cujo desenho mais se parece com ele, então as bordas viram `/`, `\`, `-`, `_` e assim por diante. É o mais próximo do motor da versão original. | Depende do tamanho do terminal |

> [!NOTE]
> O `hq` é o modo mais bonito e também o mais lento. Antes de tocar um vídeo em `hq`, o calab mede a velocidade dele no tamanho atual do terminal. Se não der para acompanhar o vídeo, ele prepara o vídeo inteiro antes, com uma barra de progresso, e toca logo depois. O resultado fica guardado em `~/.cache/calab`, então da próxima vez começa na hora. Na webcam não dá para preparar antes, então o `hq` diminui a imagem até ela ficar fluida.

### Teclas durante o vídeo

| Tecla | Ação |
|---|---|
| `espaço` | Pausa ou continua. |
| `←` / `→` | Volta ou avança 5 segundos (só em arquivos de vídeo). |
| `m` | Troca para o próximo modo. |
| `c` | Liga ou desliga a cor. |
| `d` | Liga ou desliga o destaque de movimento. |
| `h` | Esconde ou mostra a barra de status. |
| `q` | Sai. |

### Saídas

- `calab play`, `calab demo` e `calab cam` só mostram o vídeo no terminal. Não gravam nenhum arquivo.
- `calab export` grava um arquivo novo ao lado do original, com o nome `<nome>_calab.mp4`. Use `-o` para escolher outro caminho. O vídeo original nunca é alterado.

---

## Dicas

> [!TIP]
> Mais caracteres na tela é mais detalhe. Deixe a janela do terminal grande e a fonte pequena: `Ctrl` + `-` diminui a fonte na maioria dos terminais.

> [!TIP]
> Nos modos coloridos, use um terminal com cor de 24 bits, como kitty, WezTerm, Ghostty, Alacritty ou GNOME Terminal.

> [!TIP]
> Se a imagem parecer esticada ou achatada, ajuste a proporção dos caracteres, por exemplo `CALAB_CELL_ASPECT=0.45 calab demo`. Valores menores deixam a imagem mais baixa e valores maiores, mais alta. Sem essa variável, o calab lê o tamanho dos caracteres do terminal, ou usa 0.5 se o terminal não informar.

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
