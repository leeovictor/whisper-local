"""Cores, fontes e tamanhos da interface."""

# --- janelas ---
BG = "#111827"
PANEL = "#1f2937"
FIELD = "#111827"
FG = "#e5e7eb"
MUTED = "#9ca3af"
DISABLED = "#6b7280"
ACCENT = "#3b82f6"
ACCENT_ACTIVE = "#2563eb"
BUTTON = "#374151"
BUTTON_ACTIVE = "#4b5563"
WARNING = "#fbbf24"
SUCCESS = "#34d399"
DANGER = "#f87171"
FONT = "Segoe UI"
MONO = "Consolas"

# --- bolinha ---
KEY = "#010203"  # cor "transparente" da janela da bolinha
KEY_RGB = (1, 2, 3)
SS = 4  # supersampling do desenho
UI_SCALE = 2 / 3  # tamanho da bolinha (1 = 52 px)
D = round(52 * UI_SCALE)  # diâmetro da bolinha principal
PAD = round(8 * UI_SCALE)  # espaço em volta para o anel animado
MAIN = D + 2 * PAD  # lado da imagem principal
SIDE = round(34 * UI_SCALE)  # faixa à esquerda para os botões pequenos
SMALL = round(26 * UI_SCALE)  # diâmetro dos botões pequenos
