<#
  Monta o pacote portátil do Whisper Local (versão CPU) em dist\.

  O pacote é uma pasta zipada com um Python portátil já com todas as bibliotecas.
  Não tem instalador, não usa .venv (que não pode ser movido de pasta) e não inclui
  modelo: o app baixa o modelo recomendado na primeira vez que abrir.

  Uso:
    .\scripts\build-package.ps1 -Version v1.0.0

  Usado também pelo GitHub Actions (.github\workflows\release.yml).
#>
param(
    [string]$Version = "dev",
    [string]$Python = "3.12"
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Root    = Split-Path $PSScriptRoot -Parent
$Build   = Join-Path $Root "build"
$Dist    = Join-Path $Root "dist"
$AppName = "WhisperLocal"
$Stage   = Join-Path $Build $AppName
$PyDir   = Join-Path $Stage "python"
$PyExe   = Join-Path $PyDir "python.exe"
$ZipName = "$AppName-$Version-cpu.zip"

$env:UV_CACHE_DIR = Join-Path $Build "cache"
$env:UV_LINK_MODE = "copy"

function Step($msg) { Write-Host "`n==> $msg" -ForegroundColor Cyan }
function Check($what) { if ($LASTEXITCODE -ne 0) { throw "Falhou: $what (código $LASTEXITCODE)" } }
function Get-SizeMB($path) {
    [math]::Round(((Get-ChildItem $path -Recurse -File | Measure-Object Length -Sum).Sum / 1MB))
}

# 1. uv ----------------------------------------------------------------------
Step "uv"
$uvDir = Join-Path $Build "uv"
$uv = Get-ChildItem $uvDir -Recurse -Filter uv.exe -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $uv) {
    New-Item -ItemType Directory -Force $uvDir | Out-Null
    $zip = Join-Path $Build "uv.zip"
    Invoke-WebRequest "https://github.com/astral-sh/uv/releases/latest/download/uv-x86_64-pc-windows-msvc.zip" -OutFile $zip -UseBasicParsing
    Expand-Archive $zip -DestinationPath $uvDir -Force
    Remove-Item $zip
    $uv = Get-ChildItem $uvDir -Recurse -Filter uv.exe | Select-Object -First 1
}
$Uv = $uv.FullName
& $Uv --version; Check "uv"

# 2. Python portátil ---------------------------------------------------------
Step "Python $Python portátil"
if (Test-Path $Stage) { Remove-Item $Stage -Recurse -Force }
New-Item -ItemType Directory -Force $Stage | Out-Null
$pyInstall = Join-Path $Build "python-install"
& $Uv python install $Python --install-dir $pyInstall; Check "baixar Python"
$src = Get-ChildItem $pyInstall -Directory | Where-Object { $_.Name -like "cpython-$Python*-windows-x86_64-*" } |
       Sort-Object Name -Descending | Select-Object -First 1
if (-not $src) { throw "Python $Python não encontrado em $pyInstall" }
Copy-Item $src.FullName $PyDir -Recurse
Remove-Item (Join-Path $PyDir "Lib\EXTERNALLY-MANAGED") -ErrorAction SilentlyContinue
& $PyExe --version; Check "Python"

# 3. Bibliotecas -------------------------------------------------------------
Step "PyTorch (CPU) e dependências"
& $Uv pip install --python $PyExe torch --index-url "https://download.pytorch.org/whl/cpu"; Check "PyTorch"
& $Uv pip install --python $PyExe -r (Join-Path $Root "requirements.txt"); Check "dependências"

# 4. Limpeza (arquivos que só servem para compilar código, não para rodar) ---
Step "Limpeza"
$before = Get-SizeMB $Stage
$torch = Join-Path $PyDir "Lib\site-packages\torch"
Remove-Item (Join-Path $torch "include") -Recurse -Force -ErrorAction SilentlyContinue
Get-ChildItem (Join-Path $torch "lib") -Filter *.lib -ErrorAction SilentlyContinue | Remove-Item -Force
# executáveis gerados pelo pip guardam caminhos absolutos desta máquina
Remove-Item (Join-Path $PyDir "Scripts") -Recurse -Force -ErrorAction SilentlyContinue
Get-ChildItem $Stage -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse -Force
Write-Host "Tamanho: $before MB -> $(Get-SizeMB $Stage) MB"

# 5. Arquivos do app ---------------------------------------------------------
Step "Arquivos do app"
foreach ($f in "run.py", "icon.ico", "README.md") {
    Copy-Item (Join-Path $Root $f) $Stage
}
Copy-Item (Join-Path $Root "whisper_local") (Join-Path $Stage "whisper_local") -Recurse
Get-ChildItem (Join-Path $Stage "whisper_local") -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse -Force
$utf8 = New-Object Text.UTF8Encoding $false
[IO.File]::WriteAllText((Join-Path $Stage "VERSION.txt"), "$Version`r`n", $utf8)

$launcher = "@echo off`r`nrem Abre o Whisper Local.`r`nstart `"`" `"%~dp0python\pythonw.exe`" `"%~dp0run.py`"`r`n"
[IO.File]::WriteAllText((Join-Path $Stage "Whisper Local.bat"), $launcher, [Text.Encoding]::ASCII)

$shortcutPs1 = @'
# Cria o atalho "Whisper Local" na Área de Trabalho apontando para esta pasta.
$root = $PSScriptRoot
$desktop = [Environment]::GetFolderPath("Desktop")
$s = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $desktop "Whisper Local.lnk"))
$s.TargetPath       = Join-Path $root "python\pythonw.exe"
$s.Arguments        = '"' + (Join-Path $root "run.py") + '"'
$s.WorkingDirectory = $root
$s.IconLocation     = (Join-Path $root "icon.ico") + ",0"
$s.Description      = "Ditado por voz com Whisper"
$s.Save()
Write-Host "Atalho criado na Área de Trabalho."
'@
[IO.File]::WriteAllText((Join-Path $Stage "criar-atalho.ps1"), $shortcutPs1, (New-Object Text.UTF8Encoding $true))
$shortcutBat = "@echo off`r`nrem Cria o atalho na Area de Trabalho.`r`npowershell -NoProfile -ExecutionPolicy Bypass -File `"%~dp0criar-atalho.ps1`"`r`npause`r`n"
[IO.File]::WriteAllText((Join-Path $Stage "Criar atalho.bat"), $shortcutBat, [Text.Encoding]::ASCII)

# 6. Teste rápido ------------------------------------------------------------
Step "Teste"
Push-Location $Stage
try {
    & $PyExe -c "import torch, whisper, sounddevice, keyboard, pyperclip, PIL, whisper_local.app; print('ok - torch', torch.__version__)"
    Check "importar bibliotecas"
} finally { Pop-Location }
Get-ChildItem $Stage -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse -Force

# 7. Zip ---------------------------------------------------------------------
Step "Compactando $ZipName"
New-Item -ItemType Directory -Force $Dist | Out-Null
$zipPath = Join-Path $Dist $ZipName
if (Test-Path $zipPath) { Remove-Item $zipPath }
# tar.exe (bsdtar) vem no Windows 10+ e não tem o limite de 2 GB do Compress-Archive
& tar.exe -a -c -f $zipPath -C $Build $AppName; Check "compactar"
$zipMB = [math]::Round((Get-Item $zipPath).Length / 1MB)
Write-Host "`nPacote pronto: $zipPath ($zipMB MB)" -ForegroundColor Green
if ($zipMB -ge 2000) { Write-Warning "Maior que 2 GB: não cabe como anexo de Release do GitHub." }
