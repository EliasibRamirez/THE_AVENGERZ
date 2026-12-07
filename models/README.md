# Artefactos de modelos

El dashboard tiene un cargador implementado para **A22 Final Refit**. GFS es la ruta operativa verificada. La inferencia con pesos reales y la comparación numérica siguen pendientes. Mantén checkpoints, normalizadores, predicciones y submissions en almacenamiento local o en la ubicación aprobada por el equipo.

| Variante | Cómo identificarla | Estado |
|---|---|---|
| **A17** | `submission_A17.csv`, referencia de Kaggle | La auditoría localizó la submission. Para servir un pronóstico nuevo se necesitan la arquitectura original, los pesos y su normalización. |
| **A22 Final Refit** | `A22_FINAL_REFIT_RESULTADOS.zip`, con configuración y manifiesto de versión `A22_Acore_WindIntegrated_FinalRefit` | Paquete final localizado en Descargas. Su manifiesto declara 20 miembros completados. Falta verificar carga e inferencia en el producto. |
| **A23 TerrainFiLM** | Notebook `A23_TerrainFiLM_IntegratedCoreWind.ipynb`, versión `A23_TerrainFiLM_IntegratedCoreWind_v1`, directorio interno `A23_TERRAIN_FILM/` | El notebook define el formato de exportación. El paquete final y su decisión de variante no se localizaron durante la auditoría. |
| **D5 MOSBlend** | `D5_MOSBLEND_RESULTADOS.zip` con `config_D5.json`, `decision_D5.json` y predicciones. Su base es `D_RESULTADOS.zip`. | El paquete D5 contiene resultados de una mezcla convexa por variable. Los checkpoints del modelo base y `normalization_D.npz` están en el paquete D. El dashboard carece de cargador D5. |

## A22 Final Refit

El cargador acepta el ZIP o la carpeta extraída. La estructura del refit incluye:

- `config_A22_FINAL.json` y `run_manifest_A22_FINAL.json`, con la versión, firma, hashes y conteo de miembros.
- `normalization_A22_FINAL.npz`, con normalizadores, grilla, geografía y pesos de mezcla.
- `models/` dentro del paquete, con cinco semillas para cada combinación de Core/Wind y UNet/FNO.
- `test_predictions_A22_FINAL.npz`, referencia para paridad con Kaggle.
- `submission_A22_FINAL.csv` y registros del entrenamiento para auditoría del experimento.

`A22_SCREENING_RESULTADOS.zip` contiene la selección temporal y predicciones OOF. Usa el ZIP de **Final Refit** como origen de pesos para la aplicación.

Por defecto, Streamlit busca `models/A22_FINAL_REFIT_RESULTADOS.zip` y `data/static.npz`. Para indicar otras rutas desde PowerShell, configura las variables en la misma sesión antes del arranque:

```powershell
$datos = Join-Path $env:USERPROFILE 'Downloads'
$env:A22_ARTIFACTS = Join-Path $datos 'A22_FINAL_REFIT_RESULTADOS.zip'
$env:A22_STATIC = Join-Path $datos 'static.npz'
```

En la CLI usa `--artefactos` y `--static`. En el comparador, `--data` apunta a la carpeta con `train.npz`, `test.npz` y `static.npz`. El paquete final incluye la referencia que compara Core, Wind y la predicción integrada. [Comandos y tolerancias A22](../A22_FASE1.md)

## A23 TerrainFiLM y D5

Para **A23 TerrainFiLM**, identifica el paquete por versión, manifiesto y directorio interno. El nombre `A23_RESULTADOS.zip` también lo genera el notebook de calibración térmica de A17. El paquete neuronal debe incluir `decision_A23.json`, `run_manifest_A23.json`, `config_A23.json`, `normalization_A23.npz`, `final_models_A23.csv`, `test_predictions_A23.npz` y los checkpoints correspondientes. El notebook planea 40 miembros finales, 20 por variante. La decisión del experimento identifica qué variante corresponde y qué resultado tuvo su criterio de promoción. Para servirla, el cargador deberá usar sus 20 miembros, su mezcla Wind y su contrato de inferencia.

Para **D5**, conserva su configuración de mezcla y las referencias de test y validación junto al paquete **D**. Un predictor operativo necesitaría la arquitectura D, sus checkpoints, sus estadísticas MOS y los pesos de mezcla registrados por D5. Para A17, A23 y D5 aún no hay variables de entorno de selección en el dashboard. Las variables `A22_ARTIFACTS` y `A22_STATIC` están reservadas al refit A22.

Antes de reproducir resultados, verifica el origen del paquete y los hashes registrados, confirma la correspondencia con los datos oficiales y registra el entorno de ejecución. [Datos requeridos](../data/README.md) · [Dashboard](../README.md)
