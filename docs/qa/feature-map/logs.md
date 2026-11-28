# Logs

- Última verificação: 2026-11-28 · commit `d533f6e`
- Tags: diagnostico, arquivos

## Visão geral
Como o app roda sem console (`pythonw`), erros e eventos ficam registrados em arquivo. É a única
forma de ver a maioria das falhas, que não têm aviso visual.

## Como o usuário aciona
- Automático. O arquivo fica em `logs\whisper_local.log` na pasta do app.
- Para ver no console: rodar com `python` em vez de `pythonw` (ex.: `.venv\Scripts\python run.py`).

## Fluxo principal
1. Ao abrir, cria a pasta `logs\` se necessário e registra "Whisper Local <versão> iniciando (log: <caminho>)".
2. Durante o uso, registra eventos e erros (ver lista abaixo).

## O que é registrado
- Início do app, modelo carregado e dispositivo (cuda/cpu), downloads concluídos/interrompidos.
- Duração de cada áudio gravado; **texto transcrito** com o tempo de transcrição; textos descartados por cancelamento.
- "Gravação muito curta", "Nada reconhecido", "Cancelado.", "Erro ao colar (área de transferência)".
- Erros com stack trace: microfone, transcrição, carregamento do modelo, download, atalho inválido,
  `config.json` inválido, erros da interface Tk, exceções não tratadas em threads.

## Fluxos alternativos
- Com console disponível (`python`): as mensagens também aparecem no console (só o texto, sem data).

## Erros e comportamentos de exceção
- Exceções na interface ou em threads em segundo plano não fecham o app: são registradas e o app segue.

## Regras e limites
- Nível INFO. Formato: `AAAA-MM-DD HH:MM:SS NIVEL logger: mensagem`. UTF-8.
- Rotação: 1 MB por arquivo, mantém 3 anteriores (`whisper_local.log.1` a `.3`).

## Configurações que afetam o comportamento
Nenhuma.

## Dependências
- Pasta do app com permissão de escrita.

## Dados e arquivos envolvidos
- `logs\whisper_local.log` e rotações.

## Pontos de atenção para testes
- Privacidade: o texto ditado fica gravado em disco em texto puro.
- Rotação ao passar de 1 MB.
- Pasta sem permissão de escrita: o app provavelmente não abre (ver Dúvidas).
- Usar o log como oráculo nos testes de erros silenciosos (microfone, colar, download).

## Dúvidas em aberto
- Falha ao criar a pasta/arquivo de log não é tratada; o efeito (app não abre, sem mensagem) não foi verificado.

## Arquivos de código relacionados
- `whisper_local/logging_setup.py`
- `whisper_local/ui/dispatcher.py`
- `whisper_local/app.py`
