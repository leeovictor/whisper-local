# Changelog

O que muda em cada versão do Whisper Local. A descrição de cada Release no GitHub é tirada daqui.

Formato: cada versão tem um título `## [X.Y.Z] - AAAA-MM-DD` e as seções *Adicionado*, *Alterado* e
*Corrigido* (só as que tiverem itens).

## [1.2.0] - 2026-11-28

### Adicionado
- Escolha do **microfone** nas configurações. A lista mostra os microfones conectados; *Padrão do Windows*
  usa o que estiver como padrão na hora de gravar. Se o microfone escolhido estiver desconectado, o app grava
  pelo padrão e avisa com uma notificação; quando ele volta, passa a ser usado de novo.
- **Ícone na bandeja** (perto do relógio) que mostra o estado: carregando, baixando, pronto, gravando,
  transcrevendo. Fica vermelho ao gravar e ganha um ponto laranja ao transcrever.
- Menu do ícone da bandeja: **Gravar / Parar**, **Cancelar**, **Mostrar bolinha**, **Configurações…**,
  **Iniciar com o Windows** e **Sair**. Clique duplo abre as configurações.
- Opção **Mostrar bolinha na tela**: com a bolinha escondida, os atalhos e a colagem continuam funcionando.
- Opção **Iniciar com o Windows** (desligada por padrão, só para o seu usuário, sem administrador). Ao abrir
  assim, o app não rouba o foco e carrega o modelo em segundo plano.
- Avisos por notificação quando não há microfone ou ele não pode ser aberto.

### Alterado
- Abrir o app de novo com ele já aberto não cria uma segunda cópia: só mostra a bolinha.
- Para desinstalar, desligue **Iniciar com o Windows** antes de apagar a pasta (é a única coisa fora dela).

## [1.1.0] - 2026-11-28

### Alterado
- O código foi reorganizado em módulos, sem mudar o funcionamento do app.
- O app passa a ser iniciado por `run.py`. Atalhos criados com a versão 1.0.0 precisam ser recriados
  (rode **Criar atalho.bat**).
- Registro de erros em `logs\whisper_local.log`.

## [1.0.0] - 2026-11-28

### Adicionado
- Ditado por voz 100% local: grava pelo microfone, transcreve com o Whisper e cola o texto onde estiver o foco.
- Bolinha flutuante que não rouba o foco: fica vermelha ao gravar e mostra um arco animado ao transcrever.
- Atalho global configurável (padrão **Ctrl+Alt+Espaço**) e cancelamento com **Esc** ou pelo botão.
- Colagem pela área de transferência, devolvendo depois o que estava copiado antes.
- Configurações: atalhos, escolha do modelo (com o recomendado para o seu hardware destacado) e uso da GPU.
- Download de modelos com barra de progresso, verificação de integridade e opção de interromper.
- Tela de boas-vindas na primeira vez para escolher o modelo.
- Pacote portátil (.zip, versão para CPU) com Python embutido: não precisa instalar nem ser administrador.
- `setup.bat` para instalar com aceleração por GPU NVIDIA (CUDA), tudo dentro da pasta do projeto.
