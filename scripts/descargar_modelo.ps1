[CmdletBinding()]
param(
    [ValidateNotNullOrEmpty()]
    [string]$Url = 'https://github.com/EliasibRamirez/THE_AVENGERZ/releases/latest/download/A22_INFERENCE.zip',

    [string]$Destino
)

$ErrorActionPreference = 'Stop'
$raiz = Split-Path -Parent $PSScriptRoot
if (-not $Destino) {
    $Destino = Join-Path $raiz 'models\A22_INFERENCE.zip'
}
$hashFile = Join-Path $raiz 'models\A22_INFERENCE_SHA256.txt'
if (-not (Test-Path -LiteralPath $hashFile -PathType Leaf)) {
    throw "No existe el manifiesto SHA-256: $hashFile"
}

$linea = Get-Content -LiteralPath $hashFile -TotalCount 1
$esperado = ($linea -split '\s+')[0].ToLowerInvariant()
if ($esperado -notmatch '^[a-f0-9]{64}$') {
    throw 'El archivo de SHA-256 no tiene un hash valido.'
}

$directorio = Split-Path -Parent $Destino
New-Item -ItemType Directory -Force -Path $directorio | Out-Null
$temporal = "$Destino.download"
try {
    Invoke-WebRequest -Uri $Url -OutFile $temporal -TimeoutSec 120 -UseBasicParsing
    $actual = (Get-FileHash -LiteralPath $temporal -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actual -ne $esperado) {
        throw "SHA-256 incorrecto. Esperado: $esperado; recibido: $actual. El archivo no se instalara."
    }
    Move-Item -LiteralPath $temporal -Destination $Destino -Force
    Write-Host "Modelo A22 descargado y verificado: $Destino"
}
finally {
    if (Test-Path -LiteralPath $temporal) {
        Remove-Item -LiteralPath $temporal -Force
    }
}
