# Evidencia A22

## Preparación actual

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
