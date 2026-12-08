# Artefactos de A22 Final Refit

## Distribución de inferencia

`A22_INFERENCE.zip`: **136 436 602 bytes**, 23 entradas bajo `A22_FINAL_REFIT/`.

Incluye configuración, manifiesto y normalización originales, más Core/Wind × UNet/FNO × semillas 123, 1132, 2141, 3150 y 4159. Los 20 checkpoints se conservaron byte por byte.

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

```powershell
.\.venv\Scripts\python.exe -I -B scripts\preparar_inferencia.py
```

El script exige el hash original y no sobrescribe un destino existente. Utiliza una lista cerrada y verifica cada archivo de salida.

El ZIP de inferencia supera 100 MiB: se distribuirá como asset de Release, no como blob normal. El Release no se ha publicado durante esta preparación. [Guía de publicación](../docs/PUBLICACION_GITHUB.md).

## Geografía y licencias

`static.npz` no forma parte del ZIP público. Se obtiene por acceso autorizado a Kaggle según [data/README.md](../data/README.md). No se ha acreditado autorización para redistribuir ese archivo.

El código usa A22, no A20 ni A23. [Selección del modelo](../docs/DECISION_MODELO_FINAL.md). Los datos y recursos de terceros conservan sus términos originales.
