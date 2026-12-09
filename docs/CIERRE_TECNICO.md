# Cierre técnico definitivo · 8 de diciembre de 2026

## A. Estado general

Se revisó la entrega pública y se preservaron los tres cambios documentales previos. Se completó la guía de instalación y se corrigió el descargador para Windows PowerShell 5.1: su destino se calcula después de enlazar parámetros y la petición utiliza `-UseBasicParsing`. No se cambió el predictor, arquitectura, normalización ni pesos.

## B. Documentación

Se revisaron README, reporte de producto, A22_FASE1, modelos, datos, QA, arquitectura, estado público y registro de publicación. Se corrigieron también las referencias obsoletas en entorno, selección/resultados de modelos, promoción y notebooks. A17 sigue como referencia histórica, A20 como comparativo sin artefactos completos y A22 como único predictor integrado.

La guía principal describe Python, creación de `.venv`, descarga verificada del asset, static autorizado, diagnóstico de 20 checkpoints, inicio de Streamlit y lo que debe observarse. Se documentó la ejecución temporal de scripts bloqueados por firma, sin cambiar políticas del sistema. [Instalación](../README.md) · [QA](QA_REGRESION.md).

## C. Modelo A22

Los 20 checkpoints se cargaron con `strict=True` y se cotejaron los 23 hashes originales. La instalación limpia produjo inferencia real de 24 horas con GFS nuevo, salida `(24,70,35,4)` finita, y seis gráficos.

Se localizaron los datos oficiales y ambas auditorías de 792 horas. Se verificaron por separado sus hashes, configuración, tiempos, orientación e IDs del sample. Core, Wind y salida final tienen error máximo y RMSE cero. La segunda auditoría corrige el redondeo y coincide numéricamente con el CSV original; los bytes difieren. Se verificó evidencia válida existente, sin repetir innecesariamente esa inferencia ni entrenar. No se acredita reproducción completa del entrenamiento. [Registro histórico](evidence/A22/closure_historical.json).

## D. Instalación limpia

Copia temporal separada, sin entorno ni datos iniciales; Python 3.14.3 x64 base independiente y `.venv` nuevo. Se instalaron 49 distribuciones desde los requirements oficiales, con `pip check` correcto e imports dentro del entorno nuevo. El perfil desarrollo incluye el perfil modelo. No se requirieron variables opcionales de rutas A22 ni el entorno anterior.

El script descargó el asset público: 136 436 602 bytes, SHA-256 `92136a85c7ad03af423cf623deeb6f2fa55eb4f0ec51ad6f63e7783e93921221`. Se importó el static oficial y se suministró separadamente el caché privado para la prueba archivada. Chrome ejecutó `streamlit_app.py` sin sustituir adquisición ni predictor: consulta externa GFS, A22 disponible, seis gráficos y editor con arrastre/aplicación. Los procesos creados se detuvieron. [Registro completo](evidence/A22/closure_clean_install.json).

## E. Pruebas

| Prueba | Resultado | Evidencia |
|---|---|---|
| Instalación nueva y pip check | PASS | closure_clean_install.json |
| Descarga e integridad del asset | PASS | closure_clean_install.json |
| Rechazo de descarga con hash incorrecto | PASS | closure_clean_install.json |
| Static y diagnóstico del perfil modelo | PASS | closure_clean_install.json |
| Carga estricta y hashes de 20 checkpoints | PASS | closure_historical.json; pruebas reales |
| 59 pruebas Python, sin omisiones | PASS | closure_clean_install.json |
| 6 pruebas JavaScript, sin omisiones | PASS | closure_clean_install.json |
| Inferencia archivada y notebook offline | PASS | closure_clean_install.json |
| Consulta GFS nueva → A22 → seis gráficos | PASS | closure_clean_install.json |
| Chrome y editor de área reales | PASS | closure_clean_install.json |
| Auditorías de 792 horas verificadas por separado | PASS | closure_historical.json |
| Enlaces internos y enlaces públicos GitHub/Python | PASS | closure_publication.json |
| Exclusiones, integridad y git diff --check | PASS | closure_publication.json |
| Consulta anónima del enlace Kaggle Data | BLOCKED | HTTP 404; los archivos oficiales locales sí se verificaron |

Los enlaces, exclusiones y diff se registran en [closure_publication.json](evidence/A22/closure_publication.json). Los registros anteriores se conservan identificados como históricos.

## F. GitHub y publicación

Consulta remota de solo lectura: repositorio público `EliasibRamirez/THE_AVENGERZ`, `main` predeterminada, PR #1 fusionado, integración `df4f3a6` y Release `v1.0.0` con el asset correcto. Rama local `checkpoint/dashboard-integrado-20261207`, HEAD `965ab37`. No se hizo staging, commit, push, merge, cambio de rama ni modificación remota.

El [inventario del cierre](evidence/A22/closure_publication.json) enumera todos los archivos publicables y las diferencias locales. Conserva los 85 archivos previstos y añade únicamente el verificador de auditorías, este informe y tres registros agregados del cierre. Datos oficiales, static, ZIP original, submissions, predicciones, cachés, credenciales, entornos y respaldos permanecen excluidos. El asset público y el ZIP privado original no se modificaron.

## G. Conclusión

El producto de inferencia y los cambios del cierre están técnicamente preparados para revisión y autorización de publicación. La instalación limpia y la interacción real están verificadas. El acceso legítimo de terceros al static sigue siendo un requisito externo; no se acreditó permiso para redistribuirlo. La disponibilidad anónima de Kaggle no se pudo confirmar. No se afirma reproducción completa del entrenamiento ni precisión validada contra estaciones.
