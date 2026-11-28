# Ditado por voz

- Última verificação: 2026-11-28 · commit `d533f6e`
- Tags: audio, transcricao, clipboard, atalhos

## Visão geral
Fluxo central do app: o usuário grava a própria voz, o áudio é transcrito localmente pelo
Whisper e o texto é colado no programa que tem o foco (via área de transferência + Ctrl+V).
Tudo roda na máquina; não há envio do áudio para serviços externos.

## Como o usuário aciona
- Atalho global de gravar/parar (padrão `ctrl+alt+space`), funciona com qualquer programa em foco.
- Clique esquerdo na bolinha (sem arrastar).
- O mesmo gesto inicia e para a gravação (alternância).

## Fluxo principal
1. Com o app pronto (bolinha escura, microfone branco = estado IDLE), o usuário clica no campo
   de destino em outro programa.
2. Aciona o atalho ou clica na bolinha: o microfone abre e a bolinha fica **vermelha com anel pulsando** (RECORDING).
   A bolinha não rouba o foco do programa de destino.
3. Fala.
4. Aciona de novo: a gravação para, a bolinha volta a escura com **arco laranja girando** (TRANSCRIBING).
5. O texto reconhecido (com espaços das pontas removidos) recebe um espaço no final e é colado:
   - o conteúdo atual da área de transferência é guardado;
   - o texto é copiado e conferido (até 10 tentativas, 50 ms entre elas);
   - o app espera até 2 s o usuário soltar Ctrl/Alt/Shift/Win e envia `Ctrl+V`;
   - depois de `restore_clipboard_delay + (caracteres / 2000)` segundos, o conteúdo anterior é
     devolvido à área de transferência, **só se** ela ainda contiver o texto colado.
6. A bolinha volta ao estado pronto (IDLE).

## Fluxos alternativos
- Gravação com menos de 0,3 s de áudio: nada é transcrito nem colado; volta a IDLE (log "Gravação muito curta").
- Whisper não reconhece nada (texto vazio): nada é colado; volta a IDLE (log "Nada reconhecido").
- Conteúdo anterior da área de transferência igual ao texto ditado: não há restauração.
- Usuário copia outra coisa antes do tempo de restauração: a restauração não acontece (preserva a nova cópia).
- App em estado ERROR: o mesmo gesto tenta recarregar o modelo (ver [modelos.md](modelos.md)).
- App em LOADING, DOWNLOADING: clique e atalho não fazem nada.
- App em SETUP (1ª execução): clique/atalho abrem a tela de boas-vindas (ver [primeira-execucao.md](primeira-execucao.md)).
- Janela de configurações aberta: o atalho global fica desligado e o clique na bolinha é ignorado.
- Cancelamento durante gravação/transcrição: ver [cancelamento.md](cancelamento.md).

## Erros e comportamentos de exceção
Nenhum destes casos tem aviso visual; só aparecem no log (`logs/whisper_local.log`).
- Falha ao abrir o microfone (sem dispositivo, em uso, sem permissão): continua em IDLE; log "Erro ao abrir o microfone".
- Erro durante a transcrição: volta a IDLE; log "Erro na transcrição".
- Área de transferência ocupada por outro programa (não foi possível escrever após 10 tentativas):
  nada é colado; volta a IDLE; log "Erro ao colar (área de transferência)".
- Programa de destino rodando como administrador e o app não: o Ctrl+V não chega (limitação do Windows, citada no README).
- Nenhum campo de texto em foco: o Ctrl+V é enviado mesmo assim; o efeito depende do programa em foco.

## Regras e limites
- Áudio: mono, 16 kHz, float32, direto do microfone padrão do sistema (sem ffmpeg).
- Duração mínima: 0,3 s. Não há duração máxima no código.
- Idioma padrão `pt`; vazio = detecção automática.
- Transcrição com `condition_on_previous_text=False`; fp16 só se GPU (cuda) **e** opção `--fp16`.
- Espera por soltar modificadores: até 2 s; depois disso cola mesmo com teclas pressionadas.
- O atalho de gravar é registrado com supressão: a combinação não chega ao programa em foco.

## Configurações que afetam o comportamento
| Configuração | Valores | Efeito |
|--------------|---------|--------|
| `hotkey` (config/`--hotkey`) | combinação da lib `keyboard` | atalho de gravar/parar |
| `language` (config/`--language`) | código ISO, `""` | idioma da transcrição; vazio detecta |
| `restore_clipboard_delay` (config) | segundos (float), padrão 1.5 | espera base antes de restaurar a área de transferência |
| `--no-trailing-space` | flag | não adiciona espaço ao final do texto |
| `--fp16` | flag | fp16 na GPU |
| `model`, `use_gpu`, `--cpu` | ver [modelos.md](modelos.md) | velocidade e precisão |

## Dependências
- Modelo carregado (ver [modelos.md](modelos.md)); microfone; área de transferência do Windows.
- Bibliotecas: `sounddevice`, `keyboard`, `pyperclip`, `openai-whisper`/PyTorch.
- Estados e indicação visual: [bolinha-flutuante.md](bolinha-flutuante.md).

## Dados e arquivos envolvidos
- `logs/whisper_local.log`: duração do áudio gravado e **o texto transcrito** (com tempo de transcrição).
- Nenhum áudio é gravado em disco.

## Pontos de atenção para testes
- Restauração da área de transferência com textos longos e com apps de leitura assíncrona (navegador, Electron, Word).
- Área de transferência com conteúdo não textual (imagem, arquivos) antes do ditado: ver Dúvidas.
- Atalho com muitas teclas modificadoras soltas devagar (risco de virar Ctrl+Alt+V).
- Troca de foco durante a transcrição: o texto vai para quem estiver em foco no momento do Ctrl+V.
- Gravações muito longas (memória/tempo de transcrição na CPU).
- Microfone desconectado durante a gravação.
- Erros silenciosos: sem feedback visual, o testador precisa conferir o log.

## Dúvidas em aberto
- Com imagem ou arquivos na área de transferência, `pyperclip.paste()` provavelmente devolve `""`;
  nesse caso o app "restaura" texto vazio e o conteúdo original seria perdido. Não confirmado em execução.
- Comportamento com o microfone desconectado no meio da gravação não está tratado explicitamente.

## Arquivos de código relacionados
- `whisper_local/core/controller.py`
- `whisper_local/core/recorder.py`
- `whisper_local/core/transcriber.py`
- `whisper_local/core/paste.py`
- `whisper_local/core/hotkeys.py`
- `whisper_local/app.py`
