# Evidencia A22

## Cierre técnico definitivo

- [closure_clean_install.json](closure_clean_install.json): entorno nuevo, instalación real, asset descargado, importación de static, 59 pruebas Python y 6 JavaScript, diagnóstico, notebook, inferencia archivada y consulta GFS nueva; Chrome con la aplicación real y editor.
- [closure_historical.json](closure_historical.json): verificación de las dos auditorías de 792 horas por separado, hashes oficiales, 20 miembros, tensores, sample e integridad de cada submission. No ejecuta una inferencia histórica nueva.
- [closure_publication.json](closure_publication.json): estado remoto de solo lectura, enlaces, exclusiones, integridad e inventario publicable del cierre.

Estos registros describen el cierre actual. Los siguientes se conservan como evidencia de la preparación anterior; sus límites y estados de publicación corresponden a ese momento y no sustituyen los resultados del cierre.

## Preparación anterior conservada

- `verification_final.json`: carga estricta real de 20 checkpoints, inferencia archivada de 24 horas, paridad exacta de la optimización, rangos, tiempos, memoria y AppTest.
- `streamlit_startup.json`: HTTP local de salud y página, con proceso detenido al finalizar.
- `browser_final.json`: Chrome con salida A22 real archivada, seis gráficos, carga de Leaflet, arrastre y aplicación del área.
- `reference_csv_verification.json`: serialización desde la referencia congelada; no constituye una inferencia histórica nueva.
- `notebook_offline.json`: ejecución completa del notebook offline con 25 horas.
- `tests_final.json`: resultados observados de las suites.
- `environment_final.json`: versiones y pip check, sin rutas personales.
- `publication_check.json`: exclusiones, límites de tamaño, búsqueda textual de secretos/rutas personales y conservación de pesos, arquitectura y estilos.

Los registros agregados no contienen campos completos de test ni entradas privadas.

## Evidencia histórica conservada

`decision_A22_AUDIT.json` registra 792 horas en GPU y paridad tensorial; su CSV tiene `csv_exact_match: false`. `parity_A22.csv` registra errores cero frente a la referencia en esa ejecución anterior.

No se modifican esos registros para aparentar una nueva validación. `audit_independent: false` se mantiene. El NPZ reproducido histórico y los datos oficiales no se redistribuyen.

La segunda auditoría localizada en Descargas tiene decisión y submission diferentes: corrige el redondeo float32. Ambas se verificaron en `closure_historical.json`, sin combinar resultados. `csv_exact_match` en las decisiones antiguas compara valores antes de escribir; la coincidencia de bytes se comprueba y registra aparte.
