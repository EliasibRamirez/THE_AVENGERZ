# QA de regresión · THE AVENGERZ

Cierre técnico verificado el 8 de diciembre de 2026 en una copia temporal del estado local, con un entorno virtual nuevo. No se entrenó ni se modificó ningún peso. [Instalación limpia](evidence/A22/closure_clean_install.json) · [Auditorías históricas](evidence/A22/closure_historical.json).

## Instalación desde cero

Windows x64, CPython 3.14.3 base independiente. `scripts/crear_entorno_entrega.ps1 -Perfil desarrollo` creó `.venv` e instaló los requirements oficiales y sus restricciones: 49 distribuciones contando pip. PyTorch 2.15.0 CPU, Streamlit 1.68.0, NumPy 2.5.5, pandas 3.1.2 y Plotly 6.9.0. `pip check`: `No broken requirements found.` No se instalaron TensorFlow, SciPy ni Jupyter.

La copia inicial sólo contenía los 85 archivos de fuente; se sincronizaron las correcciones antes de probar. Se excluyeron entornos, credenciales y datos privados. Se descargó el asset público mediante el script corregido y se importó separadamente el static oficial autorizado. Para la prueba archivada se suministró explícitamente un caché privado. Los imports de las dependencias se resolvieron dentro del entorno nuevo; se retiraron las variables opcionales de rutas A22 y Python.

La prueba detectó un fallo real de Windows PowerShell 5.1 al evaluar el destino predeterminado del descargador en los parámetros. Se movió su cálculo al cuerpo y se añadió `-UseBasicParsing`. La descarga corregida pasó: 136 436 602 bytes y SHA-256 `92136a85c7ad03af423cf623deeb6f2fa55eb4f0ec51ad6f63e7783e93921221`. Una descarga deliberadamente incorrecta fue rechazada sin instalarla ni dejar el temporal. El bloqueo de scripts sin firma se resolvió en un proceso con `-ExecutionPolicy Bypass`, sin cambiar políticas del sistema; la alternativa está documentada en el README.

## Pruebas ejecutadas en el entorno nuevo

| Suite | Ejecutadas | Aprobadas | Fallidas | Omitidas |
|---|---:|---:|---:|---:|
| test_a22.py | 18 | 18 | 0 | 0 |
| test_dashboard.py | 29 | 29 | 0 | 0 |
| test_regresion_final.py | 10 | 10 | 0 | 0 |
| test_checkpoints_reales.py | 2 | 2 | 0 | 0 |
| editor_area.test.mjs | 6 | 6 | 0 | 0 |

Total: **59 pruebas Python y 6 JavaScript**, sin omisiones. La suite unittest midió 15.087 s; JavaScript, 178.603 ms con Node.js 24.22.1. Los tiempos no incluyen toda la preparación del proceso y varían entre equipos.

Pasaron también el diagnóstico del perfil modelo, carga estricta de los 20 checkpoints y sus hashes, integración neuronal archivada, notebook completo, verificación de ambas auditorías, arranque Streamlit y rechazo de descarga con hash incorrecto.

## Inferencia archivada y notebook

La integración archivada seleccionó 24 objetivos del `2026120719` al `2026120818` UTC, con contexto completo. Salida `(24,70,35,4)`, float32 finita. Carga estricta: 1.248 s; inferencia CPU: 9.205 s; controlador: 9.374 s. Pico del proceso: 505 204 736 bytes, incluyendo PyTorch y AppTest. El caché conservó su hash y la salida se representó en seis gráficos.

El notebook ejecutó todas sus celdas sin Jupyter: 25 horas, 20 miembros, 10.187 s de inferencia y CSV de 61 250 filas vuelto a leer. Su modo offline no evalúa exactitud meteorológica.

Se conserva como evidencia anterior `verification_final.json`: la optimización de memoria produjo tensores Core, Wind y finales exactamente iguales al código respaldado sobre 24 horas. No se alteró el código del predictor durante este cierre. El archivo archivado anterior no certifica retrospectivamente un único ciclo ni muestreo nativo.

## Consulta externa y navegador reales

