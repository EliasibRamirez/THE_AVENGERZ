# Arquitectura de predictores

A22 Final Refit es el único predictor regional registrado.

```text
Open-Meteo / GFS Global
  → app/gfs_forecast.py
  → app/pronostico_operativo.py
  → app/dashboard/controlador.py
  → A22Predictor → A22Artifacts → A22Ensemble
  → WRFPrediction → dashboard Streamlit / Plotly
```

GFS se conserva si el predictor falla. La interfaz comunica la causa; no crea WRF mediante interpolación de relleno.

## Contrato

Entrada `(N,17,13,4)`: RH/T/U/V, %, K, m/s, m/s; UTC; norte a sur. Salida `(H,70,35,4)`: mismas variables y unidades; latitud y longitud ascendentes. WRF es el campo regional aprendido a partir del objetivo WRF, no una ejecución física nueva del simulador.

Seis lags `[0,1,2,-1,-2,6]` bajo `t-lag`, seis máscaras y cuatro señales cíclicas: 34 canales meteorológicos. Geografía: 11 canales. Normalización congelada; salida residual `c + delta * scale`. MOS participa como característica.

Core/Wind × UNet/FNO × cinco semillas. La preasignación del tensor de cinco miembros evita duplicar la lista y el stack sin cambiar el orden de reducción. Se comprobó paridad exacta con el código original sobre 24 horas archivadas.

## Cobertura y caché

La ruta operativa exige el contexto temporal completo de A22; la reproducción histórica conserva máscaras de horas ausentes. La consulta solicita siete horas pasadas y dos futuras adicionales.

El caché operativo tiene versión 1, proveedor, modelo, variables, unidades, coordenadas y política de muestreo. Un caché antiguo o incompatible se refresca; la actualización es atómica. El endpoint no garantiza un único ciclo GFS y esa limitación queda explícita en los metadatos.

Solicitudes con dos intentos como máximo, espera breve y presupuesto compartido de 30 s por defecto. Timeouts de conexión/lectura de hasta 3/6 s por intento. El comportamiento de resolución de red depende del sistema operativo.

## Configuración

- `A22_ARTIFACTS`: paquete de inferencia; por defecto `models/A22_INFERENCE.zip`.
- `A22_STATIC`: geografía oficial; por defecto `data/static.npz`.
- `AVENGERZ_MODEL`: por defecto `a22`; otros nombres no registrados se rechazan.
- `A22_REPRO_MODE`: modo del notebook, `offline` o `historical`.

La vista conserva resultados y filtros si falla una actualización. El editor funciona en memoria si el navegador bloquea sessionStorage. Los estilos, distribución y controles visuales aprobados se conservan.

## Verificación del recorrido completo

En una instalación limpia se ejecutó la cadena completa con una descarga Open-Meteo nueva, el asset público A22 y el static oficial importado. Salida real de 24 horas `(24,70,35,4)`, float32 finita. Chrome abrió `streamlit_app.py` sin sustituir adquisición ni predictor, mostró `WRF / A22 disponible` y seis gráficos; también se comprobó el editor. [Evidencia](evidence/A22/closure_clean_install.json). La paridad histórica de 792 horas se verificó por separado desde sus dos auditorías existentes.
