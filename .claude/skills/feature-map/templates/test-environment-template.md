# Ambiente de teste: <nome do projeto>

- Última verificação: <data> · commit `<hash curto>`
- Revisado pelo usuário: sim | não

## Tipo de aplicação
<ex.: app desktop Windows com ícone na bandeja e janela de configurações; app web; CLI; API>

## Como iniciar e parar
- Pré-requisitos (instalação, dependências, modelos, contas):
- Iniciar: <comando ou atalho>
- Como saber que iniciou: <o que aparece na tela, no log>
- Parar: <como encerrar corretamente>

## Ferramentas de interação
Como o agente executor interage com a aplicação.
| Interface | Ferramenta | Observações |
|-----------|------------|-------------|
| <ex.: janelas e bandeja> | <ex.: computer use> | |

## Matriz de capacidades
| Ação necessária | Agente consegue? | Como / por que não |
|-----------------|------------------|--------------------|
| <ex.: clicar na janela de configurações> | ✅ | computer use |
| <ex.: falar no microfone> | ❌ requer humano | o agente não produz áudio |
| <ex.: pressionar atalho global> | ⚠️ | <explicar a dúvida> |

## Preparação e restauração
- Antes de testar: <ex.: fechar a instância de uso diário, backup de arquivos de configuração>
- Depois de testar: <ex.: restaurar backup, encerrar processos, desfazer alterações no sistema>

## Onde observar resultados
<ex.: tela, pasta de logs, arquivos gerados, um editor de texto aberto para receber texto digitado>

## Massa de testes disponível
<dados, arquivos ou contas de teste existentes e onde ficam; ou "nenhuma">

## Cuidados
O que um teste pode alterar fora do projeto ou no ambiente de uso real (configurações do usuário,
registro do sistema, inicialização automática, arquivos pessoais, serviços externos).

## Dúvidas em aberto
