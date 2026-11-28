# Plano de testes: microfone-bandeja-inicializacao Escolher o microfone, ícone na bandeja e iniciar com o Windows

- Story: `docs/historias/microfone-bandeja-inicializacao.md`
- Gerado em: 2026-11-28
- Commit de referência: `d533f6e` (story ainda sem branch/PR; executar no commit da entrega)
- Status: rascunho (aguardando revisão do QA). **CA1.8 bloqueado** por contradição (ver Dúvidas #4).

## 1. Resumo
- Objetivo da story: permitir escolher o microfone usado nas gravações, controlar o app por um ícone na
  área de notificação do Windows (com a opção de esconder a bolinha) e abrir o app sozinho no login do
  usuário, sem pedir administrador, no pacote pronto (zip da Release) e na instalação pelo `setup.bat`.
- Em escopo:
  - Parte 1: campo **Microfone** nas configurações, "Padrão do Windows", escolha lembrada, microfone
    desconectado/reconectado, nenhum microfone.
  - Parte 2: ícone na bandeja com dica de estado, aparência que muda ao gravar, menu do botão direito
    (Gravar/Parar, Cancelar, Mostrar bolinha, Configurações…, Iniciar com o Windows, Sair), clique duplo,
    opção "Mostrar bolinha na tela", saída sem ícone fantasma.
  - Parte 3: opção "Iniciar com o Windows" (desligada por padrão), situação real, preferências respeitadas
    no login, sem roubar o foco, uma instância só, pasta movida, README.
  - Migração: quem atualiza não perde configurações e recebe os padrões novos.
- Fora de escopo: medidor de volume / "testar microfone"; ajuste de volume ou ganho; notificações do Windows
  para eventos não descritos na story; mudanças visuais além das novas opções. Também fora deste plano:
  testes automatizados (item da Definição de pronto que cabe ao desenvolvimento/CI).

## 2. Dúvidas e premissas
| # | Dúvida | Resposta / premissa assumida |
|---|--------|------------------------------|
| 1 | Onde aparece o aviso de "microfone escolhido não encontrado" e de "nenhum microfone" (CA1.5, CA1.7) com a bolinha escondida? (dúvida 2 da story) | **Respondido:** notificação do Windows (toast/balão). Premissa: aparece também com a bolinha visível. Testar com "Assistente de foco" desligado; ligado, só no exploratório. |
| 2 | Ao tentar abrir uma 2ª cópia, a cópia aberta mostra a bolinha ou abre as configurações? (dúvida 3 da story) | **Respondido:** mostra a bolinha. Se ela estava escondida, volta a aparecer e a preferência passa a "mostrar" (marcada no menu e nas configurações, e lembrada). |
| 3 | Com "Iniciar com o Windows" ligado e boas-vindas nunca concluída, o que acontece no login? (dúvida 4 da story) | **Respondido:** a tela de boas-vindas abre no login sem roubar o foco, e a dica da bandeja mostra "Escolha um modelo". |
| 4 | CA1.8 / R1.6: trocar o microfone com as configurações abertas não interromperia a gravação, mas hoje abrir as configurações cancela o ditado (`cancelamento.md`). | **Respondido:** abrir as configurações **continua cancelando** o ditado (pela bolinha ou pela bandeja). O CA1.8 é contraditório e fica **bloqueado** até o PO revisar; R1.6 não tem efeito prático. O CT-13 verifica o comportamento mantido. |
| 5 | Clique simples no ícone da bandeja (dúvida 1 da story). | Premissa: não faz nada. A story diz que só o clique duplo e o botão direito têm ação. |
| 6 | CA1.4: o título fala em "configurações já abertas", o "Dado" diz fechadas. | Premissa: vale o corpo. Conectar com a janela aberta fica no exploratório EX-01. |
| 7 | O que o campo Microfone mostra quando o escolhido está desconectado? Salvar outras configurações nesse momento perde a escolha? | Premissa: a escolha não pode ser perdida, inclusive ao salvar outras opções. Como o campo exibe isso não está definido: registrar. |
| 8 | Dica da bandeja no estado de erro (falha ao baixar/carregar) não está em R2.2. | Premissa: não pode dizer "Pronto". Registrar o texto para o QA validar. |
| 9 | O que faz **Gravar** no menu na 1ª execução e no estado de erro? | Premissa: o mesmo que o clique na bolinha (abre boas-vindas / tenta recarregar) ou fica desabilitado. Nos dois casos, não pode começar a gravar. |
| 10 | R2.11 "por qualquer caminho" inclui encerrar o processo à força? | Premissa: inclui Sair, ✕ e sair do Windows. Encerrar à força pode deixar ícone fantasma (limitação do Windows): só exploratório (EX-04). |
| 11 | R3.6 "aparece logo" não tem limite numérico. | Premissa: o ícone (e a bolinha, se configurada) aparece antes de o modelo terminar de carregar. Medir e registrar; o QA define limite. |
| 12 | "Uma instância só" vale entre pastas diferentes? | Premissa: sim, uma por usuário (atalhos globais conflitariam). Só exploratório (EX-06). |
| 13 | CA3.8 (pasta movida) na instalação pelo `setup.bat`. | Premissa: verificado com o pacote. Mover a pasta do setup pode quebrar o ambiente Python (limitação anterior): só exploratório. |
| 14 | Quais dispositivos entram na lista? | Premissa: os dispositivos de entrada ativos de Configurações > Sistema > Som > Entrada. Desabilitados não aparecem. O microfone virtual do Steam conta como microfone. |
| 15 | Várias tentativas seguidas sem microfone geram vários avisos? | Premissa: pode haver um aviso por tentativa. O app não pode travar nem ficar preso em "Gravando". |
| 16 | Hardware. Você disse que há Windows 11 e 2+ microfones físicos; `test-environment.md` lista só Windows 10, o headset USB H371 e o par virtual "Steam Streaming Microphone". | Premissa: o agente usa o H371 (D1) e o microfone virtual do Steam (D2) como os dois microfones. O 2º microfone físico e o Windows 11 ficam para a rodada humana (seção 5, R-HUM). |
| 17 | Conta sem administrador e segundo usuário. | Não existem. A conta padrão (M7) precisa ser criada para a rodada humana (Definição de pronto). O CT-46 fica **bloqueado** até existir um segundo usuário. |
| 18 | O loopback do Steam (tocar em S2 e gravar por D2) não foi verificado. Com a escolha de microfone, ele passa a funcionar sem trocar o padrão do Windows. | Premissa: verificar na preparação (PR-4). Se falhar, os passos marcados com 🔊 viram **[humano]**: falar a frase num microfone escolhido. |
| 19 | Não foi verificado se o app reage a atalhos injetados pelo computer use. | Premissa: verificar na preparação (PR-5). Se falhar, os passos marcados com ⌨️ viram **[humano]**: apertar o atalho. |
| 20 | O agente não consegue sair do Windows e entrar de novo (encerraria a própria sessão). | Os passos de logout/login e o que se observa logo após o login são **[humano]**. O agente prepara antes e confere depois, quando retomado. |
| 21 | CA3.7 fala do atalho da Área de Trabalho, mas o ambiente proíbe criar atalho (a Área de Trabalho fica no OneDrive). | Premissa: a 2ª abertura é feita pelo `Whisper Local.bat` da mesma instalação, que é o que o atalho executa. O clique duplo num atalho de verdade fica opcional para o humano. |
| 22 | Nome da entrada na aba Inicializar do Gerenciador de Tarefas. | Premissa: "Whisper Local". Registrar o nome real. |
| 23 | A instalação de uso diário (pasta do projeto, versão anterior) não tem proteção de instância única. | Ela **precisa estar fechada** durante todos os testes. Nunca ligar "Iniciar com o Windows" nela. |

## 3. Análise de impacto
- Funcionalidades afetadas (ref. feature-map):
  - `configuracoes.md`: três controles novos (Microfone, Mostrar bolinha na tela, Iniciar com o Windows).
  - `config-e-cli.md`: campos novos no `config.json` e migração de configs antigos.
  - `ditado-por-voz.md`: a gravação deixa de ser sempre pelo microfone padrão; falhas de microfone passam a ter aviso.
  - `bolinha-flutuante.md`: deixa de ser a única forma de controle; pode ser escondida; reaparece com a 2ª instância.
  - `cancelamento.md`: novo caminho (Cancelar no menu da bandeja); abrir configurações pela bandeja também cancela.
  - `primeira-execucao.md`: dica "Escolha um modelo"; boas-vindas também no login.
  - `modelos.md`: dicas "Carregando modelo" e "Baixando modelo (NN%)".
  - `instalacao-e-pacote.md`: inicialização automática nos dois tipos de instalação; desinstalação (desligar antes).
- Riscos de regressão:
  - Menu da bandeja tirar o foco do campo de destino → texto colado no lugar errado (CT-20).
  - Duas cópias abertas → texto colado em dobro (CT-42).
  - Config antigo perder campos ao ser regravado com os campos novos (CT-02).
  - Processo ou ícone fantasma após Sair/✕ (CT-30, CT-32).
  - Escolher dispositivo quebrar a gravação pelo "Padrão do Windows" (CT-05, CT-48).
  - App roubar o foco ou atrasar o login (CT-38, CT-39); inicialização apontando para pasta antiga (CT-44).
  - Janela de configurações maior não caber na tela (EX-03).
- Docs do feature-map ou do ambiente possivelmente desatualizados:
  - Feature-map: nenhum desatualizado em relação ao `HEAD` (`d533f6e`). Após a entrega ficam incorretas estas afirmações:
    `ditado-por-voz.md` ("Nenhum destes casos tem aviso visual", "direto do microfone padrão do sistema"),
    `bolinha-flutuante.md` ("Única janela permanente do app") e `instalacao-e-pacote.md` ("desinstalar = apagar pasta e atalho").
  - `test-environment.md`: afirma que o app "não tem opção para escolher" o microfone e que não há proteção contra
    duas instâncias, o que muda com esta entrega. Não cobre bandeja, notificações, Gerenciador de Tarefas,
    login/logout nem a limpeza da inicialização automática. Diverge do que você informou sobre o hardware (Dúvidas #16). Ver seção 9.

## 4. Rastreabilidade
| Critério de aceite | Cenários |
|--------------------|----------|
| CA1.1 lista de microfones | CT-01, CT-15 |
| CA1.2 gravar pelo microfone escolhido | CT-03, CT-04 |
| CA1.3 escolha lembrada | CT-06 |
| CA1.4 microfone conectado | CT-07 |
| CA1.5 microfone escolhido desconectado | CT-08, CT-09, CT-10 |
| CA1.6 microfone escolhido reconectado | CT-11 |
| CA1.7 nenhum microfone | CT-12 |
| CA1.8 troca durante a gravação | **Bloqueado** (Dúvidas #4); comportamento mantido em CT-13 |
| CA2.1 ícone presente | CT-16 |
| CA2.2 estado no ícone | CT-18 |
| CA2.3 gravar pelo menu | CT-20 |
| CA2.4 esconder a bolinha pelo menu | CT-22 |
| CA2.5 usar com a bolinha escondida | CT-23 |
| CA2.6 cancelar com a bolinha escondida | CT-24, CT-25 |
| CA2.7 preferência lembrada | CT-26 |
| CA2.8 mostrar de novo na mesma posição | CT-27 |
| CA2.9 configurações pela bandeja | CT-28 |
| CA2.10 sair | CT-29, CT-30 |
| CA2.11 sair pela bolinha | CT-31 |
| CA2.12 primeira execução | CT-32 |
| CA3.1 ligar | CT-34 |
| CA3.2 desligar | CT-35 |
| CA3.3 padrão desligado | CT-33 |
| CA3.4 preferências respeitadas | CT-36, CT-37 |
| CA3.5 não rouba o foco | CT-38 |
| CA3.6 situação real | CT-40, CT-41 |
| CA3.7 uma instância só | CT-42, CT-43 |
| CA3.8 pasta movida | CT-44 |
| CA3.9 dois tipos de instalação | CT-33, CT-34 (cada um executado em I-PKG e I-SETUP) |
| R1.3 Padrão do Windows na hora da gravação | CT-05 |
| R1.4 nome do Windows, uma vez só | CT-01, CT-15 |
| R1.7 trocar só o microfone não recarrega | CT-14 |
| R2.2 estados na dica / R2.3 ícone ao gravar | CT-16, CT-17, CT-18, CT-21, CT-32 |
| R2.4 itens do menu | CT-19, CT-21 |
| R2.6 opção sincronizada | CT-22 |
| R2.10 Sair descarta gravação / R2.11 sem ícone fantasma | CT-30 / CT-29, CT-31 |
| R3.1 os dois controles mostram o mesmo valor | CT-34, CT-35 |
| R3.2 só o usuário atual, sem admin | CT-34 (sem UAC; conta padrão na rodada R-HUM), CT-46 |
| R3.6 login rápido | CT-39 |
| R3.9 README | CT-47 |
| Dúvida #2 (preferência após a 2ª instância) / Dúvida #3 (login sem modelo) | CT-43 / CT-45 |
| Definição de pronto: migração | CT-02, CT-50 |
| Regressão (ditado, cancelamento, configurações) | CT-13, CT-48, CT-49 |

## 5. Preparação do ambiente
Referência: `docs/qa/test-environment.md` (ler antes). Resumo do que vale para este plano:

**Instalações de teste** (nunca usar a pasta do projeto). A pasta base é `%USERPROFILE%\wl-test\`, fora do scratchpad,
porque precisa sobreviver ao logout e ao login.
| Nome | O que é | Como montar |
|------|---------|-------------|
| I-A | Código da entrega | Opção A do ambiente: copiar `run.py`, `icon.ico`, `whisper_local\` (e `README.md`) do commit da entrega para `%USERPROFILE%\wl-test\a\`; modelo por hard link. Iniciar com `...\whisper-local\.venv\Scripts\pythonw.exe %USERPROFILE%\wl-test\a\run.py`, em segundo plano; anotar o PID. |
| I-PKG | Pacote portátil da entrega | zip de `dist\` gerado no commit da entrega (conferir `VERSION.txt`), descompactado em `%USERPROFILE%\wl-test\pkg\`. Iniciar por `Whisper Local.bat`. **Não** rodar `Criar atalho.bat`. |
| I-SETUP | Instalação pelo setup | Cópia do repositório da entrega em `%USERPROFILE%\wl-test\setup\`; rodar `setup.bat -NoShortcut -Model tiny` (vários GB). Iniciar por `Whisper Local.bat`. |

Use I-A, salvo quando o cenário indicar outra instalação. Para a Parte 3, use I-PKG e I-SETUP.

**Dispositivos** (anotar os nomes exatos no PR-2):
- D1 = "Microfone (3- H371 USB Gaming Headset)": headset físico, padrão de gravação do Windows.
- D2 = "Microfone (Steam Streaming Microphone)": microfone virtual.
- S2 = "Alto-falantes (Steam Streaming Microphone)": saída virtual que alimenta o D2.

**Procedimento P-FALA (🔊)**: "falar Fx" significa rodar
`...\whisper-local\.venv\Scripts\python.exe %USERPROFILE%\wl-test\tools\tocar.py %USERPROFILE%\wl-test\audio\fx.wav "Steam Streaming"`
(toca o WAV em S2; ver M2). Só é captado se o app estiver gravando pelo D2. Se o PR-4 falhar, o passo vira
**[humano]**: falar a frase num microfone físico escolhido no app.

**Gestos de gravação**:
- "Gravar pela bandeja": botão direito no ícone → **Gravar**. "Parar pela bandeja": botão direito → **Parar**.
- "Gravar pelo atalho" (⌨️): `ctrl+alt+space` via computer use `key`. Se o PR-5 falhar, o passo vira **[humano]**.
- O ícone da bandeja pode estar em "Mostrar ícones ocultos" (seta **^**). Isso não reprova nada.

**Checagens de preparação (antes de qualquer cenário)**
| # | Ação | Verificação |
|---|------|-------------|
| PR-1 | Conferir `tasklist /FI "IMAGENAME eq pythonw.exe"` e `python.exe`. Se a instância de uso diário estiver aberta, pedir ao usuário que a feche pelo ✕. | Nenhum processo do Whisper Local rodando. |
| PR-2 | Abrir Configurações > Sistema > Som > Entrada (`ms-settings:sound`) e anotar os nomes dos dispositivos de entrada e o padrão. | Existem D1 e D2; D1 é o padrão. Anotar os nomes reais (substituem os da lista acima). |
| PR-3 | Gerar os WAVs de M2 e criar `tocar.py` (M2). | Os arquivos `f1.wav`…`flonga.wav` existem e têm alguns segundos cada. |
| PR-4 | Montar I-A e abrir; escolher **D2** no campo Microfone e salvar; abrir o Bloco de Notas e clicar nele; gravar pela bandeja; 🔊 falar F1; parar pela bandeja. | O texto colado contém "rato", "roupa" e "Roma". Se não contiver: loopback indisponível; registrar e aplicar Dúvidas #18. |
| PR-5 | Com o Bloco de Notas em foco, pressionar ⌨️ `ctrl+alt+space`; esperar 2 s; pressionar de novo. | O ícone e a dica entram em "Gravando" e depois saem. Se não: atalho injetado indisponível; aplicar Dúvidas #19. |
| PR-6 | Pedir acesso do computer use a: Whisper Local (python/pythonw), Bloco de Notas, Explorador do Windows (barra de tarefas e bandeja), Gerenciador de Tarefas, Configurações e Painel de Controle de Som. | Acessos concedidos. |
| PR-7 | Desligar o Assistente de foco (Central de ações). Mudar configuração do sistema: **pedir permissão**. | Notificações visíveis. |

**Regras durante a execução**
- Antes de cada **Parar**, garantir o foco no Bloco de Notas (o Ctrl+V vai para a janela em foco).
- Mudanças de configuração do Windows (dispositivo padrão, desativar/renomear dispositivo, aba Inicializar) exigem
  **permissão do usuário** e são desfeitas na limpeza do cenário.
- Ao terminar um cenário que ligou "Iniciar com o Windows", desligue a opção **antes** de fechar ou apagar a instalação.

**Rodada humana (R-HUM, Definição de pronto)**: repetir todos os cenários P1 numa **conta padrão sem administrador** (M7)
no Windows 10 e no Windows 11, e os P1 da Parte 1 também com um **2º microfone físico** no lugar do D2.
Os da Parte 1 e da Parte 3 devem ser repetidos em I-PKG e I-SETUP.

**Restauração ao final**
1. Em cada instalação de teste: desligar "Iniciar com o Windows" e fechar pelo **Sair**. Conferir pelo PID que não ficou processo.
2. Gerenciador de Tarefas > Inicializar: não há entrada do Whisper Local apontando para `%USERPROFILE%\wl-test\`.
3. D1 volta a ser o padrão de gravação; D1 e D2 habilitados e com os nomes originais; headset conectado.
4. Fechar o Bloco de Notas sem salvar; Assistente de foco como estava.
5. Apagar `%USERPROFILE%\wl-test\`: contém logs com os textos ditados.
6. Avisar o usuário para reabrir a instância de uso diário.

## 6. Cenários manuais

### Parte 1: escolha do microfone

### CT-01 Lista de microfones mostra "Padrão do Windows" e cada microfone uma vez
- Tipo: manual
- Prioridade: P1 (base da Parte 1; duplicatas são um risco conhecido em listas de áudio do Windows)
- Executor: agente
- Método: computer use
- Pré-condições: I-A sem `config.json` de microfone (use M4); D1 e D2 ativos; app pronto.
- Massa de dados: nomes de D1/D2 do PR-2.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Abrir as configurações do app (botão direito no ícone → **Configurações…**). | A janela "Configurações" abre e tem o campo **Microfone**. |
  | 2 | Olhar o valor atual do campo. | Mostra "Padrão do Windows". |
  | 3 | Abrir a lista do campo Microfone. | A primeira opção é "Padrão do Windows". |
  | 4 | Ler as demais opções. | D1 e D2 aparecem **uma vez cada**, com os nomes completos anotados no PR-2. |
  | 5 | Procurar dispositivos de saída (ex.: "Alto-falantes (Steam Streaming Microphone)"). | Não aparecem. |
  | 6 | Fechar a lista e clicar em **Cancelar**. | A janela fecha; nada muda. |
- Resultado esperado final: a lista tem exatamente "Padrão do Windows", D1 e D2, sem repetição.
- Evidência a coletar: screenshot da lista aberta; screenshot de Som > Entrada.
- Limpeza: nenhuma.

### CT-02 Quem atualiza mantém as configurações e recebe os padrões novos
- Tipo: manual
- Prioridade: P1 (Definição de pronto; perder atalhos ou modelo afeta todos os usuários atuais)
- Executor: agente
- Método: computer use + leitura do `config.json`
- Pré-condições: I-A fechada; `config.json` de M4 copiado para `%USERPROFILE%\wl-test\a\`; modelo `turbo` presente por hard link.
- Massa de dados: M4.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Iniciar I-A. | A bolinha aparece perto de x=100, y=500 (posição de M4) e o ícone aparece na bandeja. Nenhum download começa (a dica não mostra "Baixando"). |
  | 2 | Esperar a dica do ícone mostrar "Pronto"; abrir **Configurações…**. | Atalhos `ctrl+alt+d` / `f8` e modelo `turbo` selecionado. |
  | 3 | Ler os campos novos. | Microfone = "Padrão do Windows"; "Mostrar bolinha na tela" marcada; "Iniciar com o Windows" desmarcada. |
  | 4 | Clicar em **Salvar** sem mudar nada; abrir o `config.json`. | O arquivo mantém `hotkey`, `cancel_hotkey`, `model`, `language`, `restore_clipboard_delay` e `position` de M4. |
  | 5 | Sair pela bandeja; iniciar de novo; abrir **Configurações…**. | Mesmos valores dos passos 2 e 3; a bolinha na mesma posição. |
- Resultado esperado final: nada de M4 se perde e os campos novos assumem os padrões da story.
- Evidência a coletar: screenshots dos passos 1 a 3; cópia do `config.json` antes e depois.
- Limpeza: Sair; apagar o `config.json` de teste.

### CT-03 Grava pelo microfone escolhido, não pelo padrão do Windows
- Tipo: manual
- Prioridade: P1 (objetivo central da Parte 1)
- Executor: agente (🔊 depende do PR-4)
- Método: computer use + P-FALA
- Pré-condições: I-A pronta; D1 é o padrão do Windows; Bloco de Notas aberto e vazio.
- Massa de dados: F1.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Em **Configurações…**, escolher D2 no campo Microfone e clicar em **Salvar**. | A janela fecha; a dica volta a "Pronto" sem passar por "Carregando modelo". |
  | 2 | Clicar no Bloco de Notas; gravar pela bandeja. | A dica mostra "Gravando". |
  | 3 | 🔊 Falar F1. | A dica continua "Gravando" durante a fala. |
  | 4 | Clicar no Bloco de Notas; parar pela bandeja. | A dica passa por "Transcrevendo" e volta a "Pronto". |
  | 5 | Ler o Bloco de Notas. | O texto contém "rato", "roupa" e "Roma". |
- Resultado esperado final: com o padrão do Windows em D1, o app gravou pelo D2 escolhido.
- Evidência a coletar: screenshot do Bloco de Notas; linha do texto transcrito no log.
- Limpeza: apagar o texto do Bloco de Notas; voltar Microfone para "Padrão do Windows".

### CT-04 Microfone escolhido sem fala não capta o que vai para outro microfone
- Tipo: manual
- Prioridade: P2 (controle negativo do CT-03: prova que a escolha muda o dispositivo gravado)
- Executor: agente
- Método: computer use + P-FALA + log
- Pré-condições: I-A pronta; D1 padrão; ninguém falando perto do headset; Bloco de Notas vazio.
- Massa de dados: F2.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Em **Configurações…**, escolher D1 e salvar. | Microfone = D1. |
  | 2 | Clicar no Bloco de Notas; gravar pela bandeja; 🔊 falar F2 (vai para o D2); parar pela bandeja. | A dica passa por "Gravando", "Transcrevendo" e "Pronto". |
  | 3 | Ler o Bloco de Notas e o log. | Não aparece "pratos", "trigo" nem "tigres"; o log mostra "Nada reconhecido" ou um texto sem essas palavras. |
- Resultado esperado final: o áudio enviado ao D2 não é transcrito quando D1 está escolhido.
- Evidência a coletar: screenshot do Bloco de Notas; trecho do log.
- Limpeza: Microfone = "Padrão do Windows".

### CT-05 "Padrão do Windows" acompanha a troca do padrão sem reiniciar
- Tipo: manual
- Prioridade: P1 (R1.3; é o comportamento de quem não mexe na opção)
- Executor: agente (com permissão para trocar o dispositivo padrão do Windows)
- Método: computer use + P-FALA
- Pré-condições: I-A pronta com Microfone = "Padrão do Windows"; D1 padrão; Bloco de Notas vazio.
- Massa de dados: F1, F2.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Gravar pela bandeja; 🔊 falar F1; parar pela bandeja. | Não aparecem "rato", "roupa" nem "Roma" (gravou pelo D1). |
  | 2 | Sem fechar o app, em Som > Entrada, escolher D2 como dispositivo padrão. | Som > Entrada mostra D2 como padrão. |
  | 3 | Gravar pela bandeja; 🔊 falar F2; parar pela bandeja. | O texto contém "pratos", "trigo" e "tigres". |
- Resultado esperado final: a gravação seguinte usou o novo padrão, sem reiniciar o app.
- Evidência a coletar: screenshots de Som > Entrada e do Bloco de Notas.
- Limpeza: D1 de volta como padrão.

### CT-06 Escolha do microfone lembrada entre execuções
- Tipo: manual
- Prioridade: P1 (CA1.3)
- Executor: agente
- Método: computer use + P-FALA
- Pré-condições: I-A pronta; D1 padrão.
- Massa de dados: F3.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Escolher D2 em **Configurações…** e salvar. | Microfone = D2. |
  | 2 | Sair pela bandeja. | O ícone some; o processo (PID) terminou. |
  | 3 | Iniciar I-A; esperar "Pronto"; abrir **Configurações…**. | O campo Microfone mostra D2. |
  | 4 | Cancelar; gravar pela bandeja; 🔊 falar F3; parar. | O texto contém "céu", "azul" e "nuvens". |
- Resultado esperado final: a escolha continua valendo após reabrir.
- Evidência a coletar: screenshot do campo após reabrir; texto colado.
- Limpeza: Microfone = "Padrão do Windows".

### CT-07 Microfone conectado com o app aberto aparece sem reiniciar
- Tipo: manual
- Prioridade: P2 (CA1.4; conveniência, não impede a gravação)
- Executor: agente + humano
- Método: computer use
- Pré-condições: I-A pronta; configurações fechadas.
- Massa de dados: D1 (headset USB).
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | **[humano]** Desconectar o headset H371. | Som > Entrada não mostra mais o D1. |
  | 2 | Abrir **Configurações…** e a lista Microfone; fechar com **Cancelar**. | O D1 não está na lista. |
  | 3 | **[humano]** Conectar o headset de novo. | Som > Entrada volta a mostrar o D1. |
  | 4 | Abrir **Configurações…** e a lista Microfone. | O D1 aparece uma vez, sem reiniciar o app. |
- Resultado esperado final: o microfone conectado aparece na próxima abertura das configurações.
- Evidência a coletar: screenshots das listas dos passos 2 e 4.
- Limpeza: Cancelar; conferir que D1 é o padrão do Windows.

### CT-08 Microfone escolhido desconectado: grava pelo padrão e avisa (bolinha visível)
- Tipo: manual
- Prioridade: P1 (CA1.5; caso comum com headset USB)
- Executor: agente + humano
- Método: computer use + P-FALA
- Pré-condições: I-A pronta; bolinha visível; Microfone = D1 salvo; Bloco de Notas vazio.
- Massa de dados: F1.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | **[humano]** Desconectar o headset H371. | Som > Entrada mostra o D2 como padrão (se não mostrar, escolher D2 como padrão, com permissão). |
  | 2 | Clicar no Bloco de Notas; gravar pela bandeja. | Aparece uma notificação do Windows dizendo que o microfone escolhido não foi encontrado e que o padrão está sendo usado; a dica mostra "Gravando". |
  | 3 | 🔊 Falar F1; clicar no Bloco de Notas; parar pela bandeja. | O texto contém "rato", "roupa" e "Roma" (gravou pelo padrão). |
- Resultado esperado final: a gravação não falha; usa o padrão e avisa.
- Evidência a coletar: screenshot da notificação (ou da Central de ações); texto colado.
- Limpeza: manter o headset desconectado se o próximo for o CT-09; senão, **[humano]** reconectar e voltar D1 como padrão.

### CT-09 Aviso de microfone não encontrado com a bolinha escondida
- Tipo: manual
- Prioridade: P1 (dúvida 2 da story; sem bolinha, o aviso é o único sinal)
- Executor: agente + humano
- Método: computer use + P-FALA
- Pré-condições: como no fim do CT-08 (headset desconectado, Microfone = D1, D2 padrão); bolinha escondida pelo menu.
- Massa de dados: F2.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Clicar no Bloco de Notas; gravar pela bandeja. | A notificação do Windows aparece; a bolinha **não** aparece; o ícone fica com a aparência de "Gravando". |
  | 2 | 🔊 Falar F2; parar pela bandeja. | O texto contém "pratos", "trigo" e "tigres". |
- Resultado esperado final: o aviso fica visível sem a bolinha.
- Evidência a coletar: screenshot da notificação com a tela sem bolinha.
- Limpeza: mostrar a bolinha; manter o estado para o CT-10.

### CT-10 Escolha mantida ao salvar outras configurações com o microfone desconectado
- Tipo: manual
- Prioridade: P2 (CA1.5 "a escolha continua salva"; Dúvidas #7)
- Executor: agente + humano
- Método: computer use + leitura do `config.json`
- Pré-condições: headset desconectado; Microfone = D1 salvo.
- Massa de dados: atalho de cancelar `f8`.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Abrir **Configurações…**. | Registrar o que o campo Microfone mostra (Dúvidas #7). Ele não pode ter trocado para outro microfone ou para "Padrão do Windows" sem ação do usuário. |
  | 2 | Alterar só o atalho de cancelar para `f8` (⌨️ na captura) e clicar em **Salvar**. | A janela fecha sem erro. |
  | 3 | Abrir o `config.json`. | O microfone salvo continua sendo o D1. |
- Resultado esperado final: a escolha do headset sobrevive a salvar outras opções.
- Evidência a coletar: screenshot do campo; `config.json`.
- Limpeza: atalho de cancelar de volta para `esc` (no CT-11 ou ao final).

### CT-11 Microfone escolhido reconectado volta a ser usado sozinho
- Tipo: manual
- Prioridade: P1 (CA1.6)
- Executor: agente + humano
- Método: computer use
- Pré-condições: fim do CT-10 (Microfone = D1, headset desconectado).
- Massa de dados: F3 falada por uma pessoa.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | **[humano]** Reconectar o headset. | O D1 aparece em Som > Entrada. |
  | 2 | Se o Windows voltar o padrão para o D1, escolher D2 como padrão (com permissão), para o teste distinguir os dois. | Som > Entrada mostra D2 como padrão. |
  | 3 | Sem abrir as configurações, clicar no Bloco de Notas e gravar pela bandeja. | Nenhuma notificação de "não encontrado" aparece; a dica mostra "Gravando". |
  | 4 | **[humano]** Falar no headset: "hoje o céu está azul e sem nuvens". Parar pela bandeja. | O texto contém "céu", "azul" e "nuvens". |
- Resultado esperado final: o app volta ao headset sem mexer nas configurações.
- Evidência a coletar: screenshot do Bloco de Notas; ausência de notificação.
- Limpeza: D1 como padrão; Microfone = "Padrão do Windows"; atalho de cancelar = `esc`.

### CT-12 Nenhum microfone disponível
- Tipo: manual
- Prioridade: P1 (CA1.7; hoje é um erro silencioso, só no log)
- Executor: agente + humano
- Método: computer use
- Pré-condições: I-A pronta; bolinha visível; Microfone = "Padrão do Windows".
- Massa de dados: nenhuma.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | **[humano]** Desconectar o headset e desabilitar o D2 (Painel de Controle de Som > Gravação > Desabilitar). | Som > Entrada não lista nenhum dispositivo de entrada. |
  | 2 | Gravar pela bandeja. | A gravação não começa (ou volta na hora): aparece uma notificação dizendo que nenhum microfone foi encontrado. |
  | 3 | Observar a bolinha e a dica. | A bolinha volta ao estado pronto e a dica mostra "Pronto". |
  | 4 | Clicar na bolinha. | Mesma notificação; volta a "Pronto". |
  | 5 | ⌨️ Pressionar o atalho de gravar. | Mesma notificação; volta a "Pronto"; o app continua respondendo (o menu da bandeja abre). |
  | 6 | **[humano]** Reconectar o headset. Gravar pela bandeja e parar logo depois. | A gravação começa normalmente, sem reiniciar o app. |
- Resultado esperado final: sem microfone, nada trava e o aviso é claro; com o microfone de volta, tudo funciona.
- Evidência a coletar: screenshots das notificações e dos estados.
- Limpeza: **[humano]** habilitar o D2; D1 como padrão.

### CT-13 Abrir as configurações durante a gravação continua cancelando; o microfone novo vale na próxima
- Tipo: manual
- Prioridade: P2 (regressão de `cancelamento.md` mantida por decisão; CA1.8 bloqueado)
- Executor: agente
- Método: computer use + P-FALA
- Pré-condições: I-A pronta; Microfone = "Padrão do Windows" (D1); Bloco de Notas vazio.
- Massa de dados: F1.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Gravar pela bandeja. | Dica "Gravando". |
  | 2 | Abrir **Configurações…** pela bandeja. | A gravação é cancelada: a dica deixa de mostrar "Gravando" e nada é colado. |
  | 3 | Escolher D2 e salvar. | A janela fecha. |
  | 4 | Clicar no Bloco de Notas; gravar pela bandeja; 🔊 falar F1; parar. | O texto contém "rato", "roupa" e "Roma" (o D2 vale na gravação seguinte). |
  | 5 | Gravar pela bandeja; dar clique duplo no ícone da bandeja. | As configurações abrem e a gravação é cancelada (nada é colado). Fechar com Cancelar. |
- Resultado esperado final: abrir as configurações por qualquer caminho cancela o ditado; a troca vale na próxima gravação.
- Evidência a coletar: screenshots e log ("Cancelado.").
- Limpeza: Microfone = "Padrão do Windows".

### CT-14 Trocar só o microfone não recarrega o modelo
- Tipo: manual
- Prioridade: P2 (R1.7; recarregar custa tempo)
- Executor: agente
- Método: computer use + log
- Pré-condições: I-A pronta com o modelo carregado.
- Massa de dados: nenhuma.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Anotar a última linha do log; abrir **Configurações…**; trocar só o microfone; Salvar. | A janela fecha. |
  | 2 | Observar a bolinha e a dica por 10 s (screenshots a cada 2 s). | A bolinha não fica cinza com arco girando; a dica não mostra "Carregando modelo". |
  | 3 | Ler o log a partir da linha anotada. | Não há nova linha de carregamento de modelo. |
  | 4 | Controle: trocar o microfone **e** o modelo para `tiny` (já baixado) e salvar. | A dica mostra "Carregando modelo" e depois "Pronto" (comportamento atual). |
- Resultado esperado final: só o microfone → sem recarga; com modelo → recarrega.
- Evidência a coletar: screenshots; trecho do log.
- Limpeza: voltar ao modelo e ao microfone originais.

### CT-15 Nome de microfone com acentos e longo aparece completo
- Tipo: manual
- Prioridade: P2 (R1.4; nomes cortados confundem a escolha)
- Executor: agente + humano
- Método: computer use
- Pré-condições: I-A pronta; nome original do D2 anotado.
- Massa de dados: nome "Microfone Ação Áudio Profissional Estúdio 2026" (46 caracteres).
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | **[humano]** Renomear o D2 em Painel de Controle de Som > Gravação > Propriedades para o nome da massa. | Som > Entrada mostra o nome novo. |
  | 2 | Abrir **Configurações…** e a lista Microfone. | O nome aparece completo, com acentos corretos, uma vez só. |
  | 3 | Escolher esse microfone, salvar, Sair e iniciar de novo; abrir **Configurações…**. | O campo continua mostrando esse microfone. |
- Resultado esperado final: o nome do Windows é mostrado fielmente e a escolha é lembrada.
- Evidência a coletar: screenshot da lista com zoom.
- Limpeza: **[humano]** voltar o nome original; Microfone = "Padrão do Windows".

### Parte 2: ícone na bandeja e opção de esconder a bolinha

### CT-16 Ícone presente desde o carregamento
- Tipo: manual
- Prioridade: P1 (CA2.1; a bandeja é o acesso garantido ao app)
- Executor: agente
- Método: computer use
- Pré-condições: I-A fechada, com `config.json` e modelo `turbo`.
- Massa de dados: nenhuma.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Iniciar I-A e, logo em seguida, tirar um screenshot da bandeja (abrir os ícones ocultos, se preciso). | Há um ícone do Whisper Local, igual ao `icon.ico`. |
  | 2 | Parar o mouse sobre o ícone enquanto a bolinha está cinza. | A dica mostra "Whisper Local: Carregando modelo". |
  | 3 | Esperar a bolinha ficar escura; parar o mouse sobre o ícone. | A dica mostra "Pronto" (com o nome do app). |
  | 4 | Contar os ícones do app na bandeja. | Exatamente um. |
- Resultado esperado final: o ícone aparece antes de o modelo carregar e a dica acompanha o estado.
- Evidência a coletar: screenshots das dicas.
- Limpeza: nenhuma.

### CT-17 Dica mostra o progresso do download
- Tipo: manual
- Prioridade: P2 (R2.2; estado longo na primeira vez)
- Executor: agente
- Método: computer use
- Pré-condições: I-A com `config.json` `"model": "tiny"` e sem `models\tiny.pt`; internet.
- Massa de dados: modelo `tiny` (~75 MB).
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Iniciar I-A; parar o mouse sobre o ícone. | A dica mostra "Baixando modelo (NN%)". |
  | 2 | Repetir o hover a cada 3 s até o fim. | A porcentagem só sobe; depois aparecem "Carregando modelo" e "Pronto". |
- Resultado esperado final: a dica mostra o download com a porcentagem.
- Evidência a coletar: dois screenshots com porcentagens diferentes.
- Limpeza: manter o `tiny.pt` para outros cenários.

### CT-18 Ícone e dica acompanham gravar, transcrever e pronto
- Tipo: manual
- Prioridade: P1 (CA2.2, R2.3; com a bolinha escondida é o único sinal de microfone aberto)
- Executor: agente (⌨️ e 🔊)
- Método: computer use + P-FALA
- Pré-condições: I-A pronta; Microfone = D2; Bloco de Notas em foco.
- Massa de dados: F-longa.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Screenshot com zoom do ícone em "Pronto". | Registrar a aparência normal. |
  | 2 | ⌨️ Gravar pelo atalho. | O ícone fica visivelmente diferente do passo 1; a dica mostra "Gravando". |
  | 3 | 🔊 Falar F-longa; ⌨️ parar pelo atalho. | A dica mostra "Transcrevendo" (registrar se o ícone também mudou; desejável). |
  | 4 | Esperar o texto ser colado. | O ícone volta à aparência do passo 1 e a dica mostra "Pronto". |
  | 5 | Trocar o tema do Windows (claro ↔ escuro, com permissão) e repetir os passos 1 e 2. | A diferença do ícone ao gravar continua visível. |
- Resultado esperado final: o estado pode ser acompanhado só pela bandeja.
- Evidência a coletar: screenshots com zoom de cada estado nos dois temas.
- Limpeza: tema original; Microfone = "Padrão do Windows".

### CT-19 Itens do menu conforme o estado
- Tipo: manual
- Prioridade: P2 (R2.4; item habilitado no estado errado leva a ações inválidas)
- Executor: agente
- Método: computer use
- Pré-condições: I-A; para o download, `tiny.pt` ausente (como no CT-17).
- Massa de dados: F-longa (para a transcrição durar).
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Durante "Baixando modelo", abrir o menu. | Itens: Gravar (**desabilitado**), Mostrar bolinha (marcável), Configurações…, Iniciar com o Windows (marcável), Sair; Cancelar oculto ou desabilitado. |
  | 2 | Durante "Carregando modelo", abrir o menu. | Gravar desabilitado; Cancelar oculto ou desabilitado. |
  | 3 | Em "Pronto", abrir o menu. | "Gravar" habilitado; Cancelar oculto ou desabilitado. |
  | 4 | Gravando, abrir o menu. | O item mostra "Parar"; Cancelar visível e habilitado. |
  | 5 | Transcrevendo a F-longa, abrir o menu. | Cancelar visível e habilitado. |
  | 6 | Em qualquer estado, comparar as marcas de "Mostrar bolinha" e "Iniciar com o Windows" com as configurações. | São iguais. |
- Resultado esperado final: os itens seguem a R2.4 em todos os estados.
- Evidência a coletar: screenshot do menu em cada estado.
- Limpeza: Esc para fechar o menu.

### CT-20 Gravar e Parar pelo menu colam no campo que tinha o foco
- Tipo: manual
- Prioridade: P1 (CA2.3; risco alto de o menu tirar o foco do campo)
- Executor: agente (🔊)
- Método: computer use + P-FALA
- Pré-condições: I-A pronta; Microfone = D2; Bloco de Notas com o texto `AAA BBB`.
- Massa de dados: F1; texto `AAA BBB`.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Clicar no Bloco de Notas entre `AAA ` e `BBB`. | O cursor fica entre as palavras. |
  | 2 | Botão direito no ícone → **Gravar**. | O menu fecha; a dica mostra "Gravando". |
  | 3 | 🔊 Falar F1; botão direito no ícone → **Parar** (sem clicar no Bloco de Notas antes). | O item mostrava "Parar" no menu. |
  | 4 | Esperar "Pronto" e ler o Bloco de Notas. | F1 foi inserida entre `AAA` e `BBB`, e não em outra janela nem no fim. |
- Resultado esperado final: o texto vai para onde estava o foco antes de abrir o menu.
- Evidência a coletar: screenshot do Bloco de Notas.
- Limpeza: apagar o texto; Microfone = "Padrão do Windows".

### CT-21 Dica e menu no estado de erro
- Tipo: manual
- Prioridade: P3 (estado raro; Dúvidas #8 e #9)
- Executor: agente + humano
- Método: computer use
- Pré-condições: I-A com `"model": "tiny"` e sem `tiny.pt`.
- Massa de dados: nenhuma.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | **[humano]** Desligar a internet da máquina. | Sem rede. |
  | 2 | Iniciar I-A e esperar o erro do download (anel vermelho na bolinha). | A bolinha está em erro. |
  | 3 | Passar o mouse no ícone. | A dica não diz "Pronto"; registrar o texto. |
  | 4 | Abrir o menu → **Gravar**. | Não inicia uma gravação (a dica não mostra "Gravando"); registrar o que acontece. |
- Resultado esperado final: o erro não é mostrado como "Pronto" e não dá para gravar.
- Evidência a coletar: screenshots da dica e do menu.
- Limpeza: **[humano]** religar a internet; Sair.

### CT-22 Esconder a bolinha pelo menu reflete nas configurações e vice-versa
- Tipo: manual
- Prioridade: P1 (CA2.4, R2.6)
- Executor: agente
- Método: computer use
- Pré-condições: I-A pronta; bolinha visível.
- Massa de dados: nenhuma.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Menu → desmarcar **Mostrar bolinha**. | A bolinha some na hora. |
  | 2 | Abrir **Configurações…**. | "Mostrar bolinha na tela" está desmarcada. |
  | 3 | Marcar a opção e clicar em **Salvar**. | A bolinha volta. |
  | 4 | Abrir o menu. | **Mostrar bolinha** está marcado. |
  | 5 | Em **Configurações…**, desmarcar a opção e clicar em **Cancelar**. | A bolinha continua visível; o menu continua marcado. |
- Resultado esperado final: as duas opções são a mesma, e Cancelar não aplica nada.
- Evidência a coletar: screenshots de cada passo.
- Limpeza: nenhuma (bolinha visível).

### CT-23 Ditar com a bolinha escondida
- Tipo: manual
- Prioridade: P1 (CA2.5, R2.7)
- Executor: agente (⌨️ e 🔊)
- Método: computer use + P-FALA
- Pré-condições: I-A pronta; Microfone = D2; bolinha escondida; Bloco de Notas em foco.
- Massa de dados: F2.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | ⌨️ Pressionar o atalho de gravar. | A dica mostra "Gravando"; nenhuma bolinha aparece. |
  | 2 | 🔊 Falar F2; ⌨️ pressionar o atalho de novo. | A dica passa por "Transcrevendo". |
  | 3 | Esperar "Pronto"; ler o Bloco de Notas. | O texto contém "pratos", "trigo" e "tigres"; a bolinha não apareceu em nenhum momento. |
- Resultado esperado final: o ditado funciona sem a bolinha.
- Evidência a coletar: screenshots dos estados; texto colado.
- Limpeza: apagar o texto.

### CT-24 Cancelar pelo atalho com a bolinha escondida
- Tipo: manual
- Prioridade: P1 (CA2.6)
- Executor: agente (⌨️)
- Método: computer use + P-FALA + log
- Pré-condições: como no CT-23.
- Massa de dados: F1.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | ⌨️ Gravar pelo atalho; 🔊 falar F1. | Dica "Gravando". |
  | 2 | ⌨️ Pressionar `esc`. | A dica volta a "Pronto" na hora. |
  | 3 | Esperar 5 s e ler o Bloco de Notas e o log. | Nada foi colado; o log mostra "Cancelado.". |
- Resultado esperado final: a gravação é descartada sem colar nada.
- Evidência a coletar: screenshot do Bloco de Notas; log.
- Limpeza: nenhuma.

### CT-25 Cancelar pelo menu durante a gravação e durante a transcrição
- Tipo: manual
- Prioridade: P1 (CA2.6)
- Executor: agente (🔊)
- Método: computer use + P-FALA + log
- Pré-condições: como no CT-23.
- Massa de dados: F1, F-longa.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Gravar pela bandeja; 🔊 falar F1; menu → **Cancelar**. | A dica volta a "Pronto"; nada é colado. |
  | 2 | Gravar pela bandeja; 🔊 falar F-longa; parar; durante "Transcrevendo", menu → **Cancelar**. | A dica volta a "Pronto" na hora. |
  | 3 | Esperar 30 s; ler o Bloco de Notas e o log. | Nada foi colado; o log mostra o texto como `[descartado]`. |
- Resultado esperado final: Cancelar no menu descarta nos dois estados.
- Evidência a coletar: screenshots; log.
- Limpeza: Microfone = "Padrão do Windows"; mostrar a bolinha.

### CT-26 Preferência da bolinha lembrada entre execuções
- Tipo: manual
- Prioridade: P1 (CA2.7, R2.8)
- Executor: agente
- Método: computer use
- Pré-condições: I-A pronta; bolinha visível.
- Massa de dados: nenhuma.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Esconder a bolinha pelo menu; Sair pela bandeja. | O app fecha. |
  | 2 | Iniciar I-A. | Só o ícone aparece; nenhuma bolinha durante o carregamento nem depois. |
  | 3 | Menu → marcar **Mostrar bolinha**; Sair; iniciar de novo. | A bolinha aparece. |
- Resultado esperado final: a preferência é lembrada nos dois sentidos.
- Evidência a coletar: screenshots da tela após cada abertura.
- Limpeza: nenhuma.

### CT-27 Bolinha volta na mesma posição
- Tipo: manual
- Prioridade: P2 (CA2.8, R2.9)
- Executor: agente
- Método: computer use
- Pré-condições: I-A pronta; bolinha visível.
- Massa de dados: posição alvo: canto inferior esquerdo (~x=40, y=altura−200).
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Arrastar a bolinha para a posição alvo. | A bolinha fica lá; o `config.json` registra a posição. |
  | 2 | Esconder e mostrar pelo menu. | Reaparece no mesmo lugar (comparar screenshots). |
  | 3 | Esconder; Sair; iniciar; mostrar pelo menu. | Reaparece no mesmo lugar. |
- Resultado esperado final: a posição é preservada ao esconder e mostrar.
- Evidência a coletar: screenshots dos passos 1 a 3.
- Limpeza: arrastar de volta ou apagar `position` do `config.json`.

### CT-28 Configurações pela bandeja
- Tipo: manual
- Prioridade: P2 (CA2.9, R2.5; com a bolinha escondida é o único caminho)
- Executor: agente
- Método: computer use
- Pré-condições: I-A pronta; bolinha escondida.
- Massa de dados: nenhuma.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Clique duplo no ícone. | A janela "Configurações" abre. |
  | 2 | Clique duplo no ícone de novo, com a janela aberta. | Não abre uma 2ª janela; a existente vem para a frente. |
  | 3 | Cancelar; menu → **Configurações…**. | A janela abre. |
  | 4 | Cancelar; clique simples no ícone. | Nada acontece (Dúvidas #5). |
- Resultado esperado final: a bandeja dá acesso às configurações sem duplicar janelas.
- Evidência a coletar: screenshots.
- Limpeza: Cancelar; mostrar a bolinha.

### CT-29 Sair pelo menu fecha tudo, sem ícone fantasma
- Tipo: manual
- Prioridade: P1 (CA2.10, R2.11)
- Executor: agente
- Método: computer use + tasklist
- Pré-condições: I-A pronta; PID anotado; bolinha visível.
- Massa de dados: nenhuma.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Menu → **Sair**; tirar o mouse da bandeja. | A bolinha some. |
  | 2 | Screenshot da bandeja (inclusive dos ícones ocultos) **sem** passar o mouse sobre ela. | O ícone não está mais lá. |
  | 3 | `tasklist /FI "PID eq <PID>"`. | O processo não existe mais. |
  | 4 | Repetir os passos 1 a 3 com o app em "Carregando modelo" e com a janela de configurações aberta. | Mesmo resultado; a janela de configurações também fecha. |
- Resultado esperado final: o app fecha por completo por Sair, em qualquer estado.
- Evidência a coletar: screenshots da bandeja; saída do tasklist.
- Limpeza: nenhuma.

### CT-30 Sair durante a gravação descarta o ditado
- Tipo: manual
- Prioridade: P2 (R2.10)
- Executor: agente (🔊)
- Método: computer use + P-FALA
- Pré-condições: I-A pronta; Microfone = D2; Bloco de Notas em foco e vazio.
- Massa de dados: F1.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Gravar pela bandeja; 🔊 falar F1. | Dica "Gravando". |
  | 2 | Menu → **Sair**. | O app fecha; o ícone some. |
  | 3 | Esperar 10 s; ler o Bloco de Notas. | Nada foi colado. |
- Resultado esperado final: sair durante a gravação não cola nada.
- Evidência a coletar: screenshot do Bloco de Notas.
- Limpeza: Microfone = "Padrão do Windows" na próxima abertura.

### CT-31 Sair pelo ✕ da bolinha remove o ícone da bandeja
- Tipo: manual
- Prioridade: P1 (CA2.11, R2.11)
- Executor: agente
- Método: computer use + tasklist
- Pré-condições: I-A pronta; bolinha visível; PID anotado.
- Massa de dados: nenhuma.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Passar o mouse sobre a bolinha e clicar no ✕ de fechar. | A bolinha some. |
  | 2 | Screenshot da bandeja sem passar o mouse sobre ela. | O ícone não está lá. |
  | 3 | `tasklist /FI "PID eq <PID>"`. | O processo não existe mais. |
- Resultado esperado final: o ✕ também tira o ícone da bandeja na hora.
- Evidência a coletar: screenshots; tasklist.
- Limpeza: nenhuma.

### CT-32 Primeira execução com a bandeja
- Tipo: manual
- Prioridade: P1 (CA2.12; todo pacote novo passa por aqui)
- Executor: agente
- Método: computer use
- Pré-condições: I-PKG recém-descompactado (sem `config.json` e sem modelo); internet.
- Massa de dados: modelo `tiny`.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Iniciar I-PKG. | A tela de boas-vindas aparece; a bolinha aparece; o ícone aparece na bandeja. |
  | 2 | Passar o mouse no ícone. | A dica mostra "Escolha um modelo". |
  | 3 | Fechar a boas-vindas sem concluir; passar o mouse no ícone. | Continua "Escolha um modelo". |
  | 4 | Menu → **Configurações…**. | A tela de boas-vindas reabre. |
  | 5 | Escolher `tiny` e clicar em "Baixar e começar"; acompanhar a dica. | A dica passa por "Baixando modelo (NN%)", "Carregando modelo" e "Pronto". |
- Resultado esperado final: a 1ª execução continua igual, e a bandeja mostra "Escolha um modelo" até a escolha.
- Evidência a coletar: screenshots.
- Limpeza: Sair (I-PKG fica configurada para a Parte 3).

### Parte 3: iniciar com o Windows

> Logout/login: Iniciar → usuário → **Sair**, e entrar com a mesma conta. O agente não executa esses passos
> (Dúvidas #20). Antes de qualquer logout, confirmar que nenhuma instância de teste ficou com Microfone = D2
> se for preciso falar, e que o Bloco de Notas não tem nada a salvar.

### CT-33 "Iniciar com o Windows" desligado por padrão
- Tipo: manual
- Prioridade: P1 (CA3.3; ligar sem o usuário pedir seria intrusivo)
- Executor: agente
- Método: computer use + Gerenciador de Tarefas (só leitura)
- Pré-condições: executar **duas vezes**: em I-PKG logo após o CT-32 e em I-SETUP recém-instalada (`setup.bat -NoShortcut -Model tiny`).
- Massa de dados: nenhuma.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Iniciar a instalação; esperar "Pronto"; abrir **Configurações…**. | "Iniciar com o Windows" desmarcada. |
  | 2 | Abrir o menu da bandeja. | "Iniciar com o Windows" desmarcado. |
  | 3 | Gerenciador de Tarefas → aba **Inicializar**. | Não há entrada do Whisper Local (ou há uma, mas desativada). |
- Resultado esperado final: a opção vem desligada nas duas instalações.
- Evidência a coletar: screenshots das configurações, do menu e da aba Inicializar.
- Limpeza: nenhuma.

### CT-34 Ligar a opção e o app abrir sozinho no login, sem administrador
- Tipo: manual
- Prioridade: P1 (CA3.1, CA3.9, R3.1, R3.2)
- Executor: agente + humano
- Método: computer use + Gerenciador de Tarefas
- Pré-condições: executar em I-PKG e em I-SETUP, uma por vez (a outra fechada e com a opção desligada); modelo escolhido; bolinha visível.
- Massa de dados: nenhuma.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Em **Configurações…**, marcar "Iniciar com o Windows" e Salvar. | Nenhuma janela de confirmação ou UAC aparece. |
  | 2 | Abrir o menu da bandeja. | "Iniciar com o Windows" marcado. |
  | 3 | Gerenciador de Tarefas → Inicializar (coluna "Linha de comando", se disponível). | Entrada do Whisper Local **ativada**, apontando para a pasta da instalação em teste. |
  | 4 | **[humano]** Sair do Windows e entrar de novo. | Nenhum pedido de administrador aparece. |
  | 5 | **[humano]** Observar a bandeja e a tela. | O ícone e a bolinha aparecem; depois de um tempo a dica mostra "Pronto". |
  | 6 | **[humano]** Abrir o Bloco de Notas, gravar pela bandeja, falar "o rato roeu a roupa do rei de Roma" e parar. | O texto é colado. |
- Resultado esperado final: o app abre sozinho e funciona nas duas instalações, sem administrador.
- Evidência a coletar: screenshots dos passos 1 a 3; foto/screenshot da bandeja após o login.
- Limpeza: deixar ligado se o próximo for o CT-35; senão, desligar.

### CT-35 Desligar pelo menu da bandeja
- Tipo: manual
- Prioridade: P1 (CA3.2, R3.1, R3.3)
- Executor: agente + humano
- Método: computer use + Gerenciador de Tarefas
- Pré-condições: opção ligada (fim do CT-34), em I-PKG.
- Massa de dados: nenhuma.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Menu → desmarcar **Iniciar com o Windows**. | O item fica desmarcado. |
  | 2 | Abrir **Configurações…**. | A opção aparece desmarcada. Cancelar. |
  | 3 | Gerenciador de Tarefas → Inicializar. | Sem entrada do Whisper Local, ou desativada. |
  | 4 | Sair pela bandeja. **[humano]** Sair do Windows e entrar de novo. | O app **não** abre sozinho (sem ícone, sem bolinha). |
- Resultado esperado final: desligado, o app não abre no login.
- Evidência a coletar: screenshots; observação do humano.
- Limpeza: nenhuma.

### CT-36 Login respeita a bolinha escondida
- Tipo: manual
- Prioridade: P1 (CA3.4, R3.5)
- Executor: agente + humano
- Método: computer use
- Pré-condições: I-PKG com a opção ligada e a bolinha escondida.
- Massa de dados: frase F1 falada.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Conferir no menu: Mostrar bolinha desmarcado, Iniciar com o Windows marcado. Sair. | O app fecha. |
  | 2 | **[humano]** Sair do Windows e entrar de novo. | Aparece só o ícone na bandeja, sem bolinha. |
  | 3 | **[humano]** Quando a dica mostrar "Pronto", abrir o Bloco de Notas, apertar o atalho de gravar, falar F1 e apertar de novo. | O texto é colado. |
- Resultado esperado final: o login abre sem bolinha e o atalho funciona depois do carregamento.
- Evidência a coletar: screenshot da tela após o login.
- Limpeza: mostrar a bolinha.

### CT-37 Login respeita o microfone escolhido
- Tipo: manual
- Prioridade: P1 (CA3.4, R3.5)
- Executor: agente + humano
- Método: computer use + P-FALA
- Pré-condições: I-PKG com a opção ligada; Microfone = D2; D1 padrão.
- Massa de dados: F3.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Conferir Microfone = D2 em **Configurações…**; Sair. | O app fecha. |
  | 2 | **[humano]** Sair do Windows e entrar de novo; retomar o agente. | O app abriu sozinho. |
  | 3 | Abrir o Bloco de Notas; gravar pela bandeja; 🔊 falar F3; parar. | O texto contém "céu", "azul" e "nuvens" (gravou pelo D2). |
- Resultado esperado final: após o login, o microfone escolhido continua valendo.
- Evidência a coletar: texto colado.
- Limpeza: Microfone = "Padrão do Windows".

### CT-38 Login não rouba o foco
- Tipo: manual
- Prioridade: P1 (CA3.5; texto digitado indo para outro lugar no login é grave)
- Executor: humano
- Método: manual
- Pré-condições: I-PKG com a opção ligada e a bolinha visível.
- Massa de dados: texto a digitar: "teste de foco durante o login do windows 1234567890".
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Sair do Windows e entrar de novo. | A área de trabalho aparece. |
  | 2 | Logo ao entrar: Win+R, `notepad`, Enter, e digitar o texto da massa sem parar enquanto o app abre. | O Bloco de Notas fica em foco o tempo todo. |
  | 3 | Conferir o texto no Bloco de Notas. | Está completo, sem caracteres faltando. |
- Resultado esperado final: o app abre sem tomar o foco de nenhuma janela.
- Evidência a coletar: screenshot do Bloco de Notas.
- Limpeza: fechar o Bloco de Notas sem salvar.

### CT-39 Login não fica lento
- Tipo: manual
- Prioridade: P2 (R3.6; sem limite numérico, Dúvidas #11)
- Executor: humano
- Método: manual com cronômetro
- Pré-condições: I-PKG com a opção ligada; bolinha visível; modelo `turbo` ou `small` (carregamento perceptível).
- Massa de dados: nenhuma.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Sair do Windows; ao entrar, iniciar o cronômetro quando a área de trabalho aparecer. | A área de trabalho está visível e o cronômetro está rodando. |
  | 2 | Anotar quando aparecem o ícone e a bolinha, e quando a dica passa a "Pronto". | O ícone e a bolinha aparecem antes da dica "Pronto". |
  | 3 | Desligar a opção; repetir o login e anotar quando a área de trabalho responde (abrir o menu Iniciar). | Comparar: sem diferença perceptível na resposta da área de trabalho. |
- Resultado esperado final: o app aparece cedo e carrega o modelo depois, sem atrasar o login.
- Evidência a coletar: tempos anotados.
- Limpeza: opção desligada.

### CT-40 A opção mostra a situação real após ser desativada no Gerenciador de Tarefas
- Tipo: manual
- Prioridade: P1 (CA3.6, R3.4; mostrar "ligado" quando não está engana o usuário)
- Executor: agente + humano
- Método: computer use + Gerenciador de Tarefas
- Pré-condições: I-PKG aberta com a opção ligada.
- Massa de dados: nenhuma.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | **[humano]** Gerenciador de Tarefas → Inicializar → Whisper Local → **Desabilitar**. | A coluna Status mostra "Desabilitado". |
  | 2 | Sem reiniciar o app, abrir **Configurações…**. | "Iniciar com o Windows" desmarcada. Cancelar. |
  | 3 | Abrir o menu da bandeja. | "Iniciar com o Windows" desmarcado. |
  | 4 | Menu → marcar **Iniciar com o Windows**. | O item fica marcado. |
  | 5 | Atualizar o Gerenciador de Tarefas (fechar e abrir) → Inicializar. | O Whisper Local está **Habilitado** de novo. |
- Resultado esperado final: o app mostra a situação real e consegue religar depois de desativado pelo Windows.
- Evidência a coletar: screenshots do Gerenciador de Tarefas e do app.
- Limpeza: desligar a opção pelo menu.

### CT-41 A opção mostra a situação real após ser desativada nas Configurações do Windows
- Tipo: manual
- Prioridade: P2 (CA3.6; caminho alternativo do Windows)
- Executor: agente + humano
- Método: computer use
- Pré-condições: I-PKG aberta com a opção ligada.
- Massa de dados: nenhuma.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | **[humano]** Configurações → Aplicativos → Inicialização → desligar o Whisper Local. | O controle fica desligado. |
  | 2 | Abrir **Configurações…** do app e o menu da bandeja. | Nos dois, "Iniciar com o Windows" desmarcado. |
- Resultado esperado final: igual ao CT-40, pelo outro caminho do Windows.
- Evidência a coletar: screenshots.
- Limpeza: deixar desligada.

### CT-42 Uma instância só: a 2ª abertura não cria outra cópia
- Tipo: manual
- Prioridade: P1 (CA3.7, R3.7; duas cópias colariam o texto em dobro)
- Executor: agente (🔊, ⌨️)
- Método: computer use + tasklist + P-FALA
- Pré-condições: I-PKG aberta, pronta, com a bolinha escondida e Microfone = D2; Bloco de Notas vazio.
- Massa de dados: F1.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Executar `%USERPROFILE%\wl-test\pkg\Whisper Local.bat` (Dúvidas #21). | Em até 5 s a bolinha aparece. |
  | 2 | Contar os ícones do app na bandeja e as bolinhas na tela; `tasklist` para os processos do app depois de 10 s. | Um ícone, uma bolinha, uma instância rodando. |
  | 3 | Abrir o menu da bandeja. | **Mostrar bolinha** marcado. |
  | 4 | Clicar no Bloco de Notas; ⌨️ gravar pelo atalho; 🔊 falar F1; ⌨️ parar. | F1 é colada **uma vez só**. |
- Resultado esperado final: a 2ª abertura só mostra a bolinha da cópia que já estava aberta.
- Evidência a coletar: screenshots; tasklist; texto colado.
- Limpeza: apagar o texto.

### CT-43 Preferência "mostrar bolinha" fica salva após a 2ª abertura
- Tipo: manual
- Prioridade: P2 (Dúvidas #2)
- Executor: agente
- Método: computer use
- Pré-condições: fim do CT-42 (bolinha mostrada pela 2ª abertura).
- Massa de dados: nenhuma.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Sair pela bandeja; iniciar I-PKG. | A bolinha aparece. |
  | 2 | Abrir **Configurações…**. | "Mostrar bolinha na tela" marcada. |
- Resultado esperado final: a bolinha que voltou pela 2ª abertura continua visível nas próximas.
- Evidência a coletar: screenshot.
- Limpeza: nenhuma.

### CT-44 Pasta movida com a opção ligada
- Tipo: manual
- Prioridade: P2 (CA3.8, R3.8; raro, mas deixa o login quebrado)
- Executor: agente + humano
- Método: computer use + Gerenciador de Tarefas
- Pré-condições: I-PKG com a opção ligada, fechada.
- Massa de dados: pasta nova `%USERPROFILE%\wl-test\pacote movido ção\` (com espaço e acento).
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Mover `%USERPROFILE%\wl-test\pkg\` para a pasta nova. | A pasta antiga não existe mais. |
  | 2 | Iniciar pelo `Whisper Local.bat` da pasta nova; abrir **Configurações…**. | "Iniciar com o Windows" aparece marcada. |
  | 3 | Gerenciador de Tarefas → Inicializar (coluna "Linha de comando"). | A entrada aponta para a pasta nova. |
  | 4 | Sair. **[humano]** Sair do Windows e entrar de novo. | O app abre sozinho a partir da pasta nova. |
- Resultado esperado final: abrir uma vez pelo novo local corrige a inicialização automática.
- Evidência a coletar: screenshots dos passos 2 e 3.
- Limpeza: desligar a opção; mover a pasta de volta para `pkg\` se outros cenários dependerem dela.

### CT-45 Login sem modelo escolhido mostra a tela de boas-vindas
- Tipo: manual
- Prioridade: P2 (Dúvidas #3; raro, mas pode roubar o foco)
- Executor: agente + humano
- Método: computer use
- Pré-condições: uma cópia nova e limpa do pacote em `%USERPROFILE%\wl-test\pkg2\`; as outras instalações com a opção desligada.
- Massa de dados: texto da massa do CT-38.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Iniciar a cópia nova; com a boas-vindas aberta, menu → marcar **Iniciar com o Windows**. | O item fica marcado. |
  | 2 | Fechar a boas-vindas sem concluir; Sair. | O app fecha. |
  | 3 | **[humano]** Sair do Windows e entrar; abrir o Bloco de Notas na hora e digitar o texto da massa. | O texto vai todo para o Bloco de Notas. |
  | 4 | **[humano]** Observar. | A tela de boas-vindas aparece sem tirar o foco; a dica da bandeja mostra "Escolha um modelo". |
- Resultado esperado final: conforme a resposta à dúvida 4 da story.
- Evidência a coletar: screenshot após o login.
- Limpeza: desligar a opção pelo menu; Sair; apagar `pkg2\`.

### CT-46 Outros usuários do computador não são afetados
- Tipo: manual
- Prioridade: P2 (R3.2). **Bloqueado:** não há segundo usuário (Dúvidas #17).
- Executor: humano
- Método: manual
- Pré-condições: opção ligada no usuário A; usuário B existente.
- Massa de dados: M8.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Sair do usuário A e entrar com o B. | O app **não** abre para o B. |
- Resultado esperado final: só o usuário atual é afetado.
- Evidência a coletar: screenshot da bandeja do usuário B.
- Limpeza: desligar a opção no usuário A.

### CT-47 README explica as novidades e a desinstalação
- Tipo: manual
- Prioridade: P2 (R3.9; sem o aviso, desinstalar deixa uma entrada quebrada na inicialização)
- Executor: agente
- Método: leitura do arquivo + computer use + Gerenciador de Tarefas
- Pré-condições: `README.md` da entrega; I-PKG com a opção ligada.
- Massa de dados: nenhuma.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Ler o README. | Explica a escolha do microfone, o ícone na bandeja e a opção de esconder a bolinha, e "Iniciar com o Windows". |
  | 2 | Procurar a seção de desinstalação. | Avisa para desligar "Iniciar com o Windows" antes de apagar a pasta. |
  | 3 | Seguir a desinstalação descrita na I-PKG. | Depois de apagar a pasta, a aba Inicializar não tem mais o Whisper Local. |
- Resultado esperado final: o README cobre as três novidades e uma desinstalação limpa.
- Evidência a coletar: trechos do README; screenshot da aba Inicializar.
- Limpeza: nenhuma (a I-PKG foi apagada; recriar se ainda for necessária).

### Regressão

### CT-48 Ditado e cancelamento com a bolinha visível continuam iguais
- Tipo: manual
- Prioridade: P1 (fluxo principal do app)
- Executor: agente (🔊, ⌨️)
- Método: computer use + P-FALA
- Pré-condições: I-A pronta; Microfone = D2; bolinha visível; Bloco de Notas em foco.
- Massa de dados: F1, F2.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Clicar na bolinha; 🔊 falar F1; clicar na bolinha. | A bolinha fica vermelha, depois com arco laranja; F1 é colada; o foco continua no Bloco de Notas. |
  | 2 | Clicar na bolinha; 🔊 falar F2; clicar no ✕ de cancelar ao lado da bolinha. | Nada é colado; a bolinha volta ao normal. |
  | 3 | Fora de gravação, abrir "Localizar" (Ctrl+F) no Bloco de Notas e ⌨️ pressionar `esc`. | A caixa Localizar fecha (o Esc não foi engolido pelo app). |
  | 4 | Clique direito na bolinha. | As configurações abrem. |
- Resultado esperado final: o comportamento de `ditado-por-voz.md`, `cancelamento.md` e `bolinha-flutuante.md` não mudou.
- Evidência a coletar: screenshots; texto colado.
- Limpeza: Cancelar; Microfone = "Padrão do Windows".

### CT-49 Configurações existentes continuam validando e salvando
- Tipo: manual
- Prioridade: P2 (a janela ganhou três opções; as validações antigas podem quebrar)
- Executor: agente (⌨️ na captura de atalho)
- Método: computer use
- Pré-condições: I-A pronta.
- Massa de dados: atalho igual nos dois campos: `esc`.
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Em "Gravar / parar", **Alterar** e ⌨️ pressionar `esc`; Salvar. | Aparece "Os dois atalhos precisam ser diferentes." em vermelho; não salva. |
  | 2 | Clicar em **Padrão**. | Atalhos voltam a `ctrl+alt+space`/`esc`. Registrar o efeito nos campos novos. |
  | 3 | Cancelar; arrastar a bolinha para perto da borda de baixo; abrir as configurações. | A janela inteira cabe na tela, inclusive os controles novos e os botões. |
- Resultado esperado final: as validações e o layout continuam funcionando com os campos novos.
- Evidência a coletar: screenshots.
- Limpeza: Cancelar; voltar a bolinha.

### CT-50 config.json com valores inválidos nos campos novos
- Tipo: manual
- Prioridade: P2 (o arquivo pode ser editado à mão)
- Executor: agente
- Método: edição do `config.json` de teste + computer use + log
- Pré-condições: I-A fechada.
- Massa de dados: M4 acrescido dos campos novos com valores inválidos (ver M5).
- Passos:

  | # | Ação | Verificação |
  |---|------|-------------|
  | 1 | Gravar o `config.json` de M5-a (tipos errados); iniciar I-A. | O app abre; o log registra aviso de valor inválido (se houver). |
  | 2 | Abrir **Configurações…**. | Microfone = "Padrão do Windows"; bolinha visível/marcada; "Iniciar com o Windows" desmarcada. |
  | 3 | Sair; gravar M5-b (microfone com nome inexistente); iniciar; gravar pela bandeja. | Comportamento do CT-08: grava pelo padrão e mostra a notificação de "não encontrado". |
- Resultado esperado final: valores inválidos caem no padrão sem impedir o app de abrir.
- Evidência a coletar: screenshots; trecho do log.
- Limpeza: Sair; apagar o `config.json` de teste.

## 7. Testes exploratórios

### EX-01 Microfones entrando e saindo no meio do uso
- Executor: agente + humano
- Área e missão: Explorar a troca de dispositivos durante a gravação e com as configurações abertas, para descobrir travamentos, gravação presa e listas desatualizadas.
- Riscos e foco: desconectar o microfone em uso no meio da gravação; conectar com a janela de configurações aberta (CA1.4 com a janela aberta); habilitar e desabilitar o D2 rapidamente; o microfone escolhido virar o padrão do Windows.
- Ideias e heurísticas: interromper no meio; repetir rápido; trocar o padrão do Windows enquanto grava; plugar e desplugar em sequência.
- Tempo: 30 min
- O que registrar: estado da bolinha e da dica, notificações, log com stack trace, passos para reproduzir.

### EX-02 Dispositivos incomuns
- Executor: humano
- Área e missão: Explorar microfones Bluetooth (perfil de chamada), Stereo Mix e cabos virtuais, para descobrir nomes duplicados, nomes estranhos e gravação vazia.
- Riscos e foco: o mesmo aparelho aparecendo duas vezes (Bluetooth "Hands-Free"); nomes com caracteres especiais; dispositivo que grava silêncio.
- Ideias e heurísticas: comparar com Som > Entrada; renomear; escolher e reabrir o app.
- Tempo: 20 min
- O que registrar: listas (screenshots), resultado das gravações.

### EX-03 Bandeja, telas e temas
- Executor: agente
- Área e missão: Explorar o ícone, o menu e as janelas com tema claro/escuro, escala de 125%/150% e bolinha perto das bordas, para descobrir ícone ilegível, menu cortado e janela fora da tela.
- Riscos e foco: nitidez do ícone em DPI alto; diferença "gravando" pouco visível; configurações (mais altas agora) fora da tela; bolinha reaparecendo fora da tela após mudar a resolução.
- Ideias e heurísticas: valores extremos de escala; mover a barra de tarefas para o lado ou para cima; ícone nos ocultos vs fixado.
- Tempo: 30 min
- O que registrar: screenshots com zoom, configuração da tela usada.

### EX-04 Encerramentos anormais
- Executor: agente + humano
- Área e missão: Explorar encerrar o processo à força, sair do Windows e desligar com o app gravando, para descobrir ícone fantasma, login bloqueado e `config.json` corrompido.
- Riscos e foco: Dúvidas #10; "Sair do Windows" esperando o app; config gravado pela metade.
- Ideias e heurísticas: encerrar pelo PID em cada estado; sair do Windows durante um download.
- Tempo: 20 min
- O que registrar: estado da bandeja depois, abertura seguinte, conteúdo do `config.json`.

### EX-05 Notificações do Windows
- Executor: agente
- Área e missão: Explorar os avisos de microfone com o Assistente de foco ligado, notificações do app desativadas e tela cheia, para descobrir casos em que o usuário fica sem saber que o microfone falhou.
- Riscos e foco: aviso suprimido sem outra pista; vários avisos acumulados (Dúvidas #15); texto do aviso pouco claro.
- Ideias e heurísticas: repetir 10 tentativas rápidas sem microfone; conferir a Central de ações; conferir a dica da bandeja.
- Tempo: 15 min
- O que registrar: o que aparece em cada caso, texto exato dos avisos.

### EX-06 Duas instalações na mesma máquina
- Executor: agente + humano
- Área e missão: Explorar I-PKG e I-SETUP instaladas ao mesmo tempo, para descobrir conflito de instância e inicialização automática apontando para a pasta errada.
- Riscos e foco: Dúvidas #12; ligar a opção numa e abrir a outra; qual abre no login.
- Ideias e heurísticas: alternar a ordem de abertura; ligar nas duas; desligar numa só.
- Tempo: 20 min
- O que registrar: entradas da aba Inicializar, instâncias rodando, o que abre no login.

### EX-07 Ações rápidas e repetidas na bandeja
- Executor: agente
- Área e missão: Explorar Gravar/Parar/Cancelar/Mostrar bolinha em sequência rápida e o menu aberto enquanto o estado muda, para descobrir estados inconsistentes entre ícone, dica e bolinha.
- Riscos e foco: menu aberto quando a transcrição termina; Sair logo após Gravar; fechar o menu com Esc durante a gravação (o Esc também é o atalho de cancelar); clique duplo durante a gravação.
- Ideias e heurísticas: cliques rápidos; trocar de janela no meio; abrir o menu e esperar o estado mudar.
- Tempo: 20 min
- O que registrar: sequência exata, screenshots, log.

### EX-08 Desinstalar sem desligar a opção
- Executor: agente + humano
- Área e missão: Explorar apagar a pasta direto com "Iniciar com o Windows" ligado, para descobrir o que o usuário vê no login e como se recupera.
- Riscos e foco: mensagem de erro do Windows no login; entrada quebrada na aba Inicializar.
- Ideias e heurísticas: apagar a pasta; sair do Windows e entrar; tentar remover a entrada pelo Gerenciador de Tarefas.
- Tempo: 10 min
- O que registrar: screenshots do login e da aba Inicializar.

## 8. Massa de testes
| ID | Dado | Onde obter / como criar |
|----|------|-------------------------|
| M1 | Dispositivos D1, D2, S2 | Já existem na máquina (ver seção 5 e PR-2). |
| M2 | Áudios de fala e o script `tocar.py` | Gerar em `%USERPROFILE%\wl-test\audio\` com PowerShell: `Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.SelectVoiceByHints('NotSet','NotSet',0,[Globalization.CultureInfo]'pt-BR'); $s.SetOutputToWaveFile('<arquivo>.wav'); $s.Speak('<frase>'); $s.Dispose()`. Frases: **f1** "o rato roeu a roupa do rei de Roma" (palavras-chave: rato, roupa, Roma); **f2** "três pratos de trigo para três tigres tristes" (pratos, trigo, tigres); **f3** "hoje o céu está azul e sem nuvens" (céu, azul, nuvens); **flonga** "Este é um teste de ditado longo para medir o tempo de transcrição. O aplicativo deve continuar respondendo enquanto o modelo trabalha. Depois de alguns segundos o texto aparece no bloco de notas." `tocar.py` em `%USERPROFILE%\wl-test\tools\`: lê o WAV com o módulo `wave`, converte com `numpy` para int16 e toca com `sounddevice.play(dados, taxa, device=<índice do dispositivo cujo nome contém o 2º argumento e tem saída>)` seguido de `sounddevice.wait()`. |
| M3 | Texto de foco | "teste de foco durante o login do windows 1234567890" e `AAA BBB` (CT-20). |
| M4 | `config.json` da versão anterior | `{"hotkey": "ctrl+alt+d", "cancel_hotkey": "f8", "model": "turbo", "use_gpu": true, "language": "pt", "restore_clipboard_delay": 1.5, "position": [100, 500]}`, sem campos novos. |
| M5 | `config.json` com campos novos inválidos | M5-a: M4 + o campo do microfone com valor `123` e os campos de bolinha e de inicialização com `"sim"`. M5-b: M4 + o microfone `"Microfone Inexistente (QA)"`. Usar os nomes de campo que a entrega definir (conferir no `config.json` gravado no CT-02). |
| M6 | Modelos | `turbo` por hard link do projeto (nunca alterar o original); `tiny` baixado pelo app (CT-17/CT-32). |
| M7 | Conta padrão sem administrador | **Não disponível.** Criar uma conta local padrão para a rodada R-HUM (exige administrador uma vez). |
| M8 | Segundo usuário | **Não disponível.** Só para o CT-46. |
| M9 | Windows 11 e 2º microfone físico | Informados como disponíveis, mas fora do ambiente do agente (Dúvidas #16). Usados na rodada R-HUM. |

## 9. Atualizações de documentação
- **Feature-map: criar** `bandeja-do-sistema.md`: ícone, dicas por estado (com o texto real no estado de erro),
  itens do menu por estado, clique duplo, clique simples sem ação, Sair, ausência de ícone fantasma.
- **Feature-map: criar** `iniciar-com-windows.md`: opção, padrão desligado, situação real (Gerenciador de Tarefas e
  Configurações do Windows), login (preferências, foco, boas-vindas sem modelo), instância única (mostra a bolinha e salva como visível),
  pasta movida, desinstalação.
- **Feature-map: atualizar**
  - `ditado-por-voz.md`: escolha de microfone e "Padrão do Windows"; notificações para microfone não encontrado e nenhum
    microfone (corrigir "Nenhum destes casos tem aviso visual"); Gravar/Parar pela bandeja.
  - `configuracoes.md`: os três campos novos; abrir pela bandeja; efeito de **Padrão** nos campos novos; trocar só o microfone não recarrega.
  - `config-e-cli.md`: campos novos (tipo, padrão, editável) e migração.
  - `bolinha-flutuante.md`: pode ser escondida e volta na mesma posição; não é mais a "única janela permanente"; reaparece na 2ª abertura.
  - `cancelamento.md`: Cancelar no menu da bandeja; abrir configurações pela bandeja também cancela (decisão do CA1.8).
  - `primeira-execucao.md`: dica "Escolha um modelo"; boas-vindas também no login.
  - `modelos.md`: dicas de carregamento e download na bandeja.
  - `instalacao-e-pacote.md`: desinstalar = desligar a opção, apagar pasta e atalho; instância única.
  - `logs.md`: mensagens novas, se houver.
  - `INDEX.md`: documentos novos e commit de verificação.
- **`docs/qa/test-environment.md`: atualizar**
  - O app passa a ter escolha de microfone: o loopback pode ser feito escolhendo o D2 no app, **sem** trocar o padrão do Windows. Registrar se o PR-4 funcionou.
  - Registrar o resultado do PR-5 (atalho injetado).
  - A instância única existe: a cópia de teste e a instância de uso diário (quando atualizada) não abrem ao mesmo tempo; a 2ª abertura só mostra a bolinha da que já está aberta.
  - Ferramentas novas: bandeja (computer use no Explorador do Windows, ícones ocultos, hover para a dica), notificações do Windows, Gerenciador de Tarefas (aba Inicializar).
  - Matriz de capacidades: logout/login ❌ requer humano; desativar a inicialização pelo Windows ⚠️ (configuração do sistema, pedir permissão).
  - Cuidados e restauração: a inicialização automática é uma configuração persistente do usuário; desligar em toda instalação de teste antes de apagar a pasta e conferir a aba Inicializar. Instalações de teste da Parte 3 ficam fora do scratchpad.
  - Hardware: reconciliar com o que foi informado (Windows 11, 2º microfone físico); conta padrão sem administrador.

## 10. Checklist de revisão do QA
- [ ] Cenários cobrem todos os critérios de aceite (CA1.8 bloqueado até revisão do PO)
- [ ] Prioridades fazem sentido
- [ ] Executor de cada cenário está correto (conferir após o PR-4 e o PR-5)
- [ ] Premissas validadas (principalmente #7, #9, #10, #11, #13, #16, #21)
- [ ] Massa de testes disponível (pendentes: M7 conta sem administrador, M8 segundo usuário)
- [ ] Plano aprovado para execução
