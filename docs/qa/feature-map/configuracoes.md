# Janela de configurações

- Última verificação: 2026-11-28 · commit `d533f6e`
- Tags: ui, configuracao, atalhos, gpu, modelos

## Visão geral
Janela para trocar os atalhos de gravar e de cancelar, ligar/desligar a GPU e escolher o modelo
de transcrição. As alterações só valem ao clicar em "Salvar". A mesma janela é usada como tela de
boas-vindas na 1ª execução (ver [primeira-execucao.md](primeira-execucao.md)).

## Como o usuário aciona
- Mouse sobre a bolinha → clique na **⚙**.
- Clique direito na bolinha (em qualquer estado).
- Em SETUP, clique esquerdo ou atalho de gravar.
- Se a janela já está aberta, esses gestos só a trazem para frente.

## Fluxo principal
1. Ao abrir: qualquer gravação/transcrição em andamento é **cancelada**; atalhos globais são desligados.
2. Janela "Configurações" aparece sempre no topo, perto da bolinha (acima; se não couber, abaixo).
3. Seções:
   - **Atalhos**: "Gravar / parar" e "Cancelar", cada um com o valor atual e botão "Alterar".
   - **Processamento**: caixa "Usar GPU (<nome da GPU>)".
   - **Modelo de transcrição**: lista `tiny, base, small, medium, turbo, large` com descrição,
     "★ recomendado" no modelo ideal e "baixado" (verde) ou o tamanho do download.
4. Usuário altera o que quiser e clica **Salvar**.
5. Validação (ver Regras). Se o modelo escolhido não está baixado, o download começa (ver [modelos.md](modelos.md)).
6. A janela fecha, `config.json` é gravado, atalhos são reaplicados e, se modelo ou GPU mudaram,
   o modelo é recarregado (bolinha em LOADING até IDLE).

## Fluxos alternativos
- **Alterar atalho**: o campo mostra "pressione…" (laranja) e os botões "Alterar" ficam desabilitados;
  a próxima combinação pressionada vira o novo valor (ainda não salvo).
- **Padrão**: volta atalhos para `ctrl+alt+space`/`esc`, GPU ligada se disponível e modelo recomendado.
  Não salva sozinho.
- **Cancelar** ou X da janela: fecha sem salvar.
- Marcar/desmarcar GPU: o "★ recomendado" se move entre `turbo` e `small`; a seleção atual não muda.
- Selecionar modelo não baixado: dica "O modelo 'X' ainda não foi baixado (tamanho). Ele será baixado ao clicar em Salvar."
- Salvar mudando só atalhos: não recarrega o modelo.
- Durante o download: todos os controles ficam desabilitados e "Cancelar" vira **Parar**; o X da janela também interrompe o download em vez de fechar.

## Erros e comportamentos de exceção
- Atalho vazio ou não reconhecido pela biblioteca: "Atalho inválido." em vermelho; não salva.
- Atalhos iguais: "Os dois atalhos precisam ser diferentes." em vermelho; não salva.
- Erro no download: "Erro ao baixar: <erro>" em vermelho; janela continua aberta.
- Sem GPU NVIDIA compatível: caixa desabilitada com "(nenhuma GPU NVIDIA compatível)".
- GPU ainda não detectada (app carregando): caixa desabilitada com "(verificando… aguarde o modelo carregar)";
  nesse caso o valor de `use_gpu` salvo anteriormente é mantido.

## Regras e limites
- Salvar é ignorado durante captura de atalho ou download.
- Fechar é ignorado durante captura de atalho (espera a próxima tecla).
- Enquanto a janela está aberta, clique esquerdo na bolinha não grava e nenhum atalho global funciona.
- Idioma (`language`) e `restore_clipboard_delay` **não** aparecem na janela; só no `config.json`.
- Ao salvar, todas as configurações em memória são gravadas, inclusive valores vindos da linha de comando.

## Configurações que afetam o comportamento
| Configuração | Valores | Efeito |
|--------------|---------|--------|
| `hotkey`, `cancel_hotkey` | combinações | valores iniciais dos campos de atalho |
| `use_gpu` | bool | estado inicial da caixa (só marcada se houver GPU) |
| `model` | nome ou `""` | seleção inicial (vazio = recomendado) |

## Dependências
- [modelos.md](modelos.md), [config-e-cli.md](config-e-cli.md), biblioteca `keyboard` (captura e validação).

## Dados e arquivos envolvidos
- `config.json` (gravado ao salvar); `models/` (download).

## Pontos de atenção para testes
- Captura de atalho não tem tempo limite nem como cancelar: a janela fica presa até uma tecla ser pressionada.
- Capturar combinação que conflita com atalhos do sistema/outros apps (supressão global).
- Capturar o mesmo atalho já usado no outro campo.
- Abrir configurações durante gravação (clique direito): ditado é cancelado.
- Abrir durante LOADING/DOWNLOADING e salvar outro modelo: carregamento anterior é substituído.
- Baixar pela janela o mesmo modelo que a bolinha já está baixando (DOWNLOADING): dois downloads no mesmo arquivo `.part`.
- Fechar o app pelo ✕ da bolinha com a janela aberta, inclusive durante um download feito pela janela.

## Dúvidas em aberto
- Com `--cpu`, a caixa "Usar GPU" continua habilitada/marcada se houver GPU, embora o modelo rode na CPU; o "★ recomendado" pode não refletir a CPU.
- Persistência de valores da CLI ao salvar pode ser indesejada (ex.: `--model tiny` vira permanente).

## Arquivos de código relacionados
- `whisper_local/ui/settings_window.py`
- `whisper_local/ui/theme.py`
- `whisper_local/core/hotkeys.py`
- `whisper_local/app.py`
