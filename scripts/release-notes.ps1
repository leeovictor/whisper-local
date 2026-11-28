# Monta a descrição da Release de uma versão: a seção dela no CHANGELOG.md primeiro,
# depois as instruções de instalação. Falha se a versão não estiver no CHANGELOG.md.
#
#   pwsh scripts/release-notes.ps1 -Version v1.2.0 [-ZipName WhisperLocal-v1.2.0-cpu.zip] [-Out notes.md]
param(
    [Parameter(Mandatory)][string]$Version,
    [string]$ZipName = "WhisperLocal-$Version-cpu.zip",
    [string]$Changelog = (Join-Path $PSScriptRoot '..\CHANGELOG.md'),
    [string]$Out
)
$ErrorActionPreference = 'Stop'

$number = $Version -replace '^v', ''
$lines = Get-Content -LiteralPath $Changelog -Encoding utf8
$header = "^## \[$([regex]::Escape($number))\]"
$start = -1
for ($i = 0; $i -lt $lines.Count; $i++) {
    if ($lines[$i] -match $header) { $start = $i + 1; break }
}
if ($start -lt 0) {
    throw "A versão $number não está no CHANGELOG.md. Adicione a seção '## [$number] - AAAA-MM-DD' antes de criar a tag."
}
$end = $lines.Count
for ($i = $start; $i -lt $lines.Count; $i++) {
    if ($lines[$i] -match '^## ') { $end = $i; break }
}
$section = ($lines[$start..($end - 1)] -join "`n").Trim()
if (-not $section) { throw "A seção da versão $number no CHANGELOG.md está vazia." }

$notes = @"
$section

## Como instalar

1. Baixe **$ZipName** abaixo e descompacte numa pasta sua (por exemplo, Documentos).
2. Abra **Whisper Local.bat** (ou rode **Criar atalho.bat** para ter um atalho na Área de Trabalho).
3. Na primeira vez, escolha o modelo; ele é baixado uma única vez.

Não precisa instalar nada nem ser administrador. Versão para CPU; com GPU NVIDIA, use o ``setup.bat`` do código-fonte para ter aceleração por CUDA.
"@

if ($Out) { Set-Content -LiteralPath $Out -Value $notes -Encoding utf8NoBOM } else { $notes }
