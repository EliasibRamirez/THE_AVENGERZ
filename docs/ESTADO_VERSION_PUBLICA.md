# Estado de la versión pública

Comprobado el 8 de diciembre de 2026: repositorio público `EliasibRamirez/THE_AVENGERZ`, rama predeterminada `main`, PR #1 fusionado y commit de integración `df4f3a6`. El Release `v1.0.0` está publicado con el asset `A22_INFERENCE.zip`, 136 436 602 bytes. [Registro de publicación](PUBLICACION_GITHUB.md).

## Cierre técnico local

Los ajustes de documentación y del descargador permanecen en la rama local `checkpoint/dashboard-integrado-20261207`, HEAD `965ab37`, sin staging ni nuevos commits o push. Los tres cambios documentales previos se conservaron y ampliaron con las correcciones justificadas del cierre.

Una copia temporal creó un entorno nuevo con Python 3.14.3 x64 y 49 distribuciones. Pasaron pip check, diagnóstico, 59 pruebas Python y 6 JavaScript sin omisiones. Se descargó el asset público con su hash correcto y se importó el static oficial. Una consulta GFS nueva ejecutó A22 real durante 24 horas; Chrome mostró seis gráficos y verificó el editor de área. [Evidencia](evidence/A22/closure_clean_install.json).

Se localizaron los datos oficiales y se verificaron las dos auditorías anteriores de 792 horas por separado: paridad tensorial exacta y CSV numéricamente coincidente en la segunda, con bytes distintos. No fue necesario repetir la inferencia histórica. [Registro](evidence/A22/closure_historical.json).

## Distribución y límites

Código, documentación, pruebas, notebook y hashes en Git. Pesos, configuración y normalización en el asset de Release, fuera de Git y de sus ZIP automáticos. ZIP original privado, datasets, static, submissions, predicciones, cachés, credenciales, entornos y respaldos excluidos.

El uso por terceros requiere acceso legítimo al static oficial. No se acreditó permiso para redistribuirlo. Se conserva `audit_independent: false`; la inferencia verificable no equivale a reproducción completa del entrenamiento, validación de campo ni garantía de un único ciclo GFS.

[Instalación](../README.md) · [QA](QA_REGRESION.md) · [Cierre técnico](CIERRE_TECNICO.md).
