# Bolinha flutuante

- Última verificação: 2026-11-28 · commit `d533f6e`
- Tags: ui, estados, janela

## Visão geral
Única janela permanente do app: um círculo com microfone, sempre no topo, que mostra o estado
atual e dá acesso a gravar, configurações, cancelar e fechar. Não aparece na barra de tarefas e
não rouba o foco do programa em que o usuário está digitando.

## Como o usuário aciona
- Aparece ao abrir o app (`Whisper Local.bat` ou atalho na Área de Trabalho).
- Clique esquerdo: ação principal (gravar/parar; ver [ditado-por-voz.md](ditado-por-voz.md)).
- Clique direito: abre configurações (em qualquer estado).
- Arrastar com o botão esquerdo: move a bolinha.
- Passar o mouse: mostra os botões laterais.

## Estados visuais
| Estado | Bolinha | Anel / animação | Microfone |
|--------|---------|-----------------|-----------|
| LOADING (carregando modelo/detectando GPU) | cinza | arco cinza girando | cinza |
| DOWNLOADING (baixando modelo) | cinza | anel azul que se completa com o progresso | cinza |
| SETUP (1ª execução, aguardando escolha) | cinza | trilha cinza, sem progresso | cinza |
| ERROR (falha ao baixar/carregar) | cinza | anel vermelho completo | cinza |
| IDLE (pronto) | escura | nenhum | branco |
| RECORDING | vermelha | anel rosado pulsando | branco |
| TRANSCRIBING | escura | arco laranja girando | branco |

## Botões laterais (à esquerda da bolinha)
- Fora de gravação/transcrição, com o mouse sobre a janela: **⚙** (configurações) em cima e **✕** (fechar o app) embaixo.
- Durante gravação/transcrição: só o **✕ de cancelar** (no meio), sempre visível; ⚙ e fechar ficam ocultos.
- Ao tirar o mouse, os botões somem após 700 ms (tempo para alcançá-los).
- Hover nos botões: muda a cor (o ✕ de cancelar fica vermelho) e o cursor vira mão.

## Fluxo principal (mover)
1. Usuário pressiona e arrasta a bolinha mais de 4 px (soma de |dx|+|dy|).
2. A janela acompanha o mouse.
3. Ao soltar, a nova posição é salva em `config.json` (`position`) e usada na próxima abertura.

## Fluxos alternativos
- Pressionar e soltar movendo até 4 px: conta como clique, não como arrasto.
- Sem posição salva: aparece no canto superior direito (24 px da borda direita, 80 px do topo).
- Fechar (✕ lateral): desliga os atalhos globais e encerra o app imediatamente, mesmo durante
  carregamento/download (o ✕ de fechar não aparece durante gravação/transcrição).

## Erros e comportamentos de exceção
- Erros em callbacks da interface são registrados no log ("Erro na interface") e o app continua.

## Regras e limites
- Janela sem borda, sempre no topo, fundo transparente por cor-chave, estilo "tool window" e
  "no activate" do Windows (não ganha foco ao ser clicada, não aparece no Alt+Tab/barra de tarefas).
- Animações a cada 50 ms. Progresso de download em 40 passos.
- Ícone do app (`icon.ico`) aplicado às janelas, se existir.

## Configurações que afetam o comportamento
| Configuração | Valores | Efeito |
|--------------|---------|--------|
| `position` (config) | `[x, y]` ou `null` | posição inicial da bolinha |

## Dependências
- Windows (usa `ctypes.windll.user32`); Pillow para o desenho; fonte `seguisym.ttf` para o ícone ⚙.
- Estados vêm do controlador: [ditado-por-voz.md](ditado-por-voz.md), [modelos.md](modelos.md).

## Dados e arquivos envolvidos
- `config.json` (campo `position`), regravado inteiro a cada arrasto.

## Pontos de atenção para testes
- Posição salva fora da tela atual (monitor desconectado, mudança de resolução): não há verificação de limites.
- Arrastar durante a 1ª execução cria o `config.json`; isso faz a próxima abertura pular a tela de
  boas-vindas (ver [primeira-execucao.md](primeira-execucao.md)).
- Clique na bolinha não deve tirar o foco do campo de texto de destino.
- Escala de tela (DPI) diferente de 100%: tamanho e nitidez.
- Hover rápido entre bolinha e botões laterais (temporizador de 700 ms).
- Clique direito durante gravação: abre configurações e cancela o ditado.

## Dúvidas em aberto
- Valor de `position` com tipo inválido no `config.json` (ex.: string) é aceito pelo carregamento e
  pode quebrar a inicialização; não verificado em execução.
- Comportamento em múltiplos monitores com coordenadas negativas não verificado.

## Arquivos de código relacionados
- `whisper_local/ui/bubble.py`
- `whisper_local/ui/bubble_art.py`
- `whisper_local/ui/theme.py`
- `whisper_local/ui/win32.py`
- `whisper_local/core/state.py`
- `whisper_local/app.py`
