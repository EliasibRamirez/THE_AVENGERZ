# Artefactos de A22 Final Refit

## Distribución de inferencia

`A22_INFERENCE.zip` ya está publicado como asset del [Release público v1.0.0](https://github.com/EliasibRamirez/THE_AVENGERZ/releases/tag/v1.0.0): **136 436 602 bytes**, 23 entradas bajo `A22_FINAL_REFIT/`.

Incluye configuración, manifiesto y parámetros de normalización originales, más **20 checkpoints**: Core/Wind × UNet/FNO × semillas 123, 1132, 2141, 3150 y 4159. Los checkpoints se conservaron byte por byte.

El paquete no está versionado en Git ni incluido en los ZIP automáticos del código fuente. Para descargarlo desde la raíz del proyecto:

```powershell
.\scripts\descargar_modelo.ps1
```

El script descarga el asset de GitHub Releases y verifica automáticamente su SHA-256 antes de instalarlo en `models/A22_INFERENCE.zip`. También está disponible la [descarga directa de v1.0.0](https://github.com/EliasibRamirez/THE_AVENGERZ/releases/download/v1.0.0/A22_INFERENCE.zip).

Si Windows bloquea el script por firma, usa `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\descargar_modelo.ps1`. La política sólo se aplica a ese proceso. Después ejecuta `.\.venv\Scripts\python.exe -I -B scripts\diagnosticar_entorno.py --perfil modelo`: debe confirmar `20/20 checkpoints válidos`. No es necesario extraer el ZIP.

SHA-256:

```text
92136a85c7ad03af423cf623deeb6f2fa55eb4f0ec51ad6f63e7783e93921221
```

`A22_INFERENCE_SHA256.txt` verifica el contenedor. `A22_CHECKPOINTS_SHA256.json` registra los hashes individuales de los 23 archivos. No contiene predicciones de test, CSV, datos oficiales, cachés ni logs.

El adaptador busca este ZIP por defecto. Se puede indicar otro paquete equivalente con `A22_ARTIFACTS`, y otra ubicación de la geografía oficial con `A22_STATIC`.

## Archivo original privado

`A22_FINAL_REFIT_RESULTADOS.zip` permanece sin cambios. Hash:

```text
2ef30e44a3a1d4f9e877d8cd902331cd93a28b795d14a16fff6fe39ab388b07c
```

Contiene, además de los pesos, referencias de test, submission y logs. No se publica íntegramente. Es necesario para las comprobaciones históricas que utilizan esas referencias.

## Reproducir el empaquetado

`scripts/preparar_inferencia.py` es una herramienta de mantenimiento que requiere el ZIP original privado `models/A22_FINAL_REFIT_RESULTADOS.zip`. **No es necesaria para los usuarios que simplemente quieren ejecutar el producto**: basta con descargar el asset publicado mediante `scripts/descargar_modelo.ps1`.

```powershell
.\.venv\Scripts\python.exe -I -B scripts\preparar_inferencia.py
```

El script exige el hash original y no sobrescribe un destino existente. Utiliza una lista cerrada y verifica cada archivo de salida.

El ZIP de inferencia se distribuye como asset del Release v1.0.0, fuera del historial Git. [Registro de publicación](../docs/PUBLICACION_GITHUB.md).

## Geografía y licencias

`static.npz` no forma parte del ZIP público. Se obtiene por acceso autorizado a Kaggle según [data/README.md](../data/README.md). No se ha acreditado autorización para redistribuir ese archivo.

El código usa A22, no A20 ni A23. [Selección del modelo](../docs/DECISION_MODELO_FINAL.md). Los datos y recursos de terceros conservan sus términos originales.
