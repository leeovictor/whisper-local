# Ambiente de teste: Whisper Local

- Última verificação: 2026-11-28 · commit `d533f6e`
- Revisado pelo usuário: sim (2026-11-28)

## Tipo de aplicação
App desktop Windows (Python + Tk), sem console (`pythonw`). Interface: uma "bolinha" flutuante sempre
no topo, janela de configurações/boas-vindas, atalhos globais de teclado (biblioteca `keyboard`, hook
de baixo nível) e áudio do microfone **padrão do Windows** (`sounddevice`, sem opção de escolher dispositivo).
O texto transcrito é colado no app em foco via área de transferência + Ctrl+V.

Máquina de teste: Windows 10 Home, GPU NVIDIA GTX 1070 (driver 582.78), PyTorch `2.14.1+cu126` com CUDA
disponível no `.venv`, headset USB H371 (microfone e alto-falantes padrão).

## Como iniciar e parar

### Regra principal: não usar a pasta do projeto
A pasta `<pasta-do-projeto>` é a **instalação de uso diário** do usuário
(`config.json` com atalho pessoal, modelo `turbo` baixado, log com ditados reais, e normalmente o app aberto).
Os testes rodam numa **cópia isolada**. Isso funciona porque todos os caminhos do app (`config.json`,
`models\`, `logs\`) são relativos à pasta que contém o pacote `whisper_local\` (`whisper_local/paths.py`).

### Pré-requisitos
- **Fechar a instância de uso diário** antes de testar: não existe proteção contra duas instâncias, e as duas
  registrariam os mesmos atalhos globais (com `suppress=True`). Conferir com
  `tasklist /FI "IMAGENAME eq pythonw.exe"`. Pedir ao usuário para fechar pelo ✕ da bolinha (ou pedir
  permissão para encerrar o processo). Ao final, avisar o usuário para reabrir.
- Montar a cópia de teste (opção A, código atual):
  1. Criar uma pasta de teste fora do projeto, ex.: `<scratchpad>\wl-test\`.
  2. Copiar `run.py`, `icon.ico` e a pasta `whisper_local\` do commit sob teste.
  3. Modelos: sem `models\` para testar primeira execução/download; para os demais testes, copiar
     `models\large-v3-turbo.pt` (1,6 GB) ou criar hard link (`New-Item -ItemType HardLink`, mesmo disco).
     Nunca apagar/alterar arquivos em `models\` da pasta do projeto.
  4. `config.json`: ausente (primeira execução) ou escrito pelo teste com os valores do cenário.
- Opção B, pacote portátil (CPU): `build\WhisperLocal\` (versão `v1.1.0-teste`, pode estar defasado
  em relação ao HEAD; conferir antes) ou um zip de `dist\`, descompactado numa pasta de teste.
- Instalação via `setup.bat` (ver [instalacao-e-pacote.md](feature-map/instalacao-e-pacote.md)): permitido
  **apenas numa pasta de teste e sempre com `-NoShortcut`**. Baixa vários GB (PyTorch, modelo).

### Iniciar
- Opção A: `<pasta-do-projeto>\.venv\Scripts\python.exe <pasta-teste>\run.py [opções]`
  - Usa o `.venv` do projeto só como interpretador; o app lê config/modelos/logs da pasta de teste.
  - Com `python.exe` o log também sai no console; para simular o atalho, usar `pythonw.exe`.
  - Rodar em segundo plano (o processo não termina sozinho).
- Opção B: `<pasta-teste>\Whisper Local.bat` (pacote) ou `<pasta-teste>\python\pythonw.exe run.py`.
- Opções de linha de comando: `--model`, `--language`, `--hotkey`, `--cancel-hotkey`, `--cpu`, `--fp16`,
  `--no-trailing-space`, `--version`.

### Como saber que iniciou
- Log `<pasta-teste>\logs\whisper_local.log`: linha `Whisper Local <versão> iniciando (log: ...)`.
- Bolinha aparece na tela (cinza claro enquanto o modelo carrega; normal quando pronto). Sem `config.json`,
  abre a tela de boas-vindas.

### Parar
- Corretamente: ✕ ao lado da engrenagem (passar o mouse sobre a bolinha). Chama `hotkeys.shutdown()`.
- Alternativa: encerrar o processo `python(w).exe` **pelo PID da instância de teste** (nunca por nome, para
  não derrubar a instância de uso diário). Encerrar à força pode deixar a área de transferência sem restaurar.

## Ferramentas de interação
| Interface | Ferramenta | Observações |
|-----------|------------|-------------|
| Bolinha, configurações, boas-vindas | computer use (`mcp__computer-use__*`) | App comum (pythonw/Tk): tier "full" esperado. A bolinha não rouba o foco. |
| App que recebe o texto (Bloco de Notas) | computer use | Usar Bloco de Notas como alvo. Navegadores ficam em tier "read" no computer use (não dá para clicar/digitar). |
| Atalhos globais | computer use `key` | Ver matriz: eventos injetados precisam ser vistos pelo hook da `keyboard`. |
| Área de transferência | computer use `read_clipboard` / `write_clipboard` | Para preparar e conferir a restauração do conteúdo anterior. |
| Iniciar/parar, arquivos, logs, config.json | Bash/PowerShell | Na pasta de teste. |
| Áudio de teste | PowerShell (`System.Speech`, voz pt-BR) + Python `sounddevice` do `.venv` | Gera WAV offline e toca num dispositivo de saída escolhido. |
| Testes automatizados | `.venv\Scripts\python -m pytest` | Não precisam de PyTorch/Whisper nem de áudio. |

## Matriz de capacidades
| Ação necessária | Agente consegue? | Como / por que não |
|-----------------|------------------|--------------------|
| Iniciar/parar a instância de teste | ✅ | Bash em segundo plano; parar pelo ✕ (computer use) ou pelo PID |
| Clicar na bolinha, engrenagem, ✕, botão direito | ✅ | computer use |
| Arrastar a bolinha | ✅ | computer use `left_click_drag`; conferir `position` no `config.json` de teste |
| Hover para revelar os botões laterais | ⚠️ | computer use `mouse_move`; não verificado se o Tk recebe o evento de entrada |
| Usar a janela de configurações/boas-vindas (listas, checkbox, Salvar, Parar) | ✅ | computer use |
| Capturar um novo atalho na janela de configurações | ⚠️ | computer use `key`; `read_hotkey` depende de o hook ver teclas injetadas (não verificado) |
| Pressionar o atalho global (gravar/parar, Esc) | ⚠️ | computer use `key` envia entrada sintética; não verificado se a `keyboard` reage. Alternativa: clique na bolinha / ✕ |
| Produzir fala no microfone | ❌ requer humano | o agente não fala; headset impede captar o alto-falante |
| Gerar áudio de voz pt-BR | ✅ | `System.Speech` (vozes "Microsoft Maria/Daniel", pt-BR) → WAV, offline |
| Injetar áudio no app sem humano (loopback) | ⚠️ | Ver "Áudio sem humano". Exige trocar o dispositivo de gravação padrão do Windows (configuração do sistema, pedir permissão) e não foi verificado |
| Gravação sem som / muito curta | ✅ | clicar duas vezes rápido; ou microfone sem fala |
| Simular microfone ausente/ocupado | ❌ requer humano | depende de desconectar o headset ou desativar o dispositivo no Windows |
| Ver o texto colado | ✅ | screenshot/zoom no Bloco de Notas ou ler o arquivo salvo |
| Conferir restauração da área de transferência | ✅ | `read_clipboard` após ~1,5 s + tamanho/2000 s |
| Colar em app executado como administrador | ❌ requer humano | precisa de elevação (UAC) |
| Observar cores/animações da bolinha | ⚠️ | screenshots são instantâneos; pulsação e arco giratório exigem vários screenshots |
| Forçar CPU / testar sem GPU | ✅ | `--cpu` ou desmarcar GPU nas configurações |
| Testar máquina sem GPU NVIDIA de verdade | ❌ | só existe a GTX 1070; `--cpu` não reproduz a detecção de "sem GPU" |
| Download de modelo e interrupção | ✅ | pasta de teste sem o modelo; requer internet; turbo ≈ 1,5 GB (preferir `tiny`) |
| Download com falha de rede | ⚠️ | desligar a rede afeta a máquina inteira; pedir ao humano |
| Rodar `setup.bat` | ⚠️ | só em pasta de teste com `-NoShortcut`; demorado e baixa vários GB |
| Rodar o pytest | ✅ | Bash |

### Áudio sem humano (loopback)
O app grava do **dispositivo de entrada padrão** e não tem opção para escolher outro. Nesta máquina existe
um par virtual do Steam: o que é tocado em **"Alto-falantes (Steam Streaming Microphone)"** deveria sair em
**"Microfone (Steam Streaming Microphone)"**. Procedimento possível (não verificado):
1. Gerar WAV pt-BR com `System.Speech.Synthesis.SpeechSynthesizer.SetOutputToWaveFile`.
2. Com permissão do usuário, definir "Microfone (Steam Streaming Microphone)" como gravação padrão.
3. Iniciar a gravação no app, tocar o WAV com `sounddevice.play(..., device=<Alto-falantes (Steam Streaming Microphone)>)`
   usando o `.venv`, parar a gravação.
4. **Restaurar** "Microfone (3- H371 USB Gaming Headset)" como padrão.
Sem isso, cenários com fala real ficam com o humano. Uma opção de dispositivo de entrada no app (código)
eliminaria a troca de configuração do sistema.

## Preparação e restauração
- Antes:
  - Confirmar que a instância de uso diário está fechada (ver Pré-requisitos).
  - Montar a pasta de teste; anotar o PID da instância de teste ao iniciá-la.
  - Abrir o Bloco de Notas como alvo do texto.
  - Anotar o conteúdo atual da área de transferência, se o teste for mexer nela.
  - Se for usar o loopback: anotar o dispositivo de gravação padrão atual.
- Depois:
  - Fechar a instância de teste (✕ ou PID); conferir que não ficou `python(w).exe` de teste rodando.
  - Restaurar o dispositivo de gravação padrão (headset H371), se alterado.
  - Fechar o Bloco de Notas sem salvar (ou apagar o arquivo de teste).
  - Apagar a pasta de teste (contém log com os textos ditados) e qualquer instalação de teste.
  - Avisar o usuário para reabrir a instância de uso diário.

## Onde observar resultados
- Bolinha (screenshot): cinza = carregando, vermelho pulsando = gravando, arco laranja = transcrevendo,
  barra = download, estado de erro.
- Texto colado no Bloco de Notas.
- Log `<pasta-teste>\logs\whisper_local.log`: duração do áudio, texto transcrito com tempo, "Gravação muito curta",
  "Nada reconhecido", "Cancelado.", erros com stack trace. É o oráculo para erros sem aviso visual.
- `<pasta-teste>\config.json` (o que foi salvo pelas configurações e a posição da bolinha).
- `<pasta-teste>\models\` (arquivos baixados).
- Área de transferência (`read_clipboard`).

## Massa de testes disponível
Nenhuma (sem arquivos de áudio nem textos de referência). Áudio pode ser gerado com as vozes pt-BR do Windows.
Hardware: só a GTX 1070 e o headset USB H371.

## Cuidados
- **Instalação de uso diário** (pasta do projeto): não alterar `config.json`, `models\`, `logs\` (contém ditados
  reais do usuário, privados) nem encerrar o app aberto sem avisar.
- **Atalhos globais com `suppress=True`**: enquanto a instância de teste roda, o atalho de gravar (e o Esc,
  durante gravação/transcrição) deixa de chegar aos outros programas. Um processo de teste esquecido
  continua capturando teclas.
- **Ctrl+V sintético** vai para a janela em foco, qualquer que seja. Garantir o foco no Bloco de Notas antes
  de parar a gravação (nunca um terminal, chat ou editor com arquivos do usuário).
- **Área de transferência** do usuário é sobrescrita e só restaurada após o atraso; encerrar o app à força
  pode perder o conteúdo anterior.
- **Dispositivo de gravação padrão do Windows** (se usar loopback): configuração do sistema que afeta outros
  programas; pedir permissão e restaurar.
- **`setup.bat`**: sem `-NoShortcut` cria `Whisper Local.lnk` na Área de Trabalho do OneDrive (sincronizada
  na nuvem). Baixa uv, Python, PyTorch e modelo (vários GB) e recria `.venv` da pasta onde roda: nunca rodar
  na pasta do projeto.
- **`.venv` do projeto** é compartilhado com a instalação de uso diário: não instalar nem atualizar pacotes nele.
- **Downloads** de modelos usam internet e disco (até ~3 GB para `large`).
- **Microfone**: os testes gravam áudio do ambiente real.

## Dúvidas em aberto
- Se os atalhos globais reagem a teclas injetadas pelo computer use (hook `keyboard` + `SendInput`).
- Se o par "Steam Streaming Microphone" realmente faz loopback de áudio nesta máquina.
- Se o hover sintético revela os botões laterais da bolinha.
- `.venv` está em Python 3.14, enquanto o `setup.ps1` usa 3.12 por padrão; impacto nos testes não avaliado.
