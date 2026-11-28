# Cancelamento de gravação/transcrição

- Última verificação: 2026-11-28 · commit `d533f6e`
- Tags: atalhos, ui, estados

## Visão geral
Permite descartar um ditado em andamento, durante a gravação ou a transcrição, sem colar nada.

## Como o usuário aciona
- Atalho de cancelar (padrão `esc`), ativo **somente** durante gravação ou transcrição.
- Botão **✕ pequeno** à esquerda da bolinha, visível somente durante gravação ou transcrição.
- Indiretamente: abrir a janela de configurações (⚙ não aparece nesses estados, mas o clique
  direito na bolinha abre) cancela o ditado em andamento.
- Indiretamente: salvar configurações que recarregam o modelo cancela o ditado (ver [modelos.md](modelos.md)).

## Fluxo principal
1. Usuário está gravando (bolinha vermelha) ou transcrevendo (arco laranja).
2. Aperta Esc ou clica no ✕ ao lado da bolinha.
3. Se estava gravando: o microfone é fechado e o áudio descartado.
   Se estava transcrevendo: a transcrição continua em segundo plano, mas o resultado é descartado.
4. A bolinha volta ao estado pronto (IDLE) imediatamente; o atalho de cancelar é desligado.

## Fluxos alternativos
- Cancelar fora de gravação/transcrição: não faz nada (e o atalho nem está registrado).
- Nova gravação iniciada enquanto uma transcrição cancelada ainda roda: o resultado antigo é
  descartado e não interfere na nova gravação.

## Erros e comportamentos de exceção
- Atalho de cancelar inválido no `config.json`: não é registrado (log "Atalho inválido ..."); o ✕ continua funcionando.

## Regras e limites
- O atalho de cancelar é registrado com supressão: enquanto grava/transcreve, a tecla (ex.: Esc)
  **não chega** ao programa em foco. Fora desses estados, a tecla funciona normalmente nos outros programas.
- Com a janela de configurações aberta, nenhum atalho global fica ativo.
- O resultado descartado aparece no log como `[descartado] <texto>`.
- Os atalhos de gravar e de cancelar precisam ser diferentes (validado na janela de configurações).

## Configurações que afetam o comportamento
| Configuração | Valores | Efeito |
|--------------|---------|--------|
| `cancel_hotkey` (config/`--cancel-hotkey`/janela) | combinação, padrão `esc` | atalho de cancelar |

## Dependências
- [ditado-por-voz.md](ditado-por-voz.md), [bolinha-flutuante.md](bolinha-flutuante.md), [configuracoes.md](configuracoes.md).

## Dados e arquivos envolvidos
- `logs/whisper_local.log`: "Cancelado." e textos descartados.

## Pontos de atenção para testes
- Esc em outro programa (ex.: fechar diálogo) **durante** a gravação: é engolido pelo app.
- Esc em outro programa **fora** da gravação: deve funcionar normalmente.
- Cancelar no exato momento em que a transcrição termina (corrida entre resultado e cancelamento).
- Cancelar e gravar de novo rapidamente, durante transcrição longa na CPU.
- Atalho de cancelar igual a uma tecla de uso comum (ex.: `space`) suprimida durante a gravação.

## Dúvidas em aberto
- Uma transcrição cancelada continua usando CPU/GPU até terminar; se o usuário iniciar outra,
  as duas podem rodar ao mesmo tempo. Impacto de desempenho não verificado.

## Arquivos de código relacionados
- `whisper_local/core/controller.py`
- `whisper_local/core/hotkeys.py`
- `whisper_local/core/state.py`
- `whisper_local/ui/bubble.py`
- `whisper_local/app.py`
