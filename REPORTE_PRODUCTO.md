# Reporte del producto · THE AVENGERZ

**Producto:** pronóstico agrícola local para la Cordillera Blanca.

**Equipo:** THE AVENGERZ.

**Modelo integrado:** A22 Final Refit.

**Repositorio:** [EliasibRamirez/THE_AVENGERZ](https://github.com/EliasibRamirez/THE_AVENGERZ).

## Problema y usuarios

Agricultores, cooperativas y técnicos necesitan organizar la vigilancia de condiciones frías por ubicación y hora. El relieve andino introduce diferencias que una grilla global puede representar de forma limitada. El producto permite explorar un pronóstico regional y priorizar observación de campo; no sustituye sensores ni criterio agronómico.

## Funciones implementadas

Consulta GFS Global mediante Open-Meteo; predicción A22 de RH, temperatura y viento U/V; mapas y series; mínima prevista y su hora; conteo de celdas bajo 0 °C; localidades y coordenadas; edición del área; filtro térmico; comparación GFS/WRF con escala común.

Los indicadores de riesgo se calculan sobre el dominio, las series sobre la celda próxima a la ubicación y los filtros sobre el mapa principal. La interfaz informa la cobertura y antigüedad de la consulta. Un fallo de actualización conserva los resultados anteriores; un fallo del predictor conserva GFS sin fabricar una capa regional.

## Arquitectura y selección

A22 integra Core y Wind. Cada rama combina GeoUNet y GeoFNO con cinco semillas: 20 checkpoints. Wind incluye una cabeza vectorial U/V y convoluciones multiescala. Se conservan los pesos, arquitectura, normalización, lags y mezclas congeladas originales.

Entrada `(N,17,13,4)`, canales RH/T/U/V, unidades %, K, m/s y m/s. Los seis lags son `[0,1,2,-1,-2,6]` con convención `t-lag`. La salida es `(H,70,35,4)`, con latitudes ascendentes. El dashboard convierte kelvin a °C y UTC a hora de Lima.

**A22 Final Refit es el modelo definitivo y el único predictor utilizado por el dashboard y el producto final.** Los resultados de Kaggle se distinguen así:

| Modelo | Public Score | Papel |
|---|---:|---|
| A17 | 0.51651 | Mejor resultado histórico registrado; exclusivamente referencia histórica, no integrado |
| A20 | 0.51643 | Referencia comparativa no integrada; submission `submission_A20.csv` |
| A22 Final Refit | 0.51298 | Modelo definitivo integrado; submission `submission_A22_FINAL.csv` |
| A23 Plain | 0.51453 | Experimento no integrado |
| A23 TerrainFiLM | 0.51405 | Experimento no integrado |

A20 y A22 son las dos submissions finales seleccionadas según la captura local de Kaggle. A17 y A20 tienen mejores Public Scores que A22. La selección de A22 para el producto considera su integración efectiva, arquitectura e implementación disponibles, los 20 checkpoints originales y normalización, la validación técnica ejecutada y la reproducibilidad de su inferencia. No se afirma que A22 supere esos resultados en el leaderboard.

Falta el paquete completo de artefactos originales de entrenamiento de A20, incluidos los checkpoints A16+A20. Su Public Score se conserva como evidencia comparativa; no se afirma reproducibilidad completa ni se presenta como modelo integrado. Las submissions CSV y las predicciones privadas de test no se incluyen en GitHub. [Fuente y contexto](docs/RESULTADOS_KAGGLE.md) · [Decisión del modelo](docs/DECISION_MODELO_FINAL.md).

## Resultados técnicos comprobados el 8 de diciembre de 2026

- Entorno `.venv`: Python 3.14.3 x64, PyTorch 2.15.0 CPU; `pip check` sin conflictos.
- Deserialización y `load_state_dict(strict=True)`: 20/20 checkpoints originales.
- Inferencia real con GFS archivado: 24 horas, salida `(24,70,35,4)`, float32 y valores finitos.
- Tiempo de carga: 1.26 s; inferencia: 9.34 s en CPU; proceso de verificación con pico de memoria de aproximadamente 489 MiB. Son mediciones de este equipo, no garantías de latencia.
- La optimización de memoria produjo exactamente los mismos tensores Core, Wind y finales que el código original respaldado.
- 59 pruebas Python y 6 JavaScript aprobadas; AppTest representa seis gráficos con una salida neuronal real.
- Arranque Streamlit: HTTP 200 en salud y página principal; proceso detenido al terminar.
- Notebook offline completo: 25 horas archivadas y CSV de 61 250 filas vuelto a leer y comprobado.

La reconstrucción anterior de la referencia congelada conserva los valores del CSV de 646 800 filas con bytes distintos. En el cierre técnico se verificaron además los cuatro datos oficiales y las dos auditorías históricas por separado: tiempos, orientación e IDs del sample oficial correctos; error tensorial máximo cero en Core, Wind y mezcla para las 792 horas. La primera auditoría conserva su diferencia de redondeo; la segunda coincide numéricamente con la submission original, con bytes distintos.

La instalación limpia en una copia temporal creó un `.venv` nuevo, instaló 49 distribuciones y descargó el asset público mediante el script del proyecto. Pasaron el diagnóstico, las 59 pruebas Python y las 6 JavaScript, sin omisiones. Una consulta GFS externa nueva produjo 24 horas A22 `(24,70,35,4)`, finitas. Chrome ejecutó la aplicación real, mostró seis gráficos y verificó arrastre/aplicación del editor. [Evidencia del cierre](docs/evidence/A22/closure_clean_install.json).

## Límites y reproducibilidad

Se localizaron y validaron los datos oficiales; se verificó la evidencia histórica GPU existente sin repetir innecesariamente la inferencia de 792 horas. Las dos auditorías se conservan separadas en [el registro](docs/evidence/A22/closure_historical.json). `audit_independent: false`: esta comprobación no es una evaluación independiente ni una reproducción completa del entrenamiento.

La consulta archivada anterior carece de metadatos de procedencia del nuevo esquema; no se certificaron retrospectivamente su ciclo ni muestreo nativo. La consulta externa nueva sí utiliza el esquema operativo y funcionó; el proveedor no identifica un único ciclo GFS. No se evaluó exactitud contra estaciones.

Una malla de 3 km no acredita exactitud de 3 km. Temperatura bajo 0 °C no equivale a daño del cultivo. Open-Meteo, las teselas y el CDN del editor requieren conexión cuando se utiliza el producto en vivo.

## Distribución

El repositorio público contiene código, documentación, pruebas, notebook y hashes, integrado en `main` mediante PR #1, commit `df4f3a6`. Los pesos están publicados como asset `A22_INFERENCE.zip` del [Release v1.0.0](https://github.com/EliasibRamirez/THE_AVENGERZ/releases/tag/v1.0.0), sin test, submissions ni logs. `static.npz` se obtiene por acceso autorizado a Kaggle y se excluye del repositorio por no haberse acreditado su redistribución. Los ajustes del cierre técnico permanecen locales, sin staging ni nuevas operaciones de publicación.

[Instalación y uso](README.md) · [QA y evidencia](docs/QA_REGRESION.md) · [Publicación](docs/PUBLICACION_GITHUB.md).
