<#
  Prepara o Whisper Local nesta pasta, sem instalador e sem administrador.

  - Baixa o uv (ferramenta portátil, só um .zip) para .\tools\uv
  - Baixa um Python portátil para .\tools\python
  - Cria o ambiente .\.venv e instala PyTorch (GPU/CUDA ou CPU) + dependências
  - Baixa o modelo do Whisper para .\models

  Nada é gravado fora desta pasta (exceto o cache temporário do Windows).

  Uso (normalmente pelo setup.bat):
    .\setup.ps1                 # detecta GPU NVIDIA automaticamente
    .\setup.ps1 -Cpu            # força a versão só CPU
    .\setup.ps1 -Gpu            # força a versão CUDA
    .\setup.ps1 -Model small    # escolhe o modelo inicial
#>
param(
    [switch]$Cpu,
    [switch]$Gpu,
    [string]$Model = "",
    [string]$Python = "3.12",
    [switch]$ShortcutOnly,     # só (re)cria o atalho na Área de Trabalho
    [switch]$NoShortcut        # não cria o atalho
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"   # deixa o Invoke-WebRequest muito mais rápido
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Root   = $PSScriptRoot
$Tools  = Join-Path $Root "tools"
$UvDir  = Join-Path $Tools "uv"
$Venv   = Join-Path $Root ".venv"
$VenvPy = Join-Path $Venv "Scripts\python.exe"
$Models = Join-Path $Root "models"
$Config = Join-Path $Root "config.json"

# mantém o Python e o cache do uv dentro da pasta do projeto
$env:UV_PYTHON_INSTALL_DIR = Join-Path $Tools "python"
$env:UV_CACHE_DIR          = Join-Path $Tools "cache"
$env:UV_PYTHON_PREFERENCE  = "only-managed"
$env:UV_LINK_MODE          = "copy"

function Step($msg) { Write-Host "`n==> $msg" -ForegroundColor Cyan }
function Check($what) { if ($LASTEXITCODE -ne 0) { throw "Falhou: $what (código $LASTEXITCODE)" } }

function New-DesktopShortcut {
    $desktop = [Environment]::GetFolderPath("Desktop")   # funciona com Área de Trabalho no OneDrive
    $lnk = Join-Path $desktop "Whisper Local.lnk"
    $shell = New-Object -ComObject WScript.Shell
    $s = $shell.CreateShortcut($lnk)
    $s.TargetPath       = Join-Path $Venv "Scripts\pythonw.exe"
    $s.Arguments        = '"' + (Join-Path $Root "whisper_local.py") + '"'
    $s.WorkingDirectory = $Root
    $s.IconLocation     = (Join-Path $Root "icon.ico") + ",0"
    $s.Description      = "Ditado por voz com Whisper"
    $s.Save()
    Write-Host "Atalho criado: $lnk"
}

if ($ShortcutOnly) {
    if (-not (Test-Path $VenvPy)) { Write-Host "Rode o setup completo primeiro." -ForegroundColor Red; exit 1 }
    New-DesktopShortcut
    exit 0
}

try {
    # 1. uv ------------------------------------------------------------------
    Step "Ferramenta uv"
    $uv = Get-ChildItem $UvDir -Recurse -Filter uv.exe -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $uv) {
        New-Item -ItemType Directory -Force $UvDir | Out-Null
        $zip = Join-Path $Tools "uv.zip"
        Write-Host "Baixando uv…"
        Invoke-WebRequest "https://github.com/astral-sh/uv/releases/latest/download/uv-x86_64-pc-windows-msvc.zip" -OutFile $zip -UseBasicParsing
        Expand-Archive $zip -DestinationPath $UvDir -Force
        Remove-Item $zip
        $uv = Get-ChildItem $UvDir -Recurse -Filter uv.exe | Select-Object -First 1
    }
    $Uv = $uv.FullName
    & $Uv --version; Check "uv"

    # 2. GPU ou CPU ----------------------------------------------------------
    Step "Placa de vídeo"
    if ($Gpu) { $useGpu = $true }
    elseif ($Cpu) { $useGpu = $false }
    else {
        $useGpu = $false
        if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
            $gpuName = & nvidia-smi --query-gpu=name --format=csv,noheader 2>$null
            if ($LASTEXITCODE -eq 0 -and $gpuName) { $useGpu = $true; Write-Host "GPU NVIDIA encontrada: $gpuName" }
        }
    }
    if ($useGpu) { Write-Host "Usando PyTorch com CUDA (GPU)." } else { Write-Host "Sem GPU NVIDIA: usando PyTorch só CPU." }

    # 3. Python + ambiente ---------------------------------------------------
    Step "Python $Python e ambiente virtual"
    & $Uv venv $Venv --python $Python --clear; Check "criar .venv"

    # 4. PyTorch -------------------------------------------------------------
    Step "PyTorch"
    if ($useGpu) { $index = "https://download.pytorch.org/whl/cu126" }
    else { $index = "https://download.pytorch.org/whl/cpu" }
    & $Uv pip install --python $VenvPy torch --index-url $index; Check "instalar PyTorch"

    # 5. Demais dependências -------------------------------------------------
    Step "Dependências"
    & $Uv pip install --python $VenvPy -r (Join-Path $Root "requirements.txt"); Check "instalar dependências"

    # 6. Configuração inicial ------------------------------------------------
    Step "Configuração"
    if (Test-Path $Config) {
        $cfg = Get-Content $Config -Raw | ConvertFrom-Json
        if ($Model) { $cfg.model = $Model }
        Write-Host "config.json já existe; mantido."
    } else {
        if (-not $Model) { if ($useGpu) { $Model = "turbo" } else { $Model = "small" } }
        $cfg = [ordered]@{
            hotkey = "ctrl+alt+space"; cancel_hotkey = "esc"; model = $Model
            language = "pt"; restore_clipboard_delay = 1.5; use_gpu = $useGpu
        }
        Write-Host "config.json criado (modelo: $Model)."
    }
    $json = $cfg | ConvertTo-Json
    [IO.File]::WriteAllText($Config, $json, (New-Object Text.UTF8Encoding $false))

    # 7. Modelo do Whisper ---------------------------------------------------
    Step "Modelo '$($cfg.model)' do Whisper"
    $code = "import whisper; whisper._download(whisper._MODELS['$($cfg.model)'], r'$Models', False); print('ok')"
    & $VenvPy -c $code; Check "baixar modelo"

    # 8. Verificação ---------------------------------------------------------
    Step "Verificação"
    & $VenvPy -c "import torch, whisper, sounddevice, keyboard, PIL; print('PyTorch', torch.__version__, '| CUDA:', torch.cuda.is_available()); print('Microfone:', sounddevice.query_devices(kind='input')['name'])"
    Check "verificação"

    # 9. Atalho --------------------------------------------------------------
    if (-not $NoShortcut) {
        Step "Atalho na Área de Trabalho"
        New-DesktopShortcut
    }

    Write-Host "`nPronto! Abra o app pelo atalho 'Whisper Local' na Área de Trabalho (ou por 'Whisper Local.bat')." -ForegroundColor Green
}
catch {
    Write-Host "`nERRO: $_" -ForegroundColor Red
    exit 1
}
