# QA

Documentação de apoio aos agentes de QA deste projeto.

| Caminho | Conteúdo | Quem escreve |
|---------|----------|--------------|
| `feature-map/` | Mapa das funcionalidades existentes (`INDEX.md` + um doc por funcionalidade) | skill `/feature-map` |
| `test-environment.md` | Como executar o app e o que o agente executor consegue ou não fazer nele | skill `/feature-map ambiente` + revisão humana |
| `plans/` | Planos de teste manuais e exploratórios gerados a partir de stories | skill `/qa-plan` |
| `runs/` | Relatórios de execução dos planos (resultados, evidências, bugs) | skill `/qa-run` |

As stories podem ficar em qualquer pasta (ex.: `docs/historias/`). O formato sugerido está em
`.claude/skills/qa-plan/templates/story-template.md`.

## Fluxo

1. `/feature-map`: gera o mapa e o ambiente de teste pela primeira vez (propõe a lista de
   funcionalidades antes de escrever). Revise o `test-environment.md`.
2. `/qa-plan <caminho da story>`: faz perguntas se precisar e gera `plans/<ID>-plan.md`.
3. QA revisa e ajusta o plano e muda o `Status` para `aprovado`.
4. `/qa-run <caminho do plano>`: prepara o ambiente, executa os cenários como tester manual, pede ajuda
   nos passos humanos, restaura o ambiente e gera `runs/<ID>-<data>.md`. O QA decide o veredito final.
5. Depois da entrega: `/feature-map <caminho do plano>` aplica as atualizações de documentação
   indicadas no plano. Periodicamente, `/feature-map atualizar` detecta documentos desatualizados.

Recomendado: rodar cada skill em uma sessão nova, com o modelo Opus.
