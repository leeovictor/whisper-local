"""Whisper Local - ditado por voz para Windows usando openai/whisper.

Fluxo:
  1. Aperte o atalho global (padrão Ctrl+Alt+Espaço) ou clique na bolinha para gravar.
  2. Aperte/clique de novo para parar. O áudio é transcrito localmente pelo Whisper.
  3. O texto é colado onde estiver o foco do sistema (área de transferência + Ctrl+V).

Organização do pacote:
  core/  lógica do app, sem dependência de interface (testável)
  ui/    janelas Tk e desenho da bolinha
  app.py monta e liga as peças (ponto de entrada: main)
"""

__version__ = "1.2.0"
