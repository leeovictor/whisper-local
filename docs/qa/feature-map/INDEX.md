# Mapa de funcionalidades: Whisper Local

Tipo de aplicação: app desktop Windows (Python + Tk), ditado por voz local com Whisper
Como executar: `Whisper Local.bat` ou `.venv\Scripts\python run.py [opções]` (ver README)
Testes automatizados existentes: pytest em `tests/` (estados, controlador com dublês, config, atalhos, modelos, desenho da bolinha); CI em `.github/workflows/tests.yml`

| Funcionalidade | Descrição | Documento | Tags | Última verificação |
|----------------|-----------|-----------|------|--------------------|
| Ditado por voz | Grava, transcreve localmente e cola o texto no app em foco | [ditado-por-voz.md](ditado-por-voz.md) | audio, transcricao, clipboard | `d533f6e` 2026-11-28 |
| Cancelamento | Esc ou ✕ descartam gravação/transcrição em andamento | [cancelamento.md](cancelamento.md) | atalhos, ui, estados | `d533f6e` 2026-11-28 |
| Bolinha flutuante | Janela sempre no topo: estados visuais, clique, arrastar, botões laterais | [bolinha-flutuante.md](bolinha-flutuante.md) | ui, estados, janela | `d533f6e` 2026-11-28 |
| Primeira execução | Tela de boas-vindas sem config.json: escolha e download do modelo | [primeira-execucao.md](primeira-execucao.md) | onboarding, modelos | `d533f6e` 2026-11-28 |
| Configurações | Janela de atalhos, GPU e modelo, com validação | [configuracoes.md](configuracoes.md) | ui, configuracao, atalhos | `d533f6e` 2026-11-28 |
| Modelos | Catálogo, recomendação, download com SHA-256, carregamento GPU/CPU, estado de erro | [modelos.md](modelos.md) | modelos, download, gpu | `d533f6e` 2026-11-28 |
| Config e CLI | config.json (campos, validação) e opções de linha de comando | [config-e-cli.md](config-e-cli.md) | configuracao, cli | `d533f6e` 2026-11-28 |
| Instalação e pacote | setup.bat, pacote portátil CPU, Release automática | [instalacao-e-pacote.md](instalacao-e-pacote.md) | instalacao, distribuicao, ci | `d533f6e` 2026-11-28 |
| Logs | Log em arquivo com rotação; única fonte de muitos erros | [logs.md](logs.md) | diagnostico | `d533f6e` 2026-11-28 |
