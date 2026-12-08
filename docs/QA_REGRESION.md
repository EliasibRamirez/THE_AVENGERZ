# QA de regresión · THE AVENGERZ

Verificación local del 8 de diciembre de 2026. Los registros agregados están en [evidence/A22](evidence/A22/README.md). No se consultó un pronóstico externo nuevo ni se entrenó.

## Entorno

Python 3.14.3 x64, pip 25.3, PyTorch 2.15.0 CPU, Streamlit 1.68.0, NumPy 2.5.5, pandas 3.1.2 y Plotly 6.9.0. Se instalaron 49 distribuciones contando pip. `pip check`: `No broken requirements found.` TensorFlow, SciPy y Jupyter no están instalados.

## Pruebas ejecutadas

| Suite | Ejecutadas | Aprobadas | Fallidas | Omitidas |
|---|---:|---:|---:|---:|
| test_a22.py | 18 | 18 | 0 | 0 |
| test_dashboard.py | 29 | 29 | 0 | 0 |
| test_regresion_final.py | 10 | 10 | 0 | 0 |
| test_checkpoints_reales.py | 2 | 2 | 0 | 0 |
| editor_area.test.mjs | 6 | 6 | 0 | 0 |

Total: **59 casos Python y 6 JavaScript**. La suite Python completa tardó 13.435 s. Se conservan los 47 casos Python y tres JavaScript originales y se añadieron 12 y tres, respectivamente. Node.js utilizado: 24.22.1, localizado en una instalación existente del equipo.

Las nuevas pruebas cubren lags futuros ausentes, carga real y hashes de los 20 checkpoints, inferencia archivada, lectura del CSV guardado, procedencia del caché, fallos de conexión, límite de reintentos, unidades, retención de resultados y filtros, directorio de trabajo del notebook y almacenamiento del editor.

## Modelo e integración real

`scripts/verificar_producto.py` utilizó las 33 horas de una consulta GFS archivada y seleccionó 24 objetivos con contexto completo: del `2026120719` al `2026120818`, UTC. La red ejecutó sus 20 miembros en CPU.

| Comprobación | Resultado |
|---|---|
| Deserialización y load_state_dict(strict=True) | 20/20 |
| Configuración, normalización y geografía | Válidas |
| Salida | `(24,70,35,4)`, float32, finita |
| RH | 33.88275 a 100 % |
| T | 269.22745 a 300.58389 K |
| U | −8.34641 a 8.40133 m/s |
| V | −7.10846 a 10.68842 m/s |
| Carga de los 20 miembros | 1.2604 s |
| Inferencia | 9.3420 s |
| Recorrido controlador/predictor | 9.5772 s |
| Pico del proceso de verificación | 513 200 128 bytes, aproximadamente 489 MiB |

La memoria corresponde al proceso completo, incluidos PyTorch, comparación con el código original y AppTest; no es una medición aislada de memoria adicional de la red. Los tiempos dependen del equipo y de la carga del sistema.

Se comparó la implementación optimizada con `inferencia.py` respaldado antes de editar. Core, Wind y mezcla final coinciden exactamente: error máximo cero en las cuatro variables. Esta paridad acredita que la optimización conserva resultados sobre esta entrada; no es una evaluación meteorológica ni la reproducción del test oficial.

El controlador recibió GFS archivado, ejecutó A22 real y produjo WRF validado. AppTest representó esa salida en seis gráficos. Se bloquearon las peticiones HTTP meteorológicas durante esa comprobación. El archivo GFS archivado no cambió.

## Notebook y CSV

Se ejecutaron todas las celdas Python mediante `scripts/ejecutar_notebook.py`, sin Jupyter. Modo offline: 25 horas, 20 checkpoints, 9.9589 s de inferencia y CSV de 61 250 filas guardado y vuelto a leer. La prueba adicional de arranque desde un directorio ajeno al proyecto pasó.

`scripts/verificar_csv_referencia.py` reconstruyó 646 800 filas desde el NPZ congelado y los IDs del CSV original del paquete. Los valores leídos coinciden: error máximo cero en RH/T/U/V. **Los bytes no coinciden: `csv_exact_match: false`**. El CSV generado usa tres decimales fijos y terminadores de línea de Windows; el original no conserva todos los ceros finales y usa LF. No se afirma identidad de archivos.

Esta reconstrucción no ejecuta inferencia ni verifica un `sample_submission.csv` externo: el sample oficial está ausente. Se mantiene separada de la auditoría histórica.

## Arranque Streamlit

`scripts/probar_arranque.py` inició Streamlit sólo en `127.0.0.1:18517`. Salud y página principal respondieron HTTP 200. Tiempo hasta la comprobación: 2.5196 s. El proceso creado se detuvo al finalizar. AppTest ejecutó además el punto de entrada real; HTTP por sí solo no acredita todos los componentes del navegador.

Se realizó además una prueba en Chrome headless con un arnés local excluido de Git: consulta de GFS archivado e inferencia A22 real, seis gráficos, carga del componente Leaflet desde su CDN, arrastre de una esquina, persistencia del borrador y aplicación de la selección de vuelta al mapa. Se bloquearon las llamadas meteorológicas en el servidor de prueba. Los procesos creados se detuvieron. El resultado agregado está en `browser_final.json`; la captura permanece local, fuera del contenido publicable.

## Evidencia histórica y límites

Se conservan `decision_A22_AUDIT.json` y `parity_A22.csv`: la ejecución GPU histórica registra 792 horas, 20 miembros, 20.959 s, paridad tensorial y CSV no idéntico. No se modifica ese registro para aparentar una comprobación nueva.

**No se repitió la inferencia histórica de 792 horas**: faltan `train.npz`, `test.npz` y `sample_submission.csv` oficiales. Tampoco se ejecutó una consulta GFS externa nueva ni se midió exactitud frente a observaciones. `audit_independent: false` se mantiene.

El caché archivado no tiene los metadatos del esquema nuevo. Su ciclo y muestreo nativo no se certificaron independientemente. El esquema operativo nuevo registra procedencia y rechaza cachés antiguos; la prueba archivada no convierte retrospectivamente ese archivo en una entrada certificada.

## Comandos

```powershell
.\.venv\Scripts\python.exe -I -B -m pip check
.\.venv\Scripts\python.exe -I -B scripts\diagnosticar_entorno.py --perfil modelo
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
node --test tests/editor_area.test.mjs
.\.venv\Scripts\python.exe -I -B scripts\verificar_producto.py
.\.venv\Scripts\python.exe -I -B scripts\ejecutar_notebook.py
.\.venv\Scripts\python.exe -I -B scripts\verificar_csv_referencia.py
.\.venv\Scripts\python.exe -I -B scripts\probar_arranque.py
```

La comparación histórica completa se ejecuta con `python -B -m app.comparar_a22 --artefactos models/A22_FINAL_REFIT_RESULTADOS.zip --data data --device cpu --horas 792`, después de obtener los datos oficiales con acceso autorizado. El paquete público de inferencia no contiene las referencias privadas que utiliza ese comando.
