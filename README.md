# THE AVENGERZ · Pronóstico agrícola para la Cordillera Blanca

THE AVENGERZ ayuda a productores y técnicos agrícolas a identificar **dónde y cuándo se pronostican temperaturas bajo 0 °C**. En un terreno montañoso, una misma celda de un pronóstico global puede abarcar valles, laderas y cotas muy distintas. El producto combina una interfaz de análisis geográfico con un modelo de *downscaling* diseñado para proyectar el pronóstico sobre la grilla de referencia WRF de la competencia.

**Estado de esta versión:** el dashboard funciona con GFS operativo de Open-Meteo. La integración A22 está implementada, con el paquete final identificado, y aún requiere inferencia con los pesos reales y comparación numérica. A23 TerrainFiLM sigue sin integrarse.

## Arquitectura y flujo de datos

```text
Open-Meteo / GFS Global
  → Descarga, validación y caché de la grilla 17×13
  → Alineación horaria, lags, normalización y contexto topográfico
  → Ensemble A22 Core/Wind (GeoUNet + GeoFNO)
  → Pronóstico en la grilla de referencia WRF 70×35
  → Streamlit / Plotly: mapas, series e indicadores de heladas
```

El controlador conecta el servicio GFS con el predictor y la vista. La ruta GFS alimenta directamente el dashboard cuando el modelo neuronal está pendiente o falla. A22 aprende la transformación hacia los campos de referencia WRF. La aplicación ejecuta la red y proyecta su salida sobre esa grilla.

| Variable | Contrato de inferencia | Presentación |
|---|---|---|
| `RH` | Humedad relativa en % | % |
| `T` | Temperatura en kelvin | °C |
| `U` | Componente zonal del viento en m/s | m/s, con signo |
| `V` | Componente meridional del viento en m/s | m/s, con signo |

La entrada tiene **221 centros GFS en una grilla 17×13 de 0,25°**. Su espaciado nominal en el dominio es de unos 27–28 km. La salida tiene **2.450 centros WRF en una grilla 70×35**. Las coordenadas oficiales de `static.npz` dan aproximadamente **2,99–3,01 km entre centros vecinos**, con una conversión esférica local. El espaciado describe la malla, mientras que la exactitud meteorológica requiere evaluación aparte. El sistema conserva los timestamps en UTC y la interfaz muestra hora de Lima. [Contrato y archivos de datos](data/README.md)

## Funciones del dashboard

- Selección por localidad o coordenadas y horizontes de 6, 12, 24 o 48 horas, según cobertura.
- Mapas de temperatura, humedad y viento U/V con cartografía oscura o topográfica, hora seleccionable y valor por celda.
- Área inicial de 5×5 celdas GFS y rectángulo editable con aplicación, cancelación y restablecimiento. El intervalo térmico inclusivo se aplica a una décima de °C y se combina con el área. Ambos filtros afectan solo al mapa.
- Tarjetas de temperatura mínima, hora local de mínima, riesgo en la celda consultada y cobertura. Series horarias y un mapa de celdas bajo 0 °C con las horas de máxima afectación simultánea.
- Identificación de la fuente y fecha de descarga. Comparación GFS–WRF con la misma hora y escala, habilitada cuando la aplicación obtiene una salida neuronal válida.

## Estructura del proyecto

```text
THE_AVENGERZ/
├── streamlit_app.py             # Punto de entrada del dashboard
├── .streamlit/config.toml       # Tema y configuración de Streamlit
├── app/
│   ├── dashboard/               # Vista, controlador, mapas, CSS y editor geográfico
│   ├── modelo/                  # Contrato, artefactos, arquitecturas e inferencia A22
│   ├── gfs_forecast.py          # Adaptador de Open-Meteo
│   ├── servicios_a22.py        # Cobertura, caché y servicio de pronóstico
│   ├── pronostico_a22.py       # CLI de pronóstico y mapa de heladas
│   ├── comparar_a22.py         # Comparación numérica con la referencia de Kaggle
│   └── ejemplo_producto.py     # Ejemplo de la plantilla y cálculo de heladas
├── train/starter_notebook.ipynb # Notebook inicial de la competencia
├── data/README.md               # Datos oficiales y convenciones
├── models/README.md             # Identificación y rutas de artefactos
├── tests/                      # Pruebas de inferencia, dashboard y editor
├── requirements.txt
├── A22_FASE1.md                 # Guía de inferencia y paridad A22
└── REPORTE_PRODUCTO.md          # Reporte para evaluación
```

