# Datos y convenciones

## Obtener static.npz

La copia local contiene `static.npz` para ejecutar A22. No se versiona ni se incluye en el Release: no se encontró una autorización verificable de redistribución. Las páginas oficiales de reglas y datos de Kaggle no pudieron leerse públicamente durante esta preparación; no se interpreta esa falta de acceso como una licencia.

1. Accede con una cuenta autorizada a [la competencia](https://www.kaggle.com/competitions/hackathon-ia-pucp-2026/data).
2. Revisa y cumple las condiciones de acceso del organizador.
3. Descarga `static.npz` desde Data. No se ofrece un espejo público.
4. Importa la copia con el script, que verifica el SHA-256 antes de copiarla:

```powershell
$staticDescargado = Join-Path $env:USERPROFILE 'Downloads\static.npz'
.\.venv\Scripts\python.exe -I -B scripts\importar_static.py --origen $staticDescargado
```

Hash oficial:

```text
0e181ff372a9a33fdbbcede81da6ddd2da8208f15b94594d78d3f10464852165
```

Campos: `dem (70,35)`, `wrf_lats (70,)`, `wrf_lons (35,)`, `gfs_lats (17,)`, `gfs_lons (13,)` y `vars (4,)`.

## Reproducción histórica privada

`train.npz`, `test.npz` y `sample_submission.csv` se obtienen de la misma fuente autorizada y se colocan localmente aquí. No se publican. Sus hashes se verifican contra `app/modelo/contrato.py`.

Train: `X (2935,17,13,4)`; test: `X (792,17,13,4)`. El CSV de competición utiliza 264 horas separadas por tres horas y 646 800 filas.

## Convenciones

RH/T/U/V: %, K, m/s, m/s. Timestamps `YYYYMMDDHH` en UTC. GFS: norte a sur y oeste a este; WRF/DEM: sur a norte y oeste a este. El dashboard presenta °C y hora de Lima.

GFS operativo se consulta mediante Open-Meteo exclusivamente para el producto; no se utiliza para ampliar datos de entrenamiento ni para generar nuevas submissions.
