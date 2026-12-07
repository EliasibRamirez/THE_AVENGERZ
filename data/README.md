# Datos meteorológicos de THE AVENGERZ

## Archivos oficiales

Obtén los archivos de la pestaña **Data** de la competencia `hackathon-ia-pucp-2026` en Kaggle. Mantén los datos en una carpeta local. `data/` es la ruta predeterminada del proyecto y sus datos están excluidos por Git.

| Archivo | Contenido | Uso |
|---|---|---|
| `train.npz` | GFS `X[2935,17,13,4]`, WRF `Y[2935,70,35,4]` y timestamps | Entrenamiento y contexto temporal para la comparación con Kaggle. |
| `test.npz` | GFS `X[792,17,13,4]` y timestamps | Comparación de inferencia y generación de la submission. |
| `static.npz` | DEM, coordenadas de las grillas y variables | Geografía oficial para inferencia A22 y comparación. |
| `sample_submission.csv` | IDs y columnas esperadas por Kaggle | Verificación y construcción de submissions. |

Orden de canales `RH, T, U, V`, con unidades `%, K, m/s, m/s`. GFS tiene fila 0 al norte. WRF y DEM tienen fila 0 al sur. La columna 0 está al oeste en ambas grillas. Los timestamps `YYYYMMDDHH` están en UTC. El dashboard muestra hora de Lima y convierte la temperatura a °C.

La grilla GFS separa sus centros por 0,25°. En `static.npz`, una conversión esférica local de las coordenadas WRF da aproximadamente 2,99–3,01 km entre centros vecinos, según el eje y la latitud. La cobertura espacial y la incertidumbre del pronóstico son aspectos distintos.

## Datos por experimento

| Variante | Datos y referencias |
|---|---|
| A17 | `submission_A17.csv` es una referencia de Kaggle. No se localizaron pesos, normalizadores ni OOF completos de A17 durante la auditoría. Para inferir con GFS nuevo se requiere recuperar un predictor A17 reproducible y sus insumos. |
| A22 Final Refit | El dashboard necesita GFS operativo y `static.npz`, además del paquete de pesos. Para comparar con Kaggle se usan `train.npz`, `test.npz`, `static.npz` y la referencia de predicciones del refit. |
| A23 TerrainFiLM | El notebook declara los cuatro archivos oficiales y sus hashes. La futura inferencia operativa debe validar la geografía y el paquete final de la variante elegida. La comparación requiere las predicciones de referencia A23. |
| D5 MOSBlend | El notebook usa datos oficiales y artefactos del modelo D, incluida su normalización MOS, además de predicciones OOF y de test. La submission D5 es un resultado fijo. La operación con GFS nuevo requeriría ejecutar D y aplicar la mezcla MOS de D5. |

Para verificar la identidad de las entradas desde PowerShell, usa la carpeta que contiene los archivos:

```powershell
Get-FileHash data/train.npz,data/test.npz,data/static.npz,data/sample_submission.csv -Algorithm SHA256
```

Compara los hashes con el manifiesto del experimento. Los cuatro archivos oficiales encontrados en Descargas coincidieron con los hashes declarados para A22 Final Refit y A23 TerrainFiLM.

Para situar `static.npz` fuera de `data/`, configura `A22_STATIC` antes de iniciar Streamlit o usa `--static` en la CLI. La herramienta de paridad recibe la carpeta de datos mediante `--data`. Las rutas para A23 y D5 se documentarán cuando tengan un cargador operativo. [Rutas de artefactos](../models/README.md) · [Guía A22](../A22_FASE1.md)
