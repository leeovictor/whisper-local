# Whisper Local

Ditado por voz para Windows, 100% local, usando [openai/whisper](https://github.com/openai/whisper).

## Jeito mais fácil: pacote pronto (sem instalar nada)

1. Vá em **[Releases](https://github.com/leeovictor/whisper-local/releases)** e baixe o `WhisperLocal-<versão>-cpu.zip`.
2. Descompacte numa pasta sua (por exemplo, `Documentos`).
3. Abra **`Whisper Local.bat`**. Se quiser um atalho na Área de Trabalho, rode **`Criar atalho.bat`**.
4. Na primeira vez aparece a tela de boas-vindas para escolher o modelo (o recomendado já vem marcado); ele é baixado uma única vez.

O pacote traz um Python portátil com tudo dentro: não tem instalador e não precisa de administrador. É a versão para CPU; quem tem GPU NVIDIA ganha muito em velocidade usando o `setup.bat` (abaixo).

## Como usar

1. Abra pelo atalho **Whisper Local** na Área de Trabalho (ou `Whisper Local.bat`). Na primeira vez, escolha o modelo na tela de boas-vindas. Uma bolinha com um microfone aparece na tela (cinza claro enquanto o modelo carrega).
2. Clique no campo onde quer escrever (Word, navegador, chat…).
3. Aperte o atalho (padrão **Ctrl+Alt+Espaço**) ou clique na bolinha. Ela fica **vermelha** e pulsa enquanto grava.
4. Aperte/clique de novo para parar. Um arco laranja gira enquanto transcreve, e o texto é colado onde está o foco.

**Cancelar:** durante a gravação ou a transcrição, aperte **Esc** ou clique no **✕** pequeno ao lado da bolinha. O Esc só é capturado enquanto grava/transcreve.

**Configurações:** passe o mouse sobre a bolinha e clique na engrenagem **⚙** (ou clique com o botão direito na bolinha). Lá você pode:
- trocar os atalhos de gravar e de cancelar;
- ligar/desligar o uso da **GPU** (só aparece habilitado se houver GPU NVIDIA compatível);
- escolher o **modelo** de transcrição. O marcado com **★ recomendado** é o melhor para o seu hardware (`turbo` com GPU, `small` sem GPU). Modelos ainda não baixados mostram o tamanho e são baixados com barra de progresso ao clicar em *Salvar* (dá para interromper em *Parar*).

Tudo fica salvo em `config.json`. O **✕** ao lado da engrenagem fecha o app.

**Mover:** arraste a bolinha; a posição é lembrada. Ela não rouba o foco da janela em que você está digitando.

## Opções

`model`, `language`, `hotkey` e `cancel_hotkey` ficam no `config.json`; as opções de linha de comando têm prioridade sobre ele.

```
.venv\Scripts\python run.py --model small --language pt --hotkey "ctrl+alt+space"
```

| Opção | Padrão | Descrição |
|---|---|---|
| `--model` | recomendado | `tiny`, `base`, `small`, `medium`, `large`, `turbo` |
| `--language` | `pt` | idioma; `--language ""` detecta sozinho |
| `--hotkey` | `ctrl+alt+space` | atalho global para gravar/parar |
| `--cancel-hotkey` | `esc` | atalho para cancelar |
| `--cpu` | — | força CPU |
| `--fp16` | — | fp16 na GPU (vale a pena em placas RTX; em GTX 10xx é mais lento) |
| `--no-trailing-space` | — | não adiciona espaço depois do texto |

## Instalação em uma máquina nova (sem administrador)

1. Baixe este repositório (`git clone` ou **Code → Download ZIP** no GitHub) para uma pasta sua, por exemplo `Documentos\whisper-local`.
2. Dê dois cliques em **`setup.bat`** e espere terminar (alguns minutos).
3. Abra pelo atalho **Whisper Local** que aparece na Área de Trabalho.

O setup:
- baixa o [uv](https://github.com/astral-sh/uv) (um `.zip`, não é instalado) e um Python portátil para `tools\`;
- cria o ambiente `.venv` e instala o PyTorch — versão **CUDA** se houver GPU NVIDIA, senão versão **CPU**;
- cria o `config.json` (modelo `turbo` com GPU, `small` sem GPU) e baixa o modelo para `models\`;
- cria o atalho na Área de Trabalho.

Tudo fica dentro da pasta do projeto: para desinstalar, apague a pasta e o atalho.

Opções: `setup.bat -Cpu`, `setup.bat -Gpu`, `setup.bat -Model medium`, `setup.bat -NoShortcut`, `setup.bat -ShortcutOnly` (só recria o atalho).

Se a política da empresa bloquear o PowerShell com `-ExecutionPolicy Bypass`, o setup não roda; nesse caso fale com a TI.

O ffmpeg não é necessário: o áudio vai do microfone direto para o Whisper.
O texto é inserido via área de transferência + Ctrl+V; o conteúdo anterior da área de transferência é restaurado.
Para colar em programas executados como administrador, rode o app como administrador também.
Erros e eventos ficam registrados em `logs\whisper_local.log`.

## Gerar uma nova versão do pacote

O GitHub Actions monta o pacote e publica a Release sozinho quando uma tag `v*` é enviada:

```
git tag v1.0.0
git push origin v1.0.0
```

Para montar localmente: `powershell -ExecutionPolicy Bypass -File scripts\build-package.ps1 -Version v1.0.0` (resultado em `dist\`).

## Desenvolvimento

```
whisper_local/
├── app.py              monta e liga as peças; main() e argumentos
├── config.py           Settings (config.json) e opções da linha de comando
├── paths.py            pastas do app (config, models, logs)
├── logging_setup.py    log em arquivo
├── core/               lógica, sem interface gráfica
│   ├── state.py        estados do app e transições permitidas
│   ├── controller.py   fluxo gravar → transcrever → colar, cancelamento
│   ├── recorder.py     microfone
│   ├── transcriber.py  PyTorch/Whisper: GPU, carregar, transcrever
│   ├── models.py       catálogo de modelos e download
│   ├── paste.py        área de transferência + Ctrl+V
│   └── hotkeys.py      atalhos globais
└── ui/                 interface Tk
    ├── bubble.py       a bolinha
    ├── bubble_art.py   desenho da bolinha (Pillow)
    ├── settings_window.py
    ├── dispatcher.py   chamadas de outras threads → thread do Tk
    ├── theme.py
    └── win32.py
run.py                  ponto de entrada
tests/                  pytest
```

Testes (não precisam do PyTorch nem do Whisper; rodam no GitHub Actions a cada push):

```
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
```
