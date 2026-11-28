# História: escolher o microfone, ícone na bandeja e iniciar com o Windows

## Narrativa

**Como** pessoa que usa o Whisper Local todos os dias,
**quero** escolher qual microfone o app usa, controlar o app por um ícone perto do relógio (com a opção de esconder a bolinha) e fazer o app abrir sozinho quando eu entro no Windows,
**para** ditar com o microfone certo, sem nada atrapalhando a tela e sem ter que lembrar de abrir o app.

## Contexto

- Hoje o app grava sempre pelo microfone padrão do Windows. Quem tem mais de um microfone (headset, webcam, microfone USB) precisa trocar o padrão do sistema para escolher outro.
- A bolinha é a única forma de ver o estado do app e de chegar às configurações. Ela fica sempre na tela, e algumas pessoas preferem não ter nada flutuando.
- O app precisa ser aberto manualmente toda vez que o computador liga.

## Escopo

A história tem três partes, que podem ser entregues e testadas separadamente:

1. Escolha do microfone
2. Ícone na bandeja do sistema (área de notificação) e opção de esconder a bolinha
3. Iniciar com o Windows

Tudo precisa funcionar tanto no pacote pronto (zip da Release) quanto na instalação pelo `setup.bat`, **sem pedir permissão de administrador**.

### Fora do escopo

- Medidor de volume ou botão de "testar microfone" nas configurações.
- Ajuste de volume ou ganho do microfone.
- Notificações do Windows (balões ou toasts) para eventos que não sejam os descritos aqui.
- Mudar a aparência da bolinha ou da tela de configurações além do necessário para as novas opções.

---

## Parte 1: escolha do microfone

### Regras

- R1.1. As configurações ganham um campo **Microfone** com a lista de microfones conectados ao computador.
- R1.2. A primeira opção da lista é sempre **"Padrão do Windows"**. Ela vem selecionada por padrão, inclusive para quem já usava o app antes desta funcionalidade.
- R1.3. Com "Padrão do Windows" selecionado, o app usa o microfone que estiver como padrão no sistema **no momento em que a gravação começa**. Se o padrão mudar no Windows, a próxima gravação já usa o novo.
- R1.4. Cada microfone aparece uma única vez, com o nome que o Windows mostra para ele.
- R1.5. A escolha é salva junto com as outras configurações e continua valendo depois que o app é fechado e aberto de novo.
- R1.6. Trocar o microfone não interrompe uma gravação ou transcrição em andamento. A troca vale a partir da próxima gravação.
- R1.7. Trocar só o microfone não recarrega o modelo de transcrição.

### Critérios de aceite

**CA1.1: lista de microfones**
- **Dado** que tenho dois microfones conectados (por exemplo, headset e webcam)
- **Quando** abro as configurações
- **Então** o campo Microfone mostra "Padrão do Windows", o headset e a webcam, cada um uma vez só.

**CA1.2: gravar pelo microfone escolhido**
- **Dado** que escolhi o headset nas configurações e salvei
- **E** o microfone padrão do Windows é a webcam
- **Quando** gravo e falo apenas no headset
- **Então** o texto transcrito corresponde ao que falei no headset.

**CA1.3: escolha lembrada**
- **Dado** que escolhi o headset e salvei
- **Quando** fecho o app e abro de novo
- **Então** o campo Microfone continua mostrando o headset, e as gravações usam o headset.

**CA1.4: microfone conectado com as configurações já abertas**
- **Dado** que as configurações estão fechadas
- **Quando** conecto um microfone novo e abro as configurações
- **Então** o microfone novo aparece na lista sem precisar reiniciar o app.

**CA1.5: microfone escolhido desconectado**
- **Dado** que escolhi o headset e depois o desconectei
- **Quando** começo uma gravação
- **Então** o app grava pelo microfone padrão do Windows
- **E** mostra um aviso curto dizendo que o microfone escolhido não foi encontrado e que o padrão está sendo usado
- **E** a minha escolha (headset) continua salva, para voltar a ser usada quando ele for reconectado.

