# Relatório de execução: <ID> <título>

- Plano: <caminho do plano>
- Data: <data e horário de início e fim>
- Commit testado: `<hash>` (referência do plano: `<hash>`)
- Ambiente: <resumo: SO, configurações relevantes, ref. `docs/qa/test-environment.md`>
- Status do plano na execução: aprovado | rascunho (executado a pedido do usuário)

## 1. Resumo
| Resultado | Quantidade |
|-----------|------------|
| ✅ Passou | |
| ❌ Falhou | |
| ⚠️ Bloqueado | |
| ⏭️ Não executado | |

- Bugs encontrados: <n> (<n> P1)
- Veredito sugerido: aprovar | aprovar com ressalvas | reprovar (motivo)
  *A decisão final é do QA humano.*

## 2. Resultados por cenário
| Cenário | Prioridade | Executor | Resultado | Observação |
|---------|------------|----------|-----------|------------|
| CT-01 | P1 | agente | ✅ | |

## 3. Detalhes de falhas e bloqueios

### CT-0X <título>: ❌ falhou | ⚠️ bloqueado
- Passo: <nº e ação>
- Esperado:
- Observado:
- Reproduziu na segunda tentativa: sim | não
- Evidência:
- Bug relacionado: BUG-0X

## 4. Bugs encontrados

### BUG-01 <título curto e descritivo>
- Severidade sugerida: crítica | alta | média | baixa
- Encontrado em: CT-0X | EX-0X
- Pré-condições:
- Passos para reproduzir:
  1.
- Resultado esperado:
- Resultado observado:
- Frequência: sempre | intermitente (<n de m tentativas>)
- Evidência:

## 5. Testes exploratórios

### EX-01 <título>
- Executor: agente | humano
- Tempo / esforço usado:
- O que foi explorado:
- Achados: <comportamentos inesperados, com ref. a bugs quando for o caso>
- Áreas não cobertas:

## 6. Feedback para o plano
Passos ambíguos, verificações impossíveis, pré-condições faltando, cenários que faltaram.

## 7. Feedback para o ambiente e o feature-map
Capacidades marcadas incorretamente, preparação ou restauração incompletas, documentos divergentes
do comportamento observado.

## 8. Pendências
Cenários não executados ou aguardando execução humana, e o motivo.

## 9. Restauração do ambiente
- Restaurado:
- Não foi possível restaurar:
