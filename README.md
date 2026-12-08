# THE AVENGERZ · Pronóstico agrícola local

Dashboard Streamlit para explorar GFS y su regionalización con **A22 Final Refit** en la Cordillera Blanca. Presenta temperatura, humedad relativa, viento, mínima prevista, hora de Lima y celdas bajo 0 °C. Conserva selección de localidad/coordenadas, editor de área, filtros y comparación GFS/WRF.

## Modelo y resultados

A22 combina Core/Wind × GeoUNet/GeoFNO × cinco semillas: **20 checkpoints originales**. Entrada GFS `17×13`, salida regional `70×35`; RH/T/U/V en %, K y m/s. **A22 Final Refit es el modelo definitivo y el único predictor utilizado por el dashboard.**

| Modelo | Public Score | Papel en la entrega |
|---|---:|---|
| A17 | 0.51651 | Mejor resultado histórico registrado; exclusivamente referencia histórica, no integrado |
| A20 | 0.51643 | Referencia comparativa no integrada; `submission_A20.csv` |
| A22 Final Refit | 0.51298 | Modelo definitivo integrado; `submission_A22_FINAL.csv` |
| A23 Plain | 0.51453 | Experimento no integrado |
| A23 TerrainFiLM | 0.51405 | Experimento no integrado |

A20 y A22 son las dos submissions finales seleccionadas en Kaggle. A17 y A20 tienen mejores Public Scores que A22; la elección del producto considera integración efectiva, arquitectura e implementación disponibles, los 20 checkpoints originales, validación técnica y reproducibilidad de la inferencia. No implica superioridad de A22 en el leaderboard.

Faltan artefactos originales de entrenamiento de A20, incluidos los checkpoints completos A16+A20: no se afirma reproducibilidad completa de esa versión. Sus resultados se conservan como evidencia comparativa. No se publican submissions CSV ni predicciones privadas de test. [Resultados y fuente](docs/RESULTADOS_KAGGLE.md) · [Decisión del modelo](docs/DECISION_MODELO_FINAL.md).

## Instalación en Windows

Entorno comprobado: **CPython 3.14.3 x64**, PyTorch 2.15.0 CPU, Streamlit 1.68.0, NumPy 2.5.5, pandas 3.1.2 y Plotly 6.9.0. Se necesita Internet para instalar paquetes, consultar GFS y cargar recursos cartográficos. No se necesita GPU, TensorFlow, SciPy ni Jupyter para ejecutar el producto.

Desde PowerShell, en la raíz del proyecto, con Python 3.14 x64 instalado:

```powershell
$pythonBase = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python314\python.exe'
.\scripts\crear_entorno_entrega.ps1 -Python $pythonBase -Perfil modelo
.\.venv\Scripts\python.exe -I -B -m pip check
```

Si Python está instalado en otra ubicación, pasa ese ejecutable en `-Python`. El script utiliza **únicamente `.venv`** y conserva cualquier carpeta existente que no sea un entorno válido. [Perfiles y versiones](docs/ENTORNO_REPRODUCIBLE.md).

## Pesos y geografía

La distribución local preparada contiene `models/A22_INFERENCE.zip`: 20 checkpoints, configuración, manifiesto y normalización; excluye predicciones de test, submissions y logs.

El asset de GitHub Release se llamará `A22_INFERENCE.zip`. **Todavía no se ha publicado** en esta preparación. Cuando exista el Release:

```powershell
.\scripts\descargar_modelo.ps1
```

El script usa la ruta estable `releases/latest/download/A22_INFERENCE.zip` del repositorio y verifica su SHA-256. No es una confirmación de que el asset ya esté disponible. El paquete local permite ejecutar sin descargarlo.

`data/static.npz` se conserva localmente pero **no se publica**: no se ha acreditado permiso de redistribución. Obtén tu copia desde [Data de la competencia](https://www.kaggle.com/competitions/hackathon-ia-pucp-2026/data), con una cuenta autorizada y respetando sus condiciones. Después:

```powershell
$staticDescargado = Join-Path $env:USERPROFILE 'Downloads\static.npz'
.\.venv\Scripts\python.exe -I -B scripts\importar_static.py --origen $staticDescargado
.\.venv\Scripts\python.exe -I -B scripts\diagnosticar_entorno.py --perfil modelo
```

[Datos y hashes](data/README.md) · [Paquete de inferencia](models/README.md).

## Iniciar y utilizar

```powershell
.\.venv\Scripts\python.exe -I -B -m streamlit run streamlit_app.py --server.address 127.0.0.1 --server.port 8501
```

Abre `http://127.0.0.1:8501`. Selecciona ubicación, horizonte y **Consultar pronóstico**. Revisa la fuente, cobertura y hora de descarga antes de interpretar los indicadores. Variable, hora del mapa, mapa base, editor y filtros trabajan sobre la consulta cargada.

Los indicadores de riesgo abarcan el dominio; las series siguen la celda próxima a la ubicación. Los filtros limitan el mapa principal. Una actualización fallida conserva la consulta anterior e informa del error. Si A22 no puede producir WRF, se muestra GFS con el motivo de indisponibilidad.

## Verificación reproducible

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
node --test tests/editor_area.test.mjs
.\.venv\Scripts\python.exe -I -B scripts\probar_arranque.py
```

Node.js sólo es necesario para las pruebas JavaScript. Las pruebas reales de checkpoints requieren los pesos y `static.npz`; la prueba de inferencia archivada requiere un caché local.

Con una consulta GFS anterior en `app/salidas/a22/gfs_a22.npz`:

```powershell
.\.venv\Scripts\python.exe -I -B scripts\verificar_producto.py
.\.venv\Scripts\python.exe -I -B scripts\ejecutar_notebook.py
```

El segundo comando ejecuta las celdas del [notebook A22](train/THE_AVENGERZ_A22_REPRODUCIBLE_INFERENCE.ipynb) sin instalar Jupyter. Su modo `offline` no consulta la red.

Para reproducción histórica, coloca los datos oficiales y el ZIP original privado según [la guía](train/README.md), y establece `A22_REPRO_MODE=historical`. La ejecución histórica de 792 horas **no se repitió en esta preparación**, porque esos datos no están presentes.

Resultados comprobados: **59 pruebas Python y 6 JavaScript aprobadas**, carga estricta de 20 checkpoints, inferencia offline real de 24 horas, paridad exacta de la optimización respecto del código respaldado, notebook offline completo y arranque HTTP local. [Evidencia, comandos y límites](docs/QA_REGRESION.md).

## Alcance

La malla nominal de 3 km no garantiza precisión meteorológica de 3 km. GFS operativo puede diferir del histórico y combinar ciclos publicados. El umbral bajo cero orienta vigilancia; no confirma daño agrícola. La auditoría histórica conserva `audit_independent: false`. No se ha realizado validación con observaciones de campo ni se verificó una consulta meteorológica externa nueva durante estas pruebas.

## Documentación y licencia

[Reporte del producto](REPORTE_PRODUCTO.md) · [Arquitectura](docs/ARQUITECTURA_PREDICTORES.md) · [Decisión A22](docs/DECISION_MODELO_FINAL.md) · [Publicación](docs/PUBLICACION_GITHUB.md).

Código bajo [licencia MIT](LICENSE). Datos de competición y recursos de terceros conservan sus propios términos. Las atribuciones cartográficas permanecen en el dashboard.