**CA1.6: microfone escolhido reconectado**
- **Dado** a situação do CA1.5
- **Quando** reconecto o headset e começo uma nova gravação
- **Então** o app volta a gravar pelo headset, sem eu precisar mexer nas configurações.

**CA1.7: nenhum microfone**
- **Dado** que não há nenhum microfone conectado
- **Quando** tento começar uma gravação
- **Então** a gravação não começa
- **E** o app mostra uma mensagem clara dizendo que nenhum microfone foi encontrado
- **E** volta ao estado de pronto, sem travar.

**CA1.8: troca durante a gravação**
- **Dado** que estou gravando
- **Quando** abro as configurações, troco o microfone e salvo
- **Então** a gravação atual continua e é transcrita normalmente
- **E** a próxima gravação já usa o microfone novo.

---

## Parte 2: ícone na bandeja e opção de esconder a bolinha

### Regras

- R2.1. Enquanto o app estiver aberto, um ícone do Whisper Local aparece na área de notificação do Windows, perto do relógio. É o mesmo ícone do app.
- R2.2. Ao passar o mouse sobre o ícone, aparece o nome do app e o estado atual: *Carregando modelo*, *Baixando modelo (NN%)*, *Pronto*, *Gravando*, *Transcrevendo* ou *Escolha um modelo* (primeira execução).
- R2.3. O ícone muda de aparência pelo menos enquanto o app está **gravando**, para dar para ver o estado mesmo com a bolinha escondida. Mudar também durante a transcrição é desejável.
- R2.4. O botão direito no ícone abre um menu com:
  - **Gravar** / **Parar** (o texto muda conforme o estado; fica desabilitado enquanto o modelo carrega ou baixa);
  - **Cancelar** (só aparece ou só fica habilitado enquanto grava ou transcreve);
  - **Mostrar bolinha** (opção marcável);
  - **Configurações…**;
  - **Iniciar com o Windows** (opção marcável, ver Parte 3);
  - **Sair**.
- R2.5. O clique duplo no ícone abre as configurações.
- R2.6. As configurações ganham a opção **"Mostrar bolinha na tela"**, ligada por padrão. Ela é a mesma opção do menu da bandeja: mudar em um lugar muda no outro.
- R2.7. Com a bolinha escondida, tudo continua funcionando: o atalho de gravar, o atalho de cancelar e a colagem do texto.
- R2.8. A preferência de mostrar ou esconder a bolinha é lembrada entre execuções.
- R2.9. Ao voltar a mostrar a bolinha, ela aparece na mesma posição de antes.
- R2.10. **Sair** no menu da bandeja faz o mesmo que o ✕ de fechar da bolinha: fecha o app por completo. Se houver uma gravação em andamento, ela é descartada.
- R2.11. Quando o app fecha, por qualquer caminho, o ícone some da bandeja e não fica um ícone "fantasma" até passar o mouse.
- R2.12. A bandeja garante que o app sempre pode ser alcançado. Por isso não existe opção para esconder o ícone da bandeja.

### Critérios de aceite

**CA2.1: ícone presente**
- **Dado** que abro o app
- **Então** o ícone do Whisper Local aparece na área de notificação enquanto o modelo ainda carrega
- **E** ao passar o mouse vejo "Whisper Local: Carregando modelo".

**CA2.2: estado no ícone**
- **Dado** que o app está pronto
- **Quando** começo a gravar pelo atalho
- **Então** o ícone da bandeja muda de aparência e a dica passa a dizer "Gravando"
- **E** quando paro e o texto é colado, o ícone volta ao normal e a dica volta a "Pronto".

**CA2.3: gravar pelo menu**
- **Dado** que o app está pronto e o cursor está num campo de texto
- **Quando** clico em **Gravar** no menu da bandeja, falo e depois clico em **Parar**
- **Então** o texto é colado no campo onde estava o foco antes de eu abrir o menu.

