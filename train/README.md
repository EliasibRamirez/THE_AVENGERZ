# Notebooks

`starter_notebook.ipynb` es la referencia inicial de la competencia. No representa la arquitectura A22 y se conserva con su atribución.

`THE_AVENGERZ_A22_REPRODUCIBLE_INFERENCE.ipynb` carga los 20 checkpoints sin entrenar. Encuentra la raíz desde el kernel de `.venv`, desde sus directorios ascendentes o mediante `AVENGERZ_ROOT`.

## Ejecución sin instalar Jupyter

```powershell
.\.venv\Scripts\python.exe -I -B scripts\ejecutar_notebook.py
```

Modo predeterminado `offline`: pesos de inferencia, static autorizado y una consulta GFS archivada. Ejecuta la red y vuelve a leer el CSV guardado. En esta preparación se completó con 25 horas; no es una validación meteorológica.

## Reproducción histórica

Requiere los datos oficiales en `data/` y el ZIP original privado con la referencia. Sus hashes se comprueban antes de inferir:

```powershell
$env:A22_REPRO_MODE = 'historical'
.\.venv\Scripts\python.exe -I -B scripts\ejecutar_notebook.py
Remove-Item Env:A22_REPRO_MODE
```

Las máscaras originales representan los lags ausentes; no se exige que existan horas futuras fuera del test. Se compara Core, Wind y la mezcla con `atol=1e-4`, `rtol=1e-6`. El CSV se vuelve a leer y se informa por separado su error y coincidencia exacta de bytes.

El cierre técnico verificó las dos auditorías históricas existentes contra los datos oficiales localizados y la referencia privada, sin repetir innecesariamente la inferencia de 792 horas. Ambas tienen paridad tensorial exacta; la segunda corrige el redondeo del CSV y coincide numéricamente, con bytes distintos. [Evidencia separada por auditoría](../docs/evidence/A22/closure_historical.json). Se conserva `audit_independent: false`; esta verificación no reproduce el entrenamiento completo.

Para cotejar esas dos auditorías cuando se dispone legítimamente de sus archivos:

```powershell
$datos = Join-Path $env:USERPROFILE 'Downloads'
.\.venv\Scripts\python.exe -I -B scripts\verificar_auditorias_a22.py --datos $datos --auditorias $datos --artefactos models\A22_FINAL_REFIT_RESULTADOS.zip
```

El verificador exige los nombres originales y las copias con sufijo ` (1)`; comprueba que cada decisión corresponde a su propio NPZ, tabla y CSV. Sólo guarda hashes y métricas agregadas.

JupyterLab es opcional y queda en `requirements/entrenamiento.txt`; no se instala en el entorno de ejecución del producto.