El árbol muestra el estado de trabajo local. El commit `8789db4` contiene la plantilla inicial. Para ejecutar el producto se necesita el árbol con el dashboard, el modelo y las pruebas. El notebook final de A22 y los artefactos de Kaggle se conservan por separado. El entorno `.venv/` y las salidas de ejecución en `app/salidas/` son locales.

**Tecnologías.** Python 3.12, NumPy, pandas, Requests y PyTorch para datos e inferencia. Streamlit y Plotly para el dashboard. Leaflet, CARTO y Esri para edición y cartografía. Matplotlib para la CLI. Jupyter para notebooks y Node.js para las pruebas JavaScript del editor.

## Instalación y ejecución local

Desde la raíz del proyecto, en PowerShell:

1. Instala Python 3.12. Para ejecutar la suite del editor, instala también Node.js con soporte para `node --test`.
2. Crea el entorno e instala las dependencias declaradas.

   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

3. Arranca Streamlit.

   ```powershell
   .\.venv\Scripts\python.exe -m streamlit run streamlit_app.py --server.address 127.0.0.1
   ```

4. Abre [el dashboard local](http://127.0.0.1:8501), elige ubicación y horizonte, y pulsa **Consultar pronóstico**. Open-Meteo, las teselas y la biblioteca Leaflet del editor requieren conexión.

### Artefactos para intentar la inferencia A22

GFS se puede consultar sin pesos. Para probar la ruta A22, configura el ZIP de **Final Refit** y el `static.npz` oficial antes de iniciar Streamlit. Si ambos están en `models/A22_FINAL_REFIT_RESULTADOS.zip` y `data/static.npz`, las rutas predeterminadas son suficientes. Para usar los archivos fuera del repositorio, por ejemplo en Descargas:

```powershell
$datos = Join-Path $env:USERPROFILE 'Downloads'
$env:A22_ARTIFACTS = Join-Path $datos 'A22_FINAL_REFIT_RESULTADOS.zip'
$env:A22_STATIC = Join-Path $datos 'static.npz'
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py --server.address 127.0.0.1
```

Para reproducir la comparación con Kaggle se requieren además `train.npz`, `test.npz` y la referencia `test_predictions_A22_FINAL.npz` del mismo ZIP. Registra dispositivo, versión de PyTorch y tolerancia al reportar el resultado. [Inventario y rutas de artefactos](models/README.md) · [CLI y comparación A22](A22_FASE1.md)

### Pruebas

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
node --test tests/editor_area.test.mjs
```

Las suites cubren el contrato temporal y espacial, mezclas, cobertura GFS, filtros del dashboard y movimiento y redimensionamiento del área. Las pruebas de interfaz con salidas WRF de prueba comprueban el comportamiento de la vista.

## Estado y limitaciones

| Estado | Evidencia o requisito |
|---|---|
| **Verificado** | Consulta GFS real y visualización de 221 celdas. Verificación en Chrome del editor, aplicación, cancelación y restablecimiento. La última ejecución registrada antes de esta revisión documental aprobó 31 pruebas de Python y 3 de JavaScript. |
| **Disponible** | Pronóstico GFS en el dashboard. La CLI y el controlador A22 están implementados para cargar los artefactos requeridos. |
| **Pendiente de validación** | Ejecutar A22 con los 20 checkpoints finales, contrastar la salida con Kaggle y verificar el mapa WRF con inferencia real. |
| **Integración pendiente** | A23 TerrainFiLM requiere un paquete final identificado, la decisión de variante, paridad numérica y adaptación del cargador. |
| **Limitaciones operativas** | GFS operativo y los insumos históricos de Kaggle pueden diferir. La disponibilidad depende de Open-Meteo y de la cobertura de los lags. El umbral de 0 °C se aplica a temperatura prevista por celda. El riesgo agronómico también depende del cultivo, la exposición y las condiciones del predio. |

[Reporte del producto](REPORTE_PRODUCTO.md)
