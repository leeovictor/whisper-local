# Plano de testes: <ID> <título>

- Story: <caminho do arquivo da story>
- Gerado em: <data>
- Commit de referência: <hash do HEAD>
- Status: rascunho (aguardando revisão do QA)

## 1. Resumo
- Objetivo da story:
- Em escopo:
- Fora de escopo:

## 2. Dúvidas e premissas
| # | Dúvida | Resposta / premissa assumida |
|---|--------|------------------------------|

## 3. Análise de impacto
- Funcionalidades afetadas (ref. feature-map):
- Riscos de regressão:
- Docs do feature-map ou do ambiente possivelmente desatualizados:

## 4. Rastreabilidade
| Critério de aceite | Cenários |
|--------------------|----------|

## 5. Preparação do ambiente
Passos comuns a todos os cenários antes de iniciar a execução (ref. `docs/qa/test-environment.md`),
e como restaurar o ambiente ao final.

## 6. Cenários manuais

### CT-01 <título>
- Tipo: manual
- Prioridade: P1 | P2 | P3 (motivo)
- Executor: agente | humano | agente + humano
- Método: <ex.: computer use, navegador, observação de logs>
- Pré-condições: <estado exato do app e do sistema antes de começar>
- Massa de dados: <valores concretos>
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 |      |             |

- Resultado esperado final:
- Evidência a coletar: <o que observar/registrar: tela, trecho de log, arquivo>
- Limpeza: <como voltar ao estado inicial>

## 7. Testes exploratórios

### EX-01 <título>
- Executor: agente | humano | agente + humano
- Área e missão: Explorar <área> para descobrir <tipo de problema>
- Riscos e foco:
- Ideias e heurísticas: <ex.: interromper no meio, repetir rápido, trocar de janela, valores extremos>
- Tempo: <minutos>
- O que registrar: <comportamentos inesperados, passos para reproduzir, evidências>

## 8. Massa de testes
Dados necessários, onde obter ou como criar.

## 9. Atualizações de documentação
Quais documentos de `docs/qa/feature-map/` e de `docs/qa/test-environment.md` devem ser criados
ou atualizados após a entrega, e o quê.

## 10. Checklist de revisão do QA
- [ ] Cenários cobrem todos os critérios de aceite
- [ ] Prioridades fazem sentido
- [ ] Executor de cada cenário está correto
- [ ] Premissas validadas
- [ ] Massa de testes disponível
- [ ] Plano aprovado para execução