**CA2.4: esconder a bolinha pelo menu**
- **Dado** que a bolinha está visível
- **Quando** desmarco **Mostrar bolinha** no menu da bandeja
- **Então** a bolinha some na hora
- **E** nas configurações a opção "Mostrar bolinha na tela" aparece desmarcada.

**CA2.5: usar o app com a bolinha escondida**
- **Dado** que a bolinha está escondida
- **Quando** aperto o atalho, falo e aperto de novo
- **Então** o texto é colado normalmente
- **E** consigo acompanhar o estado pelo ícone da bandeja.

**CA2.6: cancelar com a bolinha escondida**
- **Dado** que a bolinha está escondida e estou gravando
- **Quando** aperto o atalho de cancelar, ou clico em **Cancelar** no menu da bandeja
- **Então** a gravação é descartada, nada é colado e o app volta a "Pronto".

**CA2.7: preferência lembrada**
- **Dado** que escondi a bolinha
- **Quando** fecho e abro o app de novo
- **Então** a bolinha continua escondida e o ícone da bandeja aparece.

**CA2.8: mostrar de novo na mesma posição**
- **Dado** que arrastei a bolinha para o canto da tela e depois a escondi
- **Quando** marco **Mostrar bolinha** de novo
- **Então** ela reaparece no mesmo canto.

**CA2.9: configurações pela bandeja**
- **Dado** que a bolinha está escondida
- **Quando** dou clique duplo no ícone da bandeja, ou escolho **Configurações…** no menu
- **Então** a tela de configurações abre.

**CA2.10: sair**
- **Dado** que o app está aberto
- **Quando** escolho **Sair** no menu da bandeja
- **Então** o app fecha, a bolinha some e o ícone some da bandeja imediatamente.

**CA2.11: sair pela bolinha**
- **Dado** que o app está aberto e a bolinha visível
- **Quando** fecho pelo ✕ da bolinha
- **Então** o ícone da bandeja também some imediatamente.

**CA2.12: primeira execução**
- **Dado** que é a primeira vez que abro o app
- **Então** a tela de boas-vindas aparece normalmente, mesmo que a preferência futura seja esconder a bolinha
- **E** o ícone da bandeja indica "Escolha um modelo" até eu concluir a escolha.

---

## Parte 3: iniciar com o Windows

### Regras

- R3.1. As configurações ganham a opção **"Iniciar com o Windows"**, **desligada por padrão**. O mesmo controle aparece no menu da bandeja (R2.4), e os dois sempre mostram o mesmo valor.
- R3.2. Ligada, o app abre sozinho quando o **usuário atual** entra no Windows. Não afeta outros usuários do computador e não pede permissão de administrador.
- R3.3. Desligada, o app deixa de abrir sozinho a partir do próximo login.
- R3.4. A opção sempre mostra a situação real: se a inicialização automática for removida por fora do app (por exemplo, pelo Gerenciador de Tarefas do Windows), a opção aparece desligada na próxima vez que eu olhar.
- R3.5. Quando abre sozinho, o app respeita as preferências de sempre: modelo, microfone e bolinha visível ou escondida. Ele não rouba o foco de nenhuma janela.
- R3.6. Abrir sozinho não pode deixar o login lento: o app aparece logo (ícone na bandeja e, se configurada, a bolinha) e o modelo carrega em segundo plano, como já acontece hoje.
- R3.7. **Uma instância só:** se o app já estiver aberto e eu tentar abrir de novo (pelo atalho da Área de Trabalho, por exemplo), não abre uma segunda cópia. A cópia que já está aberta mostra a bolinha (se estiver escondida, ela volta a aparecer) ou abre as configurações, para ficar claro que o app já estava rodando.
- R3.8. Se eu mover a pasta do app para outro lugar com a opção ligada, basta abrir o app uma vez pelo novo local para a inicialização automática passar a apontar para ele.
- R3.9. O README explica a nova opção e avisa que, para desinstalar, é preciso desligar "Iniciar com o Windows" antes de apagar a pasta.

