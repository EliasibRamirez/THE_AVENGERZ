# Pronóstico A22 y riesgo de heladas

**Paridad numérica con Kaggle: NO VERIFICADA.** La comparación requiere los artefactos reales del refit y los datos oficiales.

## Preparación

Desde la raíz, en Windows con Python 3.11 o 3.12:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Para ejecutar en CUDA instala una compilación de PyTorch compatible con tu GPU. El notebook usó CUDA. Conviene comparar con el mismo dispositivo y la misma versión registrada en `config_A22_FINAL.json`.

## Pronóstico operativo

Indica el ZIP final o su carpeta descomprimida. El ZIP A22 contiene los 20 checkpoints, `normalization_A22_FINAL.npz`, `config_A22_FINAL.json` y `run_manifest_A22_FINAL.json`. Pon el `static.npz` oficial en `data/` o indica su ruta.

```powershell
.\.venv\Scripts\python.exe -m app.pronostico_a22 --artefactos "C:\ruta\A22_FINAL_REFIT_RESULTADOS.zip" --static data/static.npz --horas 24
```

La aplicación escribe `alerta_heladas.png` y `pronostico_wrf.npz` en `app/salidas/a22/` por defecto. El NPZ contiene RH (%), T (K), U y V (m/s) como `prediction[N,70,35,4]`, coordenadas con fila 0 al sur, timestamps UTC, mínima en °C, hora UTC de mínima y máscara por celda de temperatura bajo 0 °C. El PNG muestra el periodo en hora de Lima.

El servicio consulta la grilla GFS desde Open-Meteo y exige contexto de t−6 a t+2 para los lags de A22. t+1 y t+2 son horas válidas del pronóstico ya disponible cuando se ejecuta la consulta. El caché se reutiliza durante una hora si cubre todo el horizonte solicitado. El endpoint de pronóstico operativo puede ensamblar salidas de distintas corridas publicadas y no identifica una única hora de inicialización para toda la grilla. Si falta cobertura o un artefacto, el comando informa el error y no recurre al modelo de demostración.

La entrada operativa usa la celda de GFS Global más cercana a cada coordenada de la grilla oficial de 17×13, con la corrección por elevación desactivada. Esto puede producir diferencias respecto de los campos GFS oficiales de Kaggle. [Documentación de Open-Meteo](https://open-meteo.com/en/docs/gfs-api)

## Paridad con Kaggle

Coloca los `train.npz`, `test.npz` y `static.npz` oficiales bajo `data/`. El paquete debe incluir el `test_predictions_A22_FINAL.npz` producido por el notebook. Mantén el paquete y la referencia en local.

```powershell
.\.venv\Scripts\python.exe -m app.comparar_a22 --artefactos "C:\ruta\A22_FINAL_REFIT_RESULTADOS.zip" --data data --device cuda
```

La comparación toma las primeras 24 horas ordenadas del test oficial, conservando el contexto GFS de train y test. Contrasta Core, Wind y la predicción final antes del redondeo a CSV, y reporta por variable el error máximo absoluto. Las tolerancias predeterminadas son `atol=1e-4` y `rtol=1e-6`. El comando devuelve un estado distinto de cero si se supera la tolerancia o si los insumos son incompatibles.
