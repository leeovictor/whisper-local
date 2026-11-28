# Persistência (config.json) e opções de linha de comando

- Última verificação: 2026-11-28 · commit `d533f6e`
- Tags: configuracao, cli, arquivos

## Visão geral
As preferências do usuário ficam em `config.json` na pasta raiz do app. Opções de linha de comando
podem sobrescrevê-las ao abrir o app, e algumas opções existem só na linha de comando.

## Como o usuário aciona
- Indiretamente pela interface (salvar configurações, arrastar a bolinha).
- Editando `config.json` à mão.
- Argumentos ao abrir: `python run.py ...`, `python -m whisper_local ...` ou `Whisper Local.bat ...` (repassa os argumentos).

## Campos do config.json
| Campo | Tipo | Padrão | Editável na interface |
|-------|------|--------|-----------------------|
| `hotkey` | string | `ctrl+alt+space` | sim |
| `cancel_hotkey` | string | `esc` | sim |
| `model` | string | `""` (recomendado) | sim |
| `use_gpu` | bool | `true` | sim |
| `language` | string | `pt` (`""` = detectar) | não |
| `restore_clipboard_delay` | número | `1.5` | não |
| `position` | `[x, y]` ou `null` | `null` | sim (arrastando) |

## Opções de linha de comando
| Opção | Efeito | Salva no config? |
|-------|--------|------------------|
| `--model` | sobrescreve `model` | só se algo gravar o config depois (ver Regras) |
| `--language` | sobrescreve `language` | idem |
| `--hotkey` | sobrescreve `hotkey` | idem |
| `--cancel-hotkey` | sobrescreve `cancel_hotkey` | idem |
| `--cpu` | força CPU | nunca |
| `--fp16` | fp16 na GPU | nunca |
| `--no-trailing-space` | sem espaço após o texto | nunca |
| `--version` | mostra "Whisper Local 1.1.0" e sai | — |

## Fluxo principal (abrir)
1. Lê `config.json` (aceita UTF-8 com ou sem BOM).
2. Para cada campo conhecido com tipo válido, usa o valor do arquivo; os demais ficam no padrão.
3. Aplica as opções da CLI por cima.
4. Se o arquivo não existia, entra no fluxo de [primeira-execucao.md](primeira-execucao.md).

## Fluxos alternativos
- Chaves desconhecidas: ignoradas na leitura e **removidas** na próxima gravação.
- Valor com tipo errado (ex.: `use_gpu: "sim"`): ignorado com aviso no log; usa o padrão.
- Inteiro onde se espera número decimal (`restore_clipboard_delay: 2`): aceito como 2.0.
- `--language ""`: detecção automática de idioma.

## Erros e comportamentos de exceção
- JSON inválido ou arquivo ilegível: aviso no log ("config.json inválido, usando padrões"); app abre com padrões.
  Como o arquivo existe, **não** é primeira execução; a próxima gravação sobrescreve o arquivo inválido.
- Atalho inválido no config ou CLI: atalho não é registrado (log "Atalho inválido"); a bolinha continua funcionando por clique.

## Regras e limites
- A gravação é sempre do arquivo inteiro (JSON indentado, UTF-8 sem BOM), com todos os campos.
- Valores vindos da CLI ficam em memória e **são gravados** no `config.json` se o usuário salvar configurações ou arrastar a bolinha.
- Os caminhos (`config.json`, `models/`, `logs/`, `icon.ico`) são relativos à pasta que contém o pacote `whisper_local`, não ao diretório atual.

## Dependências
- [configuracoes.md](configuracoes.md), [bolinha-flutuante.md](bolinha-flutuante.md), [instalacao-e-pacote.md](instalacao-e-pacote.md) (o setup cria o config).

## Dados e arquivos envolvidos
- `config.json` na raiz do app.

## Pontos de atenção para testes
- `config.json` vazio, com BOM, com JSON inválido, com chaves extras, com tipos errados.
- `position` com tipo inválido (o tipo não é validado porque o padrão é `null`).
- `bool` em campo numérico (`restore_clipboard_delay: true` vira 1.0).
- Abrir com `--model tiny`, salvar configurações sem mudar nada, reabrir sem CLI: `tiny` persistiu.
- Pasta do app sem permissão de escrita (gravação do config/log).

## Dúvidas em aberto
- Erro ao gravar o `config.json` (disco cheio, sem permissão) não é tratado; efeito na interface não verificado.
- Não está claro se a persistência de valores da CLI é intencional.

## Arquivos de código relacionados
- `whisper_local/config.py`
- `whisper_local/app.py`
- `whisper_local/paths.py`
- `whisper_local/__main__.py`
- `run.py`