La copia limpia consultó Open-Meteo GFS Global, sin datos sintéticos: 33 horas de entrada `(33,17,13,4)` y 24 objetivos del `2026120900` al `2026120923` UTC. A22 produjo `(24,70,35,4)`, float32 finita. RH: 31.23246 a 100 %; T: 269.03430 a 299.04175 K; U: −8.27797 a 8.10377 m/s; V: −7.40994 a 8.80457 m/s. La comprobación del controlador y AppTest representó seis gráficos.

Chrome headless ejecutó **streamlit_app.py real**, sin sustituir adquisición ni predictor. La consulta mostró `WRF / A22 disponible` y seis gráficos; cargó Leaflet, permitió arrastrar una esquina, guardó el borrador y aplicó el área de vuelta al mapa. La captura se revisó localmente y no forma parte del contenido público. Se detuvieron los procesos creados.

La prueba adicional de arranque comprobó HTTP 200 en salud y página principal, a los 3.715 s, y detuvo su proceso. Esta prueba HTTP se distingue de la interacción de navegador anterior.

## Las dos auditorías históricas, verificadas por separado

Se localizaron en Descargas `train.npz`, `test.npz`, `static.npz`, `sample_submission.csv`, el ZIP privado y los resultados de ambas auditorías. Los cuatro hashes coinciden con `app/modelo/contrato.py`. No se requirió descargar datos ni utilizar credenciales de Kaggle; no se encontraron credenciales en las ubicaciones habituales o variables de proceso revisadas.

`scripts/verificar_auditorias_a22.py` cotejó los 23 archivos originales, cargó estrictamente los 20 miembros y verificó cada decisión contra el hash de su propio CSV. Verificó tiempos `2024070200` a `2024080423`, variables RH/T/U/V, forma `(792,70,35,4)`, índices espaciales y el orden de las 646 800 filas del sample oficial.

| Auditoría | Tiempo GPU registrado | Tensores Core/Wind/final | CSV numérico | Bytes frente al original |
|---|---:|---|---|---|
| Original, sin sufijo | 20.959 s | Error máximo y RMSE cero en las 4 variables | Diferencia por redondeo float32, aproximadamente 0.001 | Distintos |
| Segunda, sufijo ` (1)` | 14.688 s | Error máximo y RMSE cero en las 4 variables | Coincide; redondeo float64 corregido | Distintos |

Los NPZ reproducidos tienen el mismo hash, pero cada auditoría conserva su propia decisión y submission. El campo histórico `csv_exact_match` compara valores antes de escribir, **no bytes**. El verificador reproduce ese cálculo y comprueba por separado los CSV leídos. No mezcla el tiempo de una auditoría con el CSV de otra.

Se verificó la evidencia válida existente sin repetir innecesariamente la inferencia histórica ni el entrenamiento. `audit_independent: false` se mantiene. La reproducción completa del entrenamiento no está acreditada por este paquete de inferencia.

## Comandos

Desde la raíz y después de instalar pesos y static:

```powershell
.\.venv\Scripts\python.exe -I -B -m pip check
.\.venv\Scripts\python.exe -I -B scripts\diagnosticar_entorno.py --perfil modelo
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
node --test tests/editor_area.test.mjs
.\.venv\Scripts\python.exe -I -B scripts\verificar_producto.py
.\.venv\Scripts\python.exe -I -B scripts\ejecutar_notebook.py
.\.venv\Scripts\python.exe -I -B scripts\probar_arranque.py
```

Los dos comandos offline requieren un caché GFS local; no se distribuye. Node.js sólo es necesario para la suite JavaScript. La comparación histórica nueva, opcional, se ejecuta con `python -B -m app.comparar_a22 --artefactos models/A22_FINAL_REFIT_RESULTADOS.zip --data data --device cpu --horas 792`, con los datos autorizados instalados. El Release público no contiene la referencia privada requerida. [Verificar auditorías ya existentes](../train/README.md).

## Límites externos

El enlace anónimo de Kaggle no permitió verificar públicamente condiciones de acceso o redistribución. El static local oficial funcionó en la instalación limpia; no se publica sin permiso. La consulta externa GFS pasó, pero su endpoint no garantiza un único ciclo y no se evaluó precisión contra estaciones. Estos límites no se confunden con carga de pesos o funcionamiento del dashboard.
