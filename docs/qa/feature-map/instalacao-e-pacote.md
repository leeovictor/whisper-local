# Instalação (setup) e pacote portátil

- Última verificação: 2026-11-28 · commit `d533f6e`
- Tags: instalacao, distribuicao, ci, windows

## Visão geral
Duas formas de colocar o app numa máquina Windows sem instalador e sem administrador:
1. **Pacote portátil (CPU)**: zip publicado nas Releases do GitHub, com Python e bibliotecas embutidos.
2. **setup.bat** a partir do código-fonte: monta ambiente próprio, com PyTorch CUDA se houver GPU NVIDIA.

## Como o usuário aciona
- Pacote: baixar `WhisperLocal-<versão>-cpu.zip`, descompactar, abrir `Whisper Local.bat`; opcional `Criar atalho.bat`.
- Setup: dois cliques em `setup.bat` (aceita `-Cpu`, `-Gpu`, `-Model <nome>`, `-NoShortcut`, `-ShortcutOnly`).
- Uso diário (setup): atalho "Whisper Local" na Área de Trabalho ou `Whisper Local.bat` (abre sem console).
- Release: mantenedor envia uma tag `v*` ao GitHub.

## Fluxo principal: setup.bat
1. Baixa o `uv` para `tools\uv` (se ainda não existe).
2. Detecta GPU: `-Gpu`/`-Cpu` forçam; senão usa `nvidia-smi` (GPU encontrada → CUDA).
3. Cria `.venv` com Python 3.12 portátil em `tools\python` (recria do zero a cada execução).
4. Instala PyTorch (índice `cu126` ou `cpu`) e `requirements.txt`.
5. `config.json`: se não existe, cria com `turbo` (GPU) ou `small` (CPU), ou o `-Model`; se existe, mantém
   (aplicando `-Model`, se passado).
6. Baixa o modelo para `models\`.
7. Verifica importações e mostra o microfone padrão.
8. Cria o atalho "Whisper Local.lnk" na Área de Trabalho (também funciona com Área de Trabalho no OneDrive).
9. Mensagem verde "Pronto!"; a janela espera uma tecla (`pause`).

## Fluxo principal: pacote portátil
1. Usuário descompacta e abre `Whisper Local.bat` (usa `python\pythonw.exe`, sem console).
2. Sem `config.json` nem modelo: tela de boas-vindas (ver [primeira-execucao.md](primeira-execucao.md)).
3. `Criar atalho.bat` cria o atalho na Área de Trabalho apontando para a pasta atual.

## Fluxos alternativos
- `setup.bat -ShortcutOnly`: só recria o atalho; sem `.venv` → "Rode o setup completo primeiro." e sai com erro.
- `setup.bat -NoShortcut`: não cria o atalho.
- Mover a pasta do pacote: precisa rodar `Criar atalho.bat` de novo (o atalho guarda caminho absoluto).
- Release manual (Actions → Run workflow): gera o zip só como artefato por 7 dias, sem Release.

## Erros e comportamentos de exceção
- Qualquer passo do setup falhando: "ERRO: <mensagem>" em vermelho e código de saída 1.
- PowerShell bloqueado por política (`-ExecutionPolicy Bypass` não permitido): setup não roda (README orienta procurar a TI).
- Sem microfone, a verificação do passo 7 pode falhar e abortar o setup (ver Dúvidas).
- Pacote maior que 2 GB: o build só avisa; não caberia como anexo da Release.

## Regras e limites
- Tudo fica dentro da pasta do projeto/pacote (exceto o atalho e o cache temporário do Windows); desinstalar = apagar pasta e atalho.
- Pacote: só CPU; sem `.venv` e sem modelo; inclui `VERSION.txt`, `README.md`, `icon.ico`, `run.py`, `whisper_local\`.
- Para colar em programas executados como administrador, o app também precisa rodar como administrador.
- CI de testes (`tests.yml`): pytest em Windows/Python 3.12 a cada push na `main` e em pull requests, sem PyTorch/Whisper.

## Configurações que afetam o comportamento
| Configuração | Valores | Efeito |
|--------------|---------|--------|
| `-Cpu` / `-Gpu` | flags | força tipo de PyTorch e `use_gpu` do config novo |
| `-Model` | nome | modelo inicial no config e a baixar |
| `-Python` | versão, padrão 3.12 | versão do Python portátil |

## Dependências
- Windows 10+ (o build usa `tar.exe`), internet, GitHub (uv), download.pytorch.org, PyPI.

## Dados e arquivos envolvidos
- `tools\` (uv, Python, cache), `.venv\`, `models\`, `config.json`, atalho `.lnk` na Área de Trabalho.
- Build: `build\`, `dist\WhisperLocal-<versão>-cpu.zip`.

## Pontos de atenção para testes
- Máquina sem GPU, com GPU NVIDIA, com GPU sem driver (sem `nvidia-smi`).
- Usuário sem administrador; caminho da pasta com espaços e acentos; Área de Trabalho no OneDrive.
- Rodar o setup de novo com `config.json` existente (inclusive com `model: ""`, ver Dúvidas).
- Pacote portátil descompactado em pasta diferente de onde foi montado.
- Após o setup, a tela de boas-vindas não aparece (config já criado).

## Dúvidas em aberto
- Setup com `config.json` existente e `model: ""` (ex.: gravado pelo app) tenta baixar `whisper._MODELS['']`
  e deve falhar no passo 6. Não verificado em execução.
- Setup com config existente não atualiza `use_gpu` ao usar `-Cpu`/`-Gpu`.
- Se a verificação do microfone falhar por ausência de dispositivo, o setup inteiro é marcado como erro, embora o ambiente esteja pronto.

## Arquivos de código relacionados
- `setup.ps1`
- `setup.bat`
- `Whisper Local.bat`
- `scripts/build-package.ps1`
- `.github/workflows/release.yml`
- `.github/workflows/tests.yml`
- `requirements.txt`
