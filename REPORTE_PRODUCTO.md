# Reporte del producto · THE AVENGERZ

**Producto** · Pronóstico agrícola local para la Cordillera Blanca. [Instalación y ejecución](README.md)

**Integrantes y video pitch** · Pendientes de consignar en la entrega.

## 1. ¿Qué modelo o arquitectura usaron?

Implementamos la inferencia de **A22 Final Refit**, un ensemble de reducción de escala con GeoUNet y GeoFNO en dos ramas. Core usa MOS multivariable con prior identidad y cuatro salidas escalares. Wind añade una cabeza vectorial para U/V y pondera más los errores del viento. Cada combinación de rama y arquitectura tiene cinco semillas. Se promedian las semillas, se mezclan las arquitecturas con W15 y se integra el especialista de viento con pesos congelados. El modelo recibe GFS con seis lags, máscaras de disponibilidad, características cíclicas de hora y día y once canales topográficos. La función objetivo combina MSE y RMSE normalizados con una penalización de humedad fuera del intervalo físico.

El *screening* eligió la mezcla con mayo y la comprobó con cortes de junio y auditoría histórica. La configuración del refit registra mejoras del *screening* de **+0,003107**, **+0,002967** y **+0,001523** frente a Core en esos periodos, medidas con la métrica de competición. La auditoría histórica pertenece a los datos oficiales de entrenamiento y ya había sido examinada. El ZIP del refit incluye **20 checkpoints**, con **141.339.850 bytes** en conjunto sin compresión del ZIP, y registra una Tesla T4 para la ejecución del notebook. Quedan pendientes de consignar el score público verificado, el recuento de parámetros, la latencia operativa de 24 horas y la paridad aplicación–Kaggle. [Verificación A22](A22_FASE1.md)

## 2. ¿Para quién es y qué problema le resuelve?

Está dirigido a productores, técnicos agrícolas y responsables de monitoreo de parcelas en la Cordillera Blanca. En terrenos con diferencias de altitud dentro de una misma celda GFS, un pronóstico regional deja incertidumbre sobre qué zonas conviene vigilar primero y en qué parte de la noche puede bajar la temperatura de 0 °C.

El dashboard permite ubicar un sector de interés, revisar su mínima prevista y su hora en Lima, y comparar esa lectura con las celdas cercanas. Así, el usuario puede decidir dónde concentrar la observación de campo y cuándo revisar sensores o activar su protocolo local de heladas.

## 3. ¿Cuál es la propuesta de valor del producto?

THE AVENGERZ reúne en una misma consulta la mínima prevista, su hora, las zonas bajo 0 °C y la cobertura de los datos. El usuario puede delimitar el área que le interesa y filtrar por intervalo térmico para concentrarse en las celdas que requieren seguimiento. La interfaz informa la fuente y la fecha de descarga para que el usuario sepa qué pronóstico está observando.

## 4. ¿Por qué tu producto es diferente a algo usual?

El producto combina análisis territorial y temporal. Se puede mover y redimensionar un área sobre el mapa, contar sus celdas y explorar el pronóstico para una hora y un intervalo de temperatura concretos. Las series horarias y el mapa de cobertura ayudan a distinguir el riesgo de la ubicación seleccionada de un evento que afecta simultáneamente a varias celdas.

La inferencia A22 está diseñada para trasladar la información de GFS a la grilla WRF mediante contexto temporal, relieve y especialización en viento. La interfaz permite comparar ambas grillas con la misma hora y escala cuando hay una salida neuronal válida. Mientras se valida esa integración con los pesos reales, el dashboard identifica el resultado operativo como GFS y la capa WRF como pendiente.

## 5. ¿Cómo usa el producto la salida de tu modelo?

El servicio obtiene GFS de Open-Meteo en una grilla de **17×13** y valida las horas necesarias para construir los lags. El predictor A22 prepara las entradas normalizadas, ejecuta sus miembros y combina sus salidas en campos horarios **70×35** de humedad, temperatura y viento sobre la grilla de referencia WRF. El mapa usa las coordenadas oficiales, con un espaciado aproximado de 3 km entre centros. En la capa operativa GFS, que sí se verificó en navegador, se muestran las cuatro variables sobre las 221 celdas de entrada.

La vista convierte T de kelvin a °C y calcula la mínima, la hora de mínima, qué celdas bajan de 0 °C y cuándo se alcanza el máximo simultáneo. La selección geográfica y el filtro térmico solo controlan las celdas visibles, de modo que las series, los indicadores y la comparación siguen usando sus datos de origen.

## 6. Limitaciones y próximos pasos

El GFS de Open-Meteo puede diferir de los campos históricos de Kaggle y la disponibilidad del pronóstico depende del proveedor y de la cobertura de los lags. El umbral representa temperatura del aire prevista por celda. El daño en cultivos también depende de la exposición, el estado fenológico y las condiciones locales. La app aún requiere contrastes con observaciones de campo antes de poder cuantificar su utilidad agronómica.

El próximo paso es ejecutar el refit A22 con los artefactos reales, comparar sus salidas con Kaggle y medir latencia y memoria. A23 TerrainFiLM requiere confirmar su variante y decisión, validar sus artefactos y demostrar paridad antes de integrarlo. Con inferencia validada, se puede evaluar el pronóstico alrededor de 0 °C frente a estaciones o sensores agrícolas y cuantificar localmente aciertos y falsas alarmas.
