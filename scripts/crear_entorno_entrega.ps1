[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$Python,
    [ValidateSet('dashboard', 'modelo', 'desarrollo', 'entrenamiento')]
    [string]$Perfil = 'modelo'
)
$ErrorActionPreference = 'Stop'
$raiz = Split-Path -Parent $PSScriptRoot
$destino = Join-Path $raiz '.venv'
$pythonEntorno = Join-Path $destino 'Scripts\python.exe'
$base = Get-Item -LiteralPath $Python
$sonda = 'import json,sys,sysconfig; print(json.dumps(dict(version=list(sys.version_info[:2]),platform=sysconfig.get_platform(),prefix=sys.prefix,base_prefix=sys.base_prefix)))'
$salida = $sonda | & $base.FullName -I -B -
if ($LASTEXITCODE -ne 0) { throw 'El Python indicado no pudo iniciar.' }
$identidad = $salida | ConvertFrom-Json
if ($identidad.version[0] -ne 3 -or $identidad.version[1] -ne 14 -or $identidad.platform -ne 'win-amd64') {
    throw 'La instalacion verificada requiere CPython 3.14 x64 para Windows.'
}
if ($identidad.prefix -ne $identidad.base_prefix) { throw 'Indica un Python base, no otro entorno virtual.' }
if (Test-Path -LiteralPath $destino) {
    if (-not (Test-Path -LiteralPath $pythonEntorno -PathType Leaf)) {
        throw '.venv contiene archivos pero no un interprete. Respalda la carpeta fuera del repositorio antes de reconstruirla.'
    }
    $salidaEntorno = $sonda | & $pythonEntorno -I -B -
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo iniciar el .venv existente.' }
    $entorno = $salidaEntorno | ConvertFrom-Json
    if ($entorno.version[0] -ne 3 -or $entorno.version[1] -ne 14 -or $entorno.prefix -eq $entorno.base_prefix) {
        throw 'El .venv existente no corresponde al entorno requerido. Se conserva intacto.'
    }
} else {
    & $base.FullName -I -B -m venv $destino
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo crear .venv.' }
}
$configAnterior = [Environment]::GetEnvironmentVariable('PIP_CONFIG_FILE', 'Process')
try {
    [Environment]::SetEnvironmentVariable('PIP_CONFIG_FILE', 'NUL', 'Process')
    & $pythonEntorno -I -B -m pip --isolated --disable-pip-version-check install --index-url https://pypi.org/simple --only-binary=:all: -r (Join-Path $raiz "requirements\$Perfil.txt")
    if ($LASTEXITCODE -ne 0) { throw 'Fallo la instalacion. Se conserva .venv para diagnostico.' }
    & $pythonEntorno -I -B -m pip check
    if ($LASTEXITCODE -ne 0) { throw 'pip check detecto incompatibilidades.' }
} finally {
    [Environment]::SetEnvironmentVariable('PIP_CONFIG_FILE', $configAnterior, 'Process')
}
Write-Host "Entorno preparado en .venv; perfil $Perfil."
