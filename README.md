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

Instala [Python 3.14 x64 para Windows](https://www.python.org/downloads/windows/). Descarga y extrae el código del repositorio, abre PowerShell en la carpeta que contiene `streamlit_app.py` y ejecuta:

```powershell
$pythonBase = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python314\python.exe'
.\scripts\crear_entorno_entrega.ps1 -Python $pythonBase -Perfil modelo
.\.venv\Scripts\python.exe -I -B -m pip check
```

Si Python está instalado en otra ubicación, pasa ese ejecutable en `-Python`. El script utiliza **únicamente `.venv`** y conserva cualquier carpeta existente que no sea un entorno válido. [Perfiles y versiones](docs/ENTORNO_REPRODUCIBLE.md).

Si Windows bloquea un `.ps1` descargado por no estar firmado, ejecuta ese script en un proceso con política temporal. No cambia la política de Windows ni requiere activar `.venv`:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\crear_entorno_entrega.ps1 -Python $pythonBase -Perfil modelo
```

## Pesos y geografía

El [Release público v1.0.0](https://github.com/EliasibRamirez/THE_AVENGERZ/releases/tag/v1.0.0) ya está publicado. Su asset `A22_INFERENCE.zip` contiene los 20 checkpoints, configuración, manifiesto y parámetros de normalización. No incluye predicciones de test, submissions ni logs.

El paquete se distribuye por GitHub Releases: **no está incluido en el repositorio Git ni en los ZIP automáticos del código fuente**. Si acabas de descargar el repositorio, sigue este orden: instalar Python y dependencias, descargar A22, obtener e importar `static.npz`, validar el entorno e iniciar Streamlit.

**1. Descargar A22.** Después de completar la sección «Instalación en Windows», ejecuta desde la raíz del proyecto:

```powershell
.\scripts\descargar_modelo.ps1
```

Si aparece el bloqueo de firma indicado anteriormente, el comando equivalente es `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\descargar_modelo.ps1`.

El script descarga el asset mediante `releases/latest/download/A22_INFERENCE.zip` y verifica automáticamente el SHA-256 antes de instalarlo en `models/A22_INFERENCE.zip`. El hash esperado es:

```text
92136a85c7ad03af423cf623deeb6f2fa55eb4f0ec51ad6f63e7783e93921221
```

**2. Obtener e importar la geografía.** `data/static.npz` se obtiene separadamente y no se publica: no se ha acreditado permiso de redistribución. Descárgalo desde [Data de la competencia](https://www.kaggle.com/competitions/hackathon-ia-pucp-2026/data), con una cuenta autorizada y respetando sus condiciones. Después:

```powershell
$staticDescargado = Join-Path $env:USERPROFILE 'Downloads\static.npz'
.\.venv\Scripts\python.exe -I -B scripts\importar_static.py --origen $staticDescargado
```

**3. Validar el entorno.** Con los pesos y `static.npz` instalados, ejecuta:

```powershell
.\.venv\Scripts\python.exe -I -B scripts\diagnosticar_entorno.py --perfil modelo
```

El diagnóstico comprueba el entorno y la carga de los 20 checkpoints. A continuación, inicia Streamlit con el comando de la sección siguiente. [Datos y hashes](data/README.md) · [Paquete de inferencia](models/README.md).

El resultado esperado incluye `20/20 checkpoints válidos`, sin mensajes `Revisar:` y con código de salida cero. El ZIP se lee directamente; no debes extraer ni mover los checkpoints.

## Iniciar y utilizar

```powershell
.\.venv\Scripts\python.exe -I -B -m streamlit run streamlit_app.py --server.address 127.0.0.1 --server.port 8501
```

Abre `http://127.0.0.1:8501`. Selecciona ubicación, horizonte y **Consultar pronóstico**. Revisa la fuente, cobertura y hora de descarga antes de interpretar los indicadores. Variable, hora del mapa, mapa base, editor y filtros trabajan sobre la consulta cargada.

Al terminar una consulta correcta verás **GFS disponible** y **WRF / A22 disponible**, el mapa regional, indicadores de mínima y celdas bajo cero, series horarias y comparación GFS/WRF. La etiqueta A22 identifica siempre Final Refit. Se representan seis gráficos. La primera consulta descarga GFS y ejecuta los 20 miembros en CPU; tarda más que cambiar un filtro. El editor «Modificar área» permite arrastrar las esquinas y aplicar la selección.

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

La [guía de reproducción histórica](train/README.md) requiere los datos oficiales y el ZIP original privado. En el cierre técnico se localizaron y verificaron sus hashes y **las dos auditorías de 792 horas por separado**: paridad tensorial exacta; la segunda corrige el redondeo del CSV. Se verificó la evidencia existente sin repetir innecesariamente la inferencia ni el entrenamiento. [Registro agregado](docs/evidence/A22/closure_historical.json).

Resultados comprobados en **una copia temporal con `.venv` nuevo**: **59 pruebas Python y 6 JavaScript aprobadas**, descarga del asset público, importación del static oficial, carga estricta de 20 checkpoints, inferencia archivada y una consulta GFS nueva con 24 horas A22 reales. Chrome mostró seis gráficos y permitió editar el área. También pasaron el notebook offline y el arranque HTTP. La paridad exacta de la optimización se conserva como evidencia anterior. [Evidencia, comandos y límites](docs/QA_REGRESION.md).

## Alcance

La malla nominal de 3 km no garantiza precisión meteorológica de 3 km. GFS operativo puede diferir del histórico y combinar ciclos publicados. El umbral bajo cero orienta vigilancia; no confirma daño agrícola. La auditoría histórica conserva `audit_independent: false`. La consulta meteorológica externa funcionó en el cierre técnico; no constituye validación con observaciones de campo ni reproducción completa del entrenamiento.

## Documentación y licencia

[Reporte del producto](REPORTE_PRODUCTO.md) · [Arquitectura](docs/ARQUITECTURA_PREDICTORES.md) · [Decisión A22](docs/DECISION_MODELO_FINAL.md) · [Publicación](docs/PUBLICACION_GITHUB.md).

Código bajo [licencia MIT](LICENSE). Datos de competición y recursos de terceros conservan sus propios términos. Las atribuciones cartográficas permanecen en el dashboard.
