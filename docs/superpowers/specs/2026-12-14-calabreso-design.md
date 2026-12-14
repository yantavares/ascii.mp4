# calabreso — design

Reescrita do projeto `calabreso.txt` (em `~/ascii.mp4`) como uma ferramenta única,
bonita e fácil de instalar, que transforma vídeo e webcam em arte de texto no terminal.

## Intenção e porquê

O projeto atual funciona, mas está fragmentado em 4 versões (Makefile + motor de
glifos em C++, players por brilho com OpenCV para Ubuntu/Linux/Windows, player com
detecção de movimento em C/FFmpeg) e o setup é pesado: OpenCV de desenvolvimento,
FFmpeg-devel, g++, Python, `make`. O autor quer um **produto funcional para
apresentar rodando**: fácil de baixar, fácil de usar, baseado em terminal, com áudio.

Sucesso = alguém clona/instala com um comando, digita `calabreso`, escolhe um vídeo
ou a webcam num menu bonito e vê o vídeo em texto, com som sincronizado e sem piscar.

## Objetivos

- **Um comando para instalar**, sem compilar nada e sem pacotes do sistema
  (`uv tool install …`; o `uv` baixa o Python certo sozinho).
- **Uma ferramenta, vários modos de renderização**, unificando tudo o que existe hoje.
- **Áudio preservado**: tocado em sincronia na reprodução e incluído no `.mp4` exportado.
- **Webcam**: detectar todas as câmeras da máquina, deixar testar/pré-visualizar e
  escolher uma.
- **Tempo real vs. qualidade**: os modos rápidos rodam ao vivo; o modo de qualidade
  máxima (casamento por glifo da fonte) é pré-processado quando não dá conta do FPS,
  com barra de progresso, e depois tocado normalmente.
- **Visual bonito no terminal**: menu interativo com setas, cabeçalho, barra de
  status na reprodução, sem flicker.
- Exportar `.mp4` renderizado (com cor e áudio).

## Não-objetivos

- Interface gráfica ou web.
- Windows como plataforma de primeira classe (Linux é o alvo; macOS deve funcionar;
  Windows fica como "melhor esforço", sem garantia).
- Compatibilidade com os formatos de saída antigos (`output/*.txt`, `play.sh`).

## Anti-objetivos (seria fracasso mesmo funcionando)

- Exigir `dnf/apt install` de qualquer coisa ou compilar código.
- Tela piscando a cada quadro (`clear` + `cat` como hoje).
- Áudio dessincronizado do vídeo.
- Imagem esticada (ignorar que a célula do terminal é ~1:2).
- Travamento silencioso: renderização lenta deve virar pré-processamento com
  progresso visível, nunca vídeo em câmera lenta.

## Restrições

- Linguagem: Python ≥ 3.12, empacotado com `pyproject.toml`, instalável via
  `uv tool install` (e `pipx` como alternativa).
- Dependências só com wheels prontos (verificado para 3.12–3.14 em Linux x86_64):
  `numpy`, `opencv-python-headless` (webcam + redimensionamento), `av` (PyAV, FFmpeg
  embutido: decodifica vídeo/áudio e codifica o `.mp4`), `miniaudio` (saída de áudio
  sem PortAudio/ALSA-dev), `rich` (menus, progresso, cabeçalho), `pillow`
  (rasterizar a fonte `.ttf`).
- Projeto novo em `~/calabreso`, repositório git próprio. O repo antigo não é alterado.

## Abordagens consideradas

1. **Python + uv** — *escolhida.* Instalação de um comando, todas as dependências
   pré-compiladas, numpy torna os modos rápidos (o casamento por glifo vira uma
   multiplicação de matrizes, muito mais rápido que o laço C++ atual). Mais rápida
   de construir e ajustar.
2. **Binário único em Rust** — zero dependência de Python, mas áudio/webcam dependem
   de libs do sistema (ALSA, v4l), desenvolvimento mais lento e exigiria CI de
   releases para distribuir binários.
3. **Manter C++/OpenCV** — descartada: é exatamente o setup pesado a eliminar.

## Design

### Uso (CLI)

```
calabreso                         # menu interativo (o caminho principal da demo)
calabreso play VIDEO [--mode M]   # toca arquivo com áudio
calabreso cam [--device N] [--mode M]
calabreso cams                    # lista e testa as câmeras (pré-visualização de cada)
calabreso render VIDEO --mode hq  # pré-processa para cache e toca
calabreso export VIDEO -o out.mp4 [--mode M]
calabreso demo                    # toca o vídeo de exemplo embutido
```

Opções comuns: `--mode`, `--width` (colunas; padrão = tamanho do terminal),
`--no-audio`, `--mono` (sem cor), `--motion` (destaque de movimento), `--font`.

### Modos de renderização

Todos recebem um quadro RGB (numpy) e o tamanho alvo em células, e devolvem uma
grade de células (caractere + cor de frente + cor de fundo opcional).

| modo | o que é | tempo real |
|---|---|---|
| `ascii` | rampa de caracteres por brilho, monocromático (o que os players de hoje fazem) | sim |
| `color` | rampa por brilho com cor verdadeira (24-bit) por célula | sim |
| `blocks` | meio-bloco `▀` com cor de frente+fundo: 2 pixels por célula, maior fidelidade de cor | sim |
| `braille` | caracteres braille 2×4: 8 "pixels" por célula, alta resolução, com cor opcional | sim |
| `hq` | casamento por glifo da fonte (evolução do motor C++ original), com cor opcional | depende |

`--motion` é um efeito sobre qualquer modo: diferença entre quadros (com leve blur)
destaca em vermelho as regiões em movimento — o que o `Linux_Movement` faz hoje.

