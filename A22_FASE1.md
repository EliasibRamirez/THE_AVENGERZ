# A22 Final Refit · Integración y verificación

A22 es el único predictor regional registrado por defecto. Se conservan los 20 checkpoints originales, sus firmas, arquitectura y normalización. No se reentrenó.

## Artefactos

Producto: `models/A22_INFERENCE.zip`, 23 entradas, publicado como asset del [Release v1.0.0](https://github.com/EliasibRamirez/THE_AVENGERZ/releases/tag/v1.0.0). Incluye 20 checkpoints y los originales `config_A22_FINAL.json`, `run_manifest_A22_FINAL.json`, `normalization_A22_FINAL.npz`.

La distribución pública excluye predicciones de test, submission y logs. El ZIP original `A22_FINAL_REFIT_RESULTADOS.zip` permanece intacto y privado. `data/static.npz` se mantiene localmente y se obtiene con acceso autorizado; no se redistribuye sin permiso acreditado.

## Receta congelada

- Ramas Core/Wind; arquitecturas UNet/FNO.
- Semillas 123, 1132, 2141, 3150 y 4159.
- Lags `[0,1,2,-1,-2,6]`, bajo `t-lag`.
- Mezclas `W15` y `alpha_wind` originales.
- RH/T/U/V en %, K, m/s y m/s; salida `(H,70,35,4)`.

La cobertura operativa exige los lags completos. La reproducción histórica emplea las máscaras originales para lags ausentes; no inventa observaciones futuras.

## Verificación actual

Python 3.14.3 x64, PyTorch 2.15.0 CPU. Carga estricta 20/20. Inferencia real sobre 24 horas GFS archivadas, finitud y rangos válidos; 9.34 s en CPU. La optimización conserva exactamente Core, Wind y la mezcla respecto del código respaldado.

El notebook offline completó sus celdas con 25 horas. Durante el cierre técnico se localizaron los datos oficiales y las dos auditorías históricas. Se verificaron por separado contra la referencia original y los hashes oficiales: Core, Wind y salida final coinciden exactamente en las 792 horas. La segunda auditoría corrige el redondeo y reproduce los valores del CSV; sus bytes difieren. No fue necesario repetir la inferencia histórica. [Evidencia](docs/evidence/A22/closure_historical.json).

La serialización desde la referencia congelada reproduce los valores leídos del CSV oficial, pero no sus bytes: `csv_exact_match: false`. Se mantienen los registros históricos y `audit_independent: false`.

## Comandos

```powershell
.\.venv\Scripts\python.exe -I -B scripts\diagnosticar_entorno.py --perfil modelo
.\.venv\Scripts\python.exe -I -B scripts\verificar_producto.py
.\.venv\Scripts\python.exe -I -B scripts\ejecutar_notebook.py
```

[Entorno](docs/ENTORNO_REPRODUCIBLE.md) · [QA](docs/QA_REGRESION.md) · [Artefactos](models/README.md).
