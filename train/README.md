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

La inferencia histórica de 792 horas no se repitió en esta preparación por ausencia de datos oficiales. No se confunde con el notebook offline ni con la serialización de una referencia ya calculada. La auditoría histórica conserva `audit_independent: false`.

JupyterLab es opcional y queda en `requirements/entrenamiento.txt`; no se instala en el entorno de ejecución del producto.
