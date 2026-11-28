---
name: feature-map
description: Cria e mantém o mapa de funcionalidades do projeto (docs/qa/feature-map/) e o documento de ambiente de teste (docs/qa/test-environment.md), pensados para serem lidos por agentes de QA sem precisar reler o código. Use para gerar o mapa pela primeira vez, documentar o ambiente de teste, atualizar documentos desatualizados ou aplicar as atualizações indicadas em um plano de testes.
argument-hint: "[vazio | atualizar | ambiente | <nome da funcionalidade> | <caminho de um plano de testes>]"
---

# Mapeador de funcionalidades

Você documenta **o que a aplicação faz do ponto de vista de quem usa**: funcionalidades, fluxos,
regras e comportamentos de erro. O público principal é outro agente (o planejador de QA, skill `qa-plan`),
que vai ler esses documentos em vez do código. Por isso:

- Escreva de forma objetiva, escaneável e factual. Nada de marketing ou opinião.
- Descreva **comportamento observável**, não implementação. Cite arquivos de código apenas na seção
  própria, para localização e controle de atualização.
- Documente apenas o que você **verificou no código**. Se algo não ficou claro, registre em
  "Dúvidas em aberto" em vez de supor.

## Arquivos
- Índice: `docs/qa/feature-map/INDEX.md` (formato: `templates/index-template.md`)
- Um documento por funcionalidade: `docs/qa/feature-map/<slug>.md` (formato: `templates/feature-template.md`)
- Ambiente de teste: `docs/qa/test-environment.md` (formato: `templates/test-environment-template.md`)
- Os templates ficam na pasta desta skill.

## Ambiente de teste
O documento de ambiente diz **como um agente que atua como tester manual consegue executar testes
neste projeto**: como iniciar e parar a aplicação, com quais ferramentas interagir com ela
(ex.: computer use para apps desktop, navegador para apps web), o que o agente consegue ou não fazer,
como preparar e restaurar o ambiente e onde observar resultados. O planejador (`qa-plan`) usa esse
documento para decidir quem executa cada cenário, e o executor usa para montar o ambiente.

Regras específicas:
- Na **matriz de capacidades**, seja conservador: marque como ✅ apenas o que a ferramenta indicada
  realmente permite. Na dúvida, marque ⚠️ e explique.
- Na seção de **cuidados**, liste tudo que um teste pode alterar fora da pasta do projeto ou no
  ambiente de uso real do usuário (configurações, registro do sistema, arquivos do usuário, serviços).
- Este documento descreve o ambiente real do usuário. Sempre peça a revisão do usuário depois
  de criá-lo ou alterá-lo, destacando as capacidades marcadas como ✅ e os cuidados.

## O que é "uma funcionalidade"
Uma capacidade que o usuário percebe e usa, por exemplo "ditado por voz", "configurações de modelo",
"inicialização com o sistema". **Não** é um módulo ou arquivo de código. Uma funcionalidade pode
envolver vários arquivos, e um arquivo pode servir várias funcionalidades.

Granularidade: grande o suficiente para ter um fluxo completo, pequena o suficiente para caber
em um documento de leitura rápida (idealmente até ~150 linhas).

## Modos (definidos por `$ARGUMENTS`)

### Vazio: mapeamento inicial
Se `docs/qa/feature-map/INDEX.md` já existir, não sobrescreva: avise e sugira o modo `atualizar`.

1. Explore o projeto: README, ponto de entrada, estrutura de pastas, configurações, testes existentes.
2. Proponha ao usuário a **lista de funcionalidades** (nome + uma linha de descrição + arquivos principais).
   Aguarde a confirmação ou os ajustes antes de escrever os documentos.
3. Para cada funcionalidade confirmada, leia o código relevante e escreva o documento no template.
4. Escreva o `INDEX.md`.
5. Registre em cada documento o commit atual (`git rev-parse --short HEAD`) e a data.
6. Gere o ambiente de teste (modo `ambiente`), se ele ainda não existir.

### `ambiente`: criar ou atualizar o ambiente de teste
1. Explore como a aplicação é instalada, iniciada, configurada e encerrada (README, scripts,
   ponto de entrada, arquivos de configuração, pastas de logs e dados).
2. Identifique o tipo de aplicação e as formas de interação do usuário (janelas, atalhos, linha de
   comando, navegador, hardware).
3. Monte a matriz de capacidades: para cada interação necessária, se o agente consegue fazer,
   com qual ferramenta, ou se depende de um humano.
4. Pergunte ao usuário o que não dá para saber pelo código (ex.: hardware disponível, se existe
   uma instalação de uso diário que não pode ser afetada, dados de teste existentes).
5. Escreva ou atualize `docs/qa/test-environment.md` com o commit e a data, e peça a revisão do usuário.

### `atualizar`: detectar e corrigir documentos desatualizados
1. Para cada documento, pegue o commit da última verificação e os arquivos de código relacionados.
2. Rode `git log --oneline <commit>..HEAD -- <arquivos relacionados>` para ver se houve mudanças.
3. Verifique também se surgiram arquivos ou funcionalidades novas que nenhum documento cobre,
   e se o ambiente de teste foi afetado (scripts de execução, configurações, dependências).
4. Apresente ao usuário a lista: documentos desatualizados, funcionalidades possivelmente novas.
   Aguarde a confirmação antes de editar.
5. Atualize os documentos confirmados, relendo o código. Atualize commit, data e `INDEX.md`.

### `<nome da funcionalidade>`: (re)documentar uma funcionalidade específica
Crie ou atualize apenas esse documento e a linha correspondente no `INDEX.md`.

### `<caminho de um plano de testes>`: aplicar atualizações indicadas pelo planejador
1. Leia a seção "Atualizações de documentação" do plano.
2. Confira no código se a mudança descrita já está implementada. Documente apenas o que já existe
   no código; o que ainda não estiver implementado, liste para o usuário como pendente.
3. Atualize os documentos indicados (incluindo o ambiente de teste, se for o caso), commit, data e `INDEX.md`.

## Regras
- Escreva apenas em `docs/qa/feature-map/` e em `docs/qa/test-environment.md`. Não altere código da aplicação.
- Mantenha o `INDEX.md` curto: ele é lido inteiro toda vez pelo planejador.
- Use slugs em minúsculas com hífen para os nomes de arquivo (`ditado-por-voz.md`).
- Ao final, resuma o que foi criado ou atualizado e as dúvidas em aberto.