**Modo `hq`:** rasteriza cada caractere imprimível da fonte no tamanho da célula,
normaliza, e para cada célula do quadro escolhe o glifo mais próximo de uma vez só
para o quadro inteiro (produto matricial em numpy). Corrige o bug do original (o
`bitwise_not` aplicado repetidamente dentro do laço). Antes de tocar, mede o tempo
nos primeiros quadros: se não sustenta o FPS do vídeo, pré-processa tudo para um
cache (com barra de progresso e estimativa de tempo) e então toca do cache. Na webcam,
roda ao vivo reduzindo o FPS/resolução se precisar, e mostra o FPS real na barra.

### Proporção

Célula do terminal assumida ~1:2 (largura:altura). Se o terminal informar o tamanho
em pixels (`TIOCGWINSZ` com `ws_xpixel/ws_ypixel`), usa a proporção real. O vídeo é
encaixado mantendo a proporção (letterbox), centralizado.

### Reprodução

- Escreve cada quadro inteiro numa única escrita, com cursor no início (sem `clear`),
  dentro de *synchronized output* (DEC 2026) quando suportado, em tela alternativa,
  cursor oculto; restaura o terminal ao sair (inclusive em Ctrl+C/erro).
- Emite sequências de cor só quando a cor muda entre células vizinhas.
- **Relógio = áudio.** O quadro mostrado é o que corresponde à posição atual do áudio;
  quadros atrasados são pulados. Sem áudio, usa relógio de parede.
- Redimensionar o terminal reajusta o tamanho no próximo quadro.
- Controles: `espaço` pausa, `q`/`Esc` sai, `←/→` avança/volta 5 s (arquivos),
  `m` troca de modo ao vivo (entre os modos que cabem em tempo real), `c` liga/desliga
  cor, `d` liga/desliga destaque de movimento.
- Barra de status discreta na última linha: nome, modo, FPS real, tempo/duração.
  Pode ser escondida com `h`.

### Webcam

`cams` (e o menu) testa índices de câmera via OpenCV, mostra quais abrem, a resolução
e uma pré-visualização ao vivo de cada uma no modo `blocks`; o usuário escolhe com
as setas. Espelhada horizontalmente por padrão (opção `--no-mirror`).

### Menu interativo

`calabreso` sem argumentos: cabeçalho com o nome em arte de texto, e em seguida
escolha com setas: **Vídeo** (lista os vídeos da pasta atual e da pasta de vídeos do
usuário, ou digitar caminho) / **Webcam** / **Demo** / **Exportar MP4**; depois o modo,
com cada um indicando se é tempo real ou pré-processado.

### Exportar MP4

Renderiza cada quadro no modo escolhido como imagem (glifos da fonte coloridos sobre
fundo escuro, ou blocos/braille), codifica em H.264 e copia/reencoda o áudio original
para AAC, tudo via PyAV. Barra de progresso com tempo estimado.

### Instalação

- `uv tool install git+https://github.com/yantavares/calabreso` → comando `calabreso`.
- Sem instalar: `uvx --from git+… calabreso demo`.
- `install.sh` de uma linha que instala o `uv` se faltar e depois a ferramenta.
- Embute a fonte `ComicMono.ttf` e o `SampleVideo.mp4` (5 s) do projeto original.

### Estrutura do código

```
calabreso/
  pyproject.toml   README.md   README_EN.md   install.sh   LICENSE
  src/calabreso/
    cli.py          # argumentos e subcomandos
    menu.py         # menu interativo
    sources.py      # leitura de arquivo (PyAV) e webcam (OpenCV), quadros RGB
    audio.py        # extração e reprodução de áudio, relógio
    renderers/      # ascii, color, blocks, braille, hq, motion
    terminal.py     # tela alternativa, raw input, escrita de quadros, tamanho
    player.py       # laço de reprodução, sincronia, controles, barra de status
    cache.py        # pré-processamento do modo hq
    export.py       # geração do mp4
    assets/         # fonte e vídeo de exemplo
  tests/
```

### Testes

`pytest` para renderizadores (tamanhos, rampa, casamento de glifo escolhe o glifo
idêntico), cálculo de proporção, escolha de quadro pelo relógio, codificação ANSI e
um teste de ponta a ponta do `export` com o vídeo de exemplo (áudio presente no
arquivo final).

## Decisões minhas (para revisar)

- Nome do comando/pasta: `calabreso`.
- Interface em português; README em pt e en, como o projeto original.
- Modo padrão: `blocks` (o mais bonito em tempo real).
- Atalhos de teclado e estrutura de pastas acima.
- Câmera espelhada por padrão.
- Cache do modo `hq` em `~/.cache/calabreso/`, chaveado por arquivo + modo + tamanho.
- `requires-python = ">=3.12,<3.15"`: o Python do sistema é 3.15 e nem todo wheel
  existe para ele ainda; o `uv` baixa um Python suportado automaticamente.
- Áudio multicanal (o vídeo de exemplo é 5.1) é mixado para estéreo na reprodução.
- Webcam sem áudio (não captura microfone).
- A URL do GitHub no README é um placeholder até o repositório existir; a instalação
  local (`uv tool install ~/calabreso`) funciona desde já.

## Deixado para quem construir

- Rampas de caracteres exatas e ajustes de contraste/gama por modo.
- Como codificar o cache (ex.: `npz` comprimido de índices de glifo + cores).
- Detalhes visuais do cabeçalho e do menu, dentro do estilo "terminal bonito".
- Biblioteca para menu com setas (implementação própria com `rich` ou similar).
