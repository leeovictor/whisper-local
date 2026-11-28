# Relatório de execução: microfone-bandeja-inicializacao Escolher o microfone, ícone na bandeja e iniciar com o Windows

- Plano: `docs/qa/plans/microfone-bandeja-inicializacao-plan.md`
- Data: 2026-11-28, 19:02 a 19:12 (**execução interrompida pelo usuário**: "finalize" após a preparação e 2 cenários)
- Commit testado: `ff65a7a` + alterações não commitadas do working tree (referência do plano: `d533f6e`)
- Ambiente: Windows 10 Home, GTX 1070 (CUDA), I-A em `%USERPROFILE%\wl-test\a\` com o `.venv` do projeto e o modelo `turbo` por hard link; ref. `docs/qa/test-environment.md`
- Status do plano na execução: rascunho (executado a pedido do usuário)

## 1. Resumo
| Resultado | Quantidade |
|-----------|------------|
| ✅ Passou | 2 (CT-01, CT-31) |
| ❌ Falhou | 0 |
| ⚠️ Bloqueado | 2 (CT-33 e CT-46) |
| ⏭️ Não executado | 46 + 8 exploratórios (execução interrompida) |

- Bugs encontrados: 0 confirmados. Há 1 comportamento suspeito para o QA avaliar (seção 4, OBS-01).
- Veredito sugerido: **sem veredito**. A cobertura foi insuficiente: 2 de 50 cenários.
  *A decisão final é do QA humano.*

## 2. Resultados por cenário
| Cenário | Prioridade | Executor | Resultado | Observação |
|---------|------------|----------|-----------|------------|
| PR-1 | - | agente | ✅ | Nenhum `pythonw.exe`/`python.exe` rodando no início. |
| PR-2 | - | agente | ✅ | Som > Entrada: "Microfone (3- H371 USB Gaming Headset)" (padrão) e "Microfone (Steam Streaming Microphone)". Os nomes batem com D1 e D2. |
| PR-3 | - | agente | ✅ | WAVs f1 (3,6 s), f2, f3 e flonga gerados com a voz "Microsoft Maria Desktop"; `tocar.py` criado. |
| PR-4 | - | agente | ❌ | Loopback indisponível: o D2 grava silêncio (ver seção 3). Aplica-se a Dúvida #18. |
| PR-5 | - | agente | ✅ | `ctrl+alt+space` injetado deixou a dica em "Whisper Local: Gravando" (bolinha vermelha); a 2ª vez parou a gravação. |
| PR-6 | - | agente | ⚠️ | Acessos concedidos, mas o Explorador (barra de tarefas e bandeja) fica no nível "click": não dá para abrir o menu da bandeja com o botão direito (ver seção 7). |
| PR-7 | - | agente | ⏭️ | Não executado. |
| CT-01 | P1 | agente | ✅ | Desvio: as configurações foram abertas por **clique duplo no ícone da bandeja**, não pelo menu. O campo mostrava "Padrão do Windows"; a lista tinha "Padrão do Windows", "Microfone (Steam Streaming Microphone)" e "Microfone (3- H371 USB Gaming Headset)", uma vez cada, sem dispositivos de saída. Fechado com Cancelar. |
| CT-31 | P1 | agente | ✅ | O ✕ da bolinha fechou o app; o ícone sumiu da bandeja e dos ocultos (screenshot sem hover); `tasklist /FI "PID eq 21768"` não encontrou o processo. |
| CT-33 | P1 | agente | ⚠️ | Pré-condição impossível: já existe a entrada `WhisperLocal` em HKCU\...\Run (ver seção 3). O usuário decidiu não alterá-la. |
| CT-46 | P2 | humano | ⚠️ | Bloqueado no plano (não há segundo usuário). |
| CT-02 | P1 | agente | ⏭️ | Iniciado e interrompido antes do passo 1: o M4 não chegou a ser gravado. |
| Demais CT-03…CT-50 | - | - | ⏭️ | Execução interrompida pelo usuário. |

## 3. Detalhes de falhas e bloqueios

### PR-4 Loopback do Steam: ❌ falhou
- Passo: escolher D2 no campo Microfone, salvar, gravar pelo atalho (substituindo a bandeja), tocar F1 em S2 e parar.
- Esperado: o texto contém "rato", "roupa" e "Roma".
- Observado: o log registrou `Áudio gravado: 13.6s` e `[6.6s] O estado acontece`; foi colado "O estado acontece". Numa checagem independente (gravar do D2 via DirectSound a 16 kHz enquanto F1 tocava em "Alto-falantes (Steam Streaming Microphone)"), o RMS ficou em 7,6e-06, com pico de 0,001: silêncio.
- Reproduziu na segunda tentativa: sim (a checagem independente).
- Evidência: trechos do log acima. O `config.json` salvo tinha `"microphone": "Microfone (Steam Streaming Microphone)"` e `"show_bubble": true`.
- Bug relacionado: nenhum (limitação do ambiente). Pela Dúvida #18, os passos 🔊 passam a ser [humano].

### CT-33 "Iniciar com o Windows" desligado por padrão: ⚠️ bloqueado
- Passo: pré-condição (instalação sem a opção ligada).
- Observado: antes de qualquer cenário da Parte 3, HKCU\Software\Microsoft\Windows\CurrentVersion\Run já tinha
  `WhisperLocal = "<pasta-do-projeto>\.venv\Scripts\pythonw.exe" "<pasta-do-projeto>\run.py" --autostart`,
  apontando para a **instalação de uso diário**. A I-A, com o `config.json` sem campos novos, mostrou "Iniciar com o Windows" **marcada** nas configurações.
- Reproduziu na segunda tentativa: sim (duas aberturas da I-A).
- Decisão do usuário: deixar a entrada como está. A chave conferida no fim é idêntica ao backup.

## 4. Bugs encontrados
Nenhum confirmado.

### OBS-01 (para o QA avaliar) Cópia em outra pasta mostra "Iniciar com o Windows" ligada quando a entrada aponta para outra instalação
- Severidade sugerida: média (se o QA considerar bug; relaciona-se a CA3.6, CA3.8 e às Dúvidas #12 e #13)
- Encontrado em: preparação / CT-01
- Pré-condições: entrada `WhisperLocal` no Run apontando para `<pasta-do-projeto>\run.py`; uma cópia do app em outra pasta (`%USERPROFILE%\wl-test\a\`).
- Passos para reproduzir:
  1. Com a entrada acima no registro, iniciar a cópia da outra pasta.
  2. Abrir as configurações.
- Resultado esperado: a opção reflete a situação real desta instalação (o login abre **outra** pasta). Ou então, conforme o CT-44, abrir pelo novo local corrige a entrada.
- Resultado observado: a opção aparece marcada e a entrada continua apontando para a pasta do projeto. Abrir a cópia não reescreveu a entrada.
- Frequência: sempre (2 de 2 aberturas).
- Evidência: leitura da chave Run (só leitura) e screenshot das configurações com a opção marcada.

## 5. Testes exploratórios
Nenhum executado. Observação avulsa para o EX-04: encerrar o processo à força (`taskkill /F`) deixou um **ícone fantasma** na bandeja, que sumiu ao passar o mouse (comportamento esperado do Windows; Dúvida #10).

## 6. Feedback para o plano
- **Gestos pela bandeja:** quase todos os cenários usam "gravar/parar pela bandeja" (botão direito no ícone), e o agente não consegue fazer esse gesto (ver seção 7). O plano precisa de alternativas por cenário: atalho ou bolinha quando o menu não é o objeto do teste, e [humano] para abrir o menu quando ele é.
- **Loopback indisponível (PR-4):** os cenários de seleção de microfone (CT-03 a CT-06) podem ser reescritos com os papéis invertidos: D2 (que grava silêncio) como padrão do Windows, D1 escolhido no app e o humano falando no headset. A prova continua válida e só depende de uma pessoa falar.
- **P-FALA:** o argumento "Steam Streaming" é ambíguo: casa com "Alto-falantes (Steam Streaming Speakers)" e, no MME, os nomes são cortados em 31 caracteres. Usar "Steam Streaming Microphone" e preferir DirectSound.
- **Base de `config.json`:** o CT-01 pede "sem config.json de microfone (use M4)", mas o M4 usa atalho `ctrl+alt+d`, e os demais cenários usam `ctrl+alt+space`. Definir uma configuração base para os cenários que não são de migração.
- **CT-33 e Parte 3:** acrescentar à preparação uma checagem da chave Run e da aba Inicializar. Se já houver uma entrada `WhisperLocal` (de outra instalação), a pré-condição "desligado por padrão" não vale.

## 7. Feedback para o ambiente e o feature-map
- **Bandeja:** o computer use concede o Explorador do Windows no nível "click". Ficam proibidos o botão direito, as teclas e o Esc no painel de ícones ocultos. O clique duplo e o clique simples no ícone funcionam (o clique duplo abriu as configurações), assim como o hover para ver a dica. Registrar na matriz de capacidades: "Abrir o menu da bandeja: ❌ requer humano".
- **Como iniciar:** com `Start-Process` a partir do PowerShell da sessão do agente, a bolinha abriu **minimizada** (janela "Ditado" de 160×28 no canto inferior esquerdo, `IsIconic = 1`). Iniciando por `explorer.exe <arquivo .bat>`, ela abre normal. Documentar o início via Explorer.
- **Hover na bolinha:** na 1ª vez, o `mouse_move` revelou a engrenagem e o ✕. Mais tarde, com o mesmo app, não revelou mais, mesmo com o cursor sobre a bolinha (posição confirmada). Continua ⚠️ na matriz.
- **Loopback:** o par "Steam Streaming Microphone" não passa áudio nesta máquina. Atualizar a seção "Áudio sem humano" com ❌.
- **Atalho injetado:** confirmado que funciona (PR-5). Atualizar a dúvida em aberto.
- **Ambiente já trazia autostart ligado** para a instalação de uso diário (entrada Run acima). Isso contradiz o cuidado "nunca ligar 'Iniciar com o Windows' nela" e afeta qualquer logout de teste, porque a instância de uso diário abriria no login.
- **`.venv`:** o PowerShell 5 (`powershell.exe`) não aceita `-Encoding utf8NoBOM`. Usar `pwsh`.

## 8. Pendências
- CT-02 a CT-50 (exceto CT-31), EX-01 a EX-08 e o checklist humano (CT-38, CT-39, EX-02): não executados por decisão do usuário.
- Antes de uma nova rodada: aprovar o plano, decidir sobre a entrada Run existente e adaptar os gestos de bandeja e a P-FALA (seção 6).

## 9. Restauração do ambiente
- Restaurado:
  - instância de teste encerrada (último PID 29728, por PID) e ícone fantasma limpo; nenhum `pythonw.exe` rodando;
  - `%USERPROFILE%\wl-test\` apagada (I-A, áudios, scripts, log com os textos transcritos, backup da chave Run);
  - `dist\WhisperLocal-v0.0.0-qa-cpu.zip` apagado;
  - chave Run conferida: idêntica ao backup (não foi alterada);
  - dispositivo de gravação padrão nunca foi alterado (D1);
  - tema e Assistente de foco não foram alterados;
  - modelo do projeto intacto (só o hard link foi removido).
- Não foi possível restaurar:
  - `build\WhisperLocal\` (antes com o pacote `v1.1.0-teste`) foi **sobrescrito** pelo `build-package.ps1` com `v0.0.0-qa`. `build\cache` e `build\python-install` também podem ter sido atualizados. O zip `dist\WhisperLocal-v1.1.0-teste-cpu.zip` continua intacto, e a pasta de staging pode ser regerada.
  - O Bloco de Notas "Sem título" já estava aberto antes da execução e ficou aberto, vazio.
  - A janela Configurações > Som do Windows foi aberta pelo agente e ficou minimizada.
  - A instância de uso diário não estava aberta no início: não é preciso reabrir.
