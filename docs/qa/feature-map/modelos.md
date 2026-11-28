# Modelos: catálogo, download e carregamento

- Última verificação: 2026-11-28 · commit `d533f6e`
- Tags: modelos, download, gpu, estados

## Visão geral
O app usa modelos do Whisper guardados em `models/`. Escolhe um recomendado conforme o hardware,
baixa quando falta (com verificação de integridade) e carrega na GPU ou na CPU antes de permitir o ditado.

## Como o usuário aciona
- Automático ao abrir o app (exceto 1ª execução).
- Ao salvar configurações com modelo ou GPU diferentes.
- Clique/atalho na bolinha em estado ERROR (tenta de novo).
- Download explícito ao salvar na janela de configurações/boas-vindas com modelo não baixado.

## Catálogo
| Modelo | Tamanho aprox. | Descrição exibida |
|--------|----------------|-------------------|
| tiny | 75 MB | Muito rápido · menos preciso |
| base | 142 MB | Rápido · precisão básica |
| small | 466 MB | Equilibrado · bom sem GPU |
| medium | 1.5 GB | Preciso · lento sem GPU |
| turbo | 1.6 GB | Quase tão bom quanto o large, rápido |
| large | 2.9 GB | Máxima precisão · pesado |

Recomendado: `turbo` com GPU, `small` sem GPU.

## Fluxo principal (carregar ao abrir)
1. Bolinha em LOADING (arco cinza girando).
2. Detecta GPU NVIDIA com CUDA (via PyTorch; resultado guardado durante a sessão).
3. Usa GPU se: houver GPU **e** `use_gpu` ligado **e** sem `--cpu`.
4. Modelo = `model` do config ou, se vazio, o recomendado para a escolha de GPU do passo 3.
5. Se o arquivo não está em `models/`: bolinha em DOWNLOADING (anel azul enchendo) até concluir; volta a LOADING.
6. Carrega o modelo (libera o anterior e a memória da GPU, se havia).
7. Bolinha em IDLE: pronto.

## Download (regras comuns à bolinha e à janela)
- URL e SHA-256 vêm da biblioteca whisper; o arquivo é baixado em blocos de 1 MB para `<nome>.pt.part`.
- Ao terminar, confere o SHA-256; se conferir, renomeia para o nome final.
- Interrompido ou com erro: o `.part` é apagado; nunca fica arquivo parcial.
- Timeout de conexão: 30 s.
- Na janela: barra de progresso e texto "Baixando 'X'… N de M MB (P%)", atualizado no máximo a cada 0,1 s.

## Fluxos alternativos
- Modelo já baixado: pula o DOWNLOADING.
- Novo carregamento pedido enquanto outro está em andamento (ex.: salvar configurações): o anterior é
  descartado; um download antigo é interrompido no próximo bloco.
- Recarregar durante gravação/transcrição: o ditado é cancelado antes.
- "Parar" na janela: "Download interrompido."; nada é salvo.

## Erros e comportamentos de exceção
- Falha ao baixar (sem internet, timeout) ou carregar (arquivo inválido, memória insuficiente) pela bolinha:
  estado ERROR (anel vermelho). Clique ou atalho tentam de novo. Detalhe só no log ("Erro ao carregar o modelo").
- SHA-256 diferente: erro "arquivo baixado está corrompido (SHA-256 não confere)".
- Falha no download pela janela: "Erro ao baixar: <erro>" na janela (não muda o estado da bolinha).
- Sem GPU disponível com `use_gpu` ligado: carrega na CPU sem aviso.

## Regras e limites
- Arquivo considerado "baixado" apenas pela existência do arquivo final em `models/` (sem reconferir hash).
- fp16 só é usado com GPU e `--fp16`.
- Clique/atalho em LOADING ou DOWNLOADING não fazem nada.

## Configurações que afetam o comportamento
| Configuração | Valores | Efeito |
|--------------|---------|--------|
| `model` (config/`--model`/janela) | `tiny`…`large`, `""` | modelo; vazio = recomendado |
| `use_gpu` (config/janela) | bool, padrão `true` | permite usar a GPU |
| `--cpu` | flag | força CPU, ignora `use_gpu` |
| `--fp16` | flag | meia precisão na GPU |

## Dependências
- Internet (só para baixar), PyTorch (CUDA ou CPU), biblioteca `openai-whisper` (inclusive a API interna `whisper._MODELS`).
- Estados visuais: [bolinha-flutuante.md](bolinha-flutuante.md).

## Dados e arquivos envolvidos
- `models/*.pt` e temporários `models/*.pt.part`.
- `logs/whisper_local.log`: modelo, dispositivo (cuda/cpu), downloads e erros.

## Pontos de atenção para testes
- Perder a internet no meio do download (pela bolinha → ERROR; pela janela → mensagem).
- Arquivo `.pt` corrompido/truncado já presente em `models/`: é tratado como baixado; falha ao carregar → ERROR em loop a cada tentativa.
- Trocar de modelo várias vezes rapidamente.
- Modelos grandes na CPU / GPU com pouca VRAM.
- `model` inválido no `config.json` ou `--model` inexistente (ex.: `--model xyz`): ver Dúvidas.
- Dois downloads simultâneos do mesmo modelo (bolinha e janela).

## Dúvidas em aberto
- Nome de modelo fora do catálogo: na bolinha deve resultar em ERROR; na janela de configurações, nenhum rádio
  fica marcado e chamadas a `info()` podem lançar exceção. Não verificado em execução.
- Não há opção para apagar modelos baixados pela interface.

## Arquivos de código relacionados
- `whisper_local/core/models.py`
- `whisper_local/core/transcriber.py`
- `whisper_local/core/controller.py`
- `whisper_local/core/state.py`
- `whisper_local/ui/settings_window.py`