### Critérios de aceite

**CA3.1: ligar**
- **Dado** que a opção "Iniciar com o Windows" está desligada
- **Quando** ligo a opção nas configurações e salvo, saio do Windows e entro de novo
- **Então** o app abre sozinho, com o ícone na bandeja, e fica pronto para ditar depois de carregar o modelo
- **E** nenhuma janela de confirmação ou pedido de administrador aparece.

**CA3.2: desligar**
- **Dado** que a opção está ligada
- **Quando** desligo a opção pelo menu da bandeja, saio do Windows e entro de novo
- **Então** o app não abre sozinho.

**CA3.3: padrão desligado**
- **Dado** que acabei de baixar o pacote, ou de rodar o `setup.bat`, e abri o app pela primeira vez
- **Então** a opção "Iniciar com o Windows" está desligada.

**CA3.4: preferências respeitadas**
- **Dado** que a opção está ligada e a bolinha está escondida
- **Quando** entro no Windows
- **Então** o app abre só com o ícone na bandeja, sem a bolinha, e o atalho de gravar funciona assim que o modelo terminar de carregar.

**CA3.5: não rouba o foco**
- **Dado** que a opção está ligada
- **Quando** entro no Windows e começo a digitar em outra janela enquanto o app abre
- **Então** o que eu digito continua indo para a janela em que estou.

**CA3.6: situação real**
- **Dado** que a opção está ligada
- **Quando** desativo o Whisper Local na aba "Inicializar" do Gerenciador de Tarefas e abro as configurações do app
- **Então** a opção "Iniciar com o Windows" aparece desligada.

**CA3.7: uma instância só**
- **Dado** que o app abriu sozinho no login e está com a bolinha escondida
- **Quando** dou dois cliques no atalho Whisper Local da Área de Trabalho
- **Então** não aparece um segundo ícone na bandeja nem uma segunda bolinha
- **E** o app que já estava aberto mostra a bolinha (ou as configurações)
- **E** o atalho de gravar continua funcionando normalmente, sem disparar duas vezes.

**CA3.8: pasta movida**
- **Dado** que a opção está ligada e eu movi a pasta do app para outro local
- **Quando** abro o app pelo novo local, saio do Windows e entro de novo
- **Então** o app abre sozinho a partir do novo local.

**CA3.9: funciona nos dois tipos de instalação**
- **Dado** que uso o pacote pronto, **ou** a instalação pelo `setup.bat`
- **Quando** ligo a opção e entro de novo no Windows
- **Então** o app abre sozinho nos dois casos.

---

## Definição de pronto

- Todos os critérios de aceite acima foram verificados manualmente no Windows 10 e no Windows 11, em uma conta sem administrador.
- Os critérios das Partes 1 e 3 foram verificados no pacote pronto e na instalação pelo `setup.bat`.
- Quem já usava o app antes e atualiza não perde nenhuma configuração: microfone em "Padrão do Windows", bolinha visível e "Iniciar com o Windows" desligado.
- O README foi atualizado com as três novidades e com o aviso de desinstalação (R3.9).
- Os testes automáticos existentes continuam passando, e as regras novas que não dependem de hardware estão cobertas por testes.

## Dúvidas em aberto

1. **Clique simples no ícone da bandeja:** deve gravar/parar, mostrar/esconder a bolinha ou não fazer nada? Nesta versão só o clique duplo (abre as configurações) e o botão direito (menu) têm ação.
2. **Aviso de microfone não encontrado (CA1.5):** onde ele aparece com a bolinha escondida? Uma notificação do Windows ou só a dica do ícone da bandeja?
3. **Instância já aberta (R3.7):** o comportamento preferido é mostrar a bolinha ou abrir as configurações?
4. **Iniciar com o Windows sem nenhum modelo escolhido:** se a pessoa ligar a opção e nunca concluir a tela de boas-vindas, o app deve mostrar a tela de boas-vindas no login ou abrir só na bandeja?
