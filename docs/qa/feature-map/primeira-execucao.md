# Primeira execução (tela de boas-vindas)

- Última verificação: 2026-11-28 · commit `d533f6e`
- Tags: onboarding, configuracao, modelos

## Visão geral
Quando o app abre sem `config.json`, ele não carrega modelo: detecta a GPU e mostra uma tela de
boas-vindas para o usuário escolher o modelo de transcrição, que é baixado uma única vez.
Caso típico: pacote portátil recém-descompactado.

## Como o usuário aciona
- Automático: abrir o app sem `config.json` na pasta raiz.
- Se a tela for fechada sem concluir: clique na bolinha, atalho de gravar, ⚙ ou clique direito a reabrem.

## Fluxo principal
1. App abre; bolinha cinza com arco girando (LOADING) enquanto detecta a GPU (importa o PyTorch, pode demorar).
2. Estado muda para SETUP (bolinha cinza com trilha) e a janela "Bem-vindo ao Whisper Local" abre
   **centralizada** na tela, com texto de boas-vindas.
3. A janela tem as mesmas seções das configurações (ver [configuracoes.md](configuracoes.md)):
   atalhos, GPU e modelos. O modelo recomendado (`turbo` com GPU, `small` sem GPU) já vem marcado e com "★ recomendado".
4. Botão principal: **"Baixar e começar"** se o modelo selecionado não está baixado; **"Começar"** se já está.
   Uma dica abaixo informa o tamanho do download.
5. Ao clicar, o modelo é baixado com barra de progresso na própria janela (ver [modelos.md](modelos.md)).
6. Concluído o download, a janela fecha, o `config.json` é criado com as escolhas e o modelo é carregado
   (LOADING → IDLE). A partir daí o app está pronto para ditar.

## Fluxos alternativos
- Fechar a janela (X ou "Cancelar") sem concluir: o app fica em SETUP; nada é salvo; reabre ao clicar na bolinha.
- "Parar" durante o download: interrompe, mostra "Download interrompido."; o usuário pode tentar de novo.
- Modelo já presente em `models/`: botão "Começar", sem download.
- Próximas aberturas (com `config.json` existente): a tela não aparece; o app carrega o modelo direto.

## Erros e comportamentos de exceção
- Falha no download (sem internet, arquivo corrompido): mensagem "Erro ao baixar: <erro>" em vermelho
  na janela; continua aberta para nova tentativa.
- Detecção de GPU sem resposta ainda: a opção "Usar GPU" aparece desabilitada com "(verificando…)". Na prática a
  tela só abre após a detecção.

## Regras e limites
- "Primeira execução" = **ausência do arquivo `config.json`**, decidida só na abertura do app.
- Qualquer gravação do `config.json` (salvar configurações ou **arrastar a bolinha**) encerra a condição de primeira execução para as próximas aberturas.
- Enquanto a tela está aberta, atalhos globais ficam desligados.

## Configurações que afetam o comportamento
| Configuração | Valores | Efeito |
|--------------|---------|--------|
| existência de `config.json` | existe / não existe | decide se a tela aparece |
| `--model` etc. | CLI | não impedem a tela; valores aparecem como iniciais (ver Dúvidas) |

## Dependências
- [modelos.md](modelos.md) (catálogo, recomendação, download), [configuracoes.md](configuracoes.md), conexão com a internet para baixar.

## Dados e arquivos envolvidos
- Cria `config.json`; grava o modelo em `models/<arquivo>.pt` (temporário `.part` durante o download).

## Pontos de atenção para testes
- Pacote portátil limpo: fluxo completo com e sem GPU NVIDIA.
- Arrastar a bolinha antes de concluir a tela: cria `config.json` com `model: ""`; na próxima abertura
  não há boas-vindas e o app tenta baixar o recomendado direto pela bolinha (DOWNLOADING).
- Fechar a tela e reabrir várias vezes.
- Sem internet na primeira execução.
- Fechar o app (✕ lateral) com download em andamento na tela.

## Dúvidas em aberto
- O `setup.ps1` sempre cria `config.json`; quem instala pelo setup nunca vê a tela de boas-vindas.
  Não está claro se é intencional (o README sugere que a tela aparece "na primeira vez").
- Com `--model` na linha de comando na 1ª execução, a tela aparece com o modelo da CLI pré-selecionado; não verificado se é o desejado.

## Arquivos de código relacionados
- `whisper_local/app.py`
- `whisper_local/core/controller.py`
- `whisper_local/ui/settings_window.py`
- `whisper_local/config.py`
