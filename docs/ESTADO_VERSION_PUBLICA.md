# Estado de la versión pública

Preparación local del 8 de diciembre de 2026. **No se ha realizado commit, push ni publicación de Release.**

Producto A22 funcional en la verificación local: 20 checkpoints cargados, inferencia sobre GFS archivado, dashboard AppTest con salida real, HTTP local y serialización comprobados. Python 3.14.3; 59 pruebas Python y 6 JavaScript aprobadas.

El notebook offline completó 25 horas. La inferencia histórica de 792 horas no se repitió por falta de datos oficiales. La reconstrucción desde la referencia conserva valores numéricos del CSV, pero no bytes idénticos. `audit_independent: false`.

## Distribución preparada

Código, documentos, pruebas, notebook y hashes en Git. `models/A22_INFERENCE.zip` como asset de Release: 23 archivos, sin predicciones de test ni submission. ZIP original, datos, cachés y entornos excluidos.

`static.npz` permanece local y excluido; se documenta su obtención autorizada porque no se acreditó permiso de redistribución. El uso por un tercero requiere acceso legítimo a ese archivo.

No se certificó una nueva consulta al proveedor, una única procedencia de ciclo para el archivo archivado, precisión de campo ni despliegue público en Internet.

[Instalación](../README.md) · [QA](QA_REGRESION.md) · [Publicación](PUBLICACION_GITHUB.md).
