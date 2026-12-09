# Publicación completada en GitHub

La entrega de THE AVENGERZ está publicada en el repositorio público y dispone de un Release con los artefactos de inferencia A22.

| Elemento | Estado publicado |
|---|---|
| Repositorio público | [EliasibRamirez/THE_AVENGERZ](https://github.com/EliasibRamirez/THE_AVENGERZ) |
| Rama predeterminada | `main` |
| Integración | [Pull Request #1](https://github.com/EliasibRamirez/THE_AVENGERZ/pull/1), fusionado en `main` |
| Commit de integración | [`df4f3a6`](https://github.com/EliasibRamirez/THE_AVENGERZ/commit/df4f3a6c14c379f01a07de5e2995d4310b2cf453) |
| Release publicado | [v1.0.0](https://github.com/EliasibRamirez/THE_AVENGERZ/releases/tag/v1.0.0) |
| Asset publicado | [A22_INFERENCE.zip](https://github.com/EliasibRamirez/THE_AVENGERZ/releases/download/v1.0.0/A22_INFERENCE.zip) |
| Tamaño del asset | 136 436 602 bytes |

## Distribución e integridad de A22

SHA-256 del asset publicado:

```text
92136a85c7ad03af423cf623deeb6f2fa55eb4f0ec51ad6f63e7783e93921221
```

El paquete contiene exactamente 23 archivos: **20 checkpoints originales**, configuración, manifiesto y parámetros de normalización. Los checkpoints y los otros tres archivos se cotejaron byte por byte con el paquete original privado y con el inventario `models/A22_CHECKPOINTS_SHA256.json`. La carga de los 20 miembros mediante `load_state_dict(strict=True)` y la inferencia real están registradas en [QA](QA_REGRESION.md).

`A22_INFERENCE.zip` es un asset independiente de GitHub Releases: no está incluido en el repositorio Git ni en los ZIP automáticos del código fuente. Se descarga desde la raíz del proyecto mediante:

```powershell
.\scripts\descargar_modelo.ps1
```

El script utiliza `releases/latest/download/A22_INFERENCE.zip`, descarga el asset y comprueba su SHA-256 contra `models/A22_INFERENCE_SHA256.txt` antes de instalarlo en `models/A22_INFERENCE.zip`. La descarga directa de v1.0.0 figura en la tabla anterior.

## Contenido público y exclusiones

El repositorio publica código, estilos, pruebas, requirements, scripts, notebook, documentación, licencia y hashes del modelo. `docs/evidence/A22/parity_A22.csv` contiene evidencia agregada y tiene una excepción explícita en `.gitignore`.

Se excluyen `.venv`, credenciales, respaldos, datasets oficiales, submissions privadas, predicciones de test, cachés y el ZIP original `A22_FINAL_REFIT_RESULTADOS.zip`. Ninguno de esos datos privados forma parte del asset de inferencia.

`static.npz` se obtiene separadamente mediante acceso autorizado a Kaggle, según [data/README.md](../data/README.md). No se redistribuye: su hash acredita identidad, pero no constituye un permiso de publicación. El procedimiento de instalación e importación está en el [README](../README.md).

## Alcance de la reproducibilidad

**Inferencia del producto:** el repositorio aporta la arquitectura implementada y el asset del Release aporta pesos, configuración y normalización para ejecutar A22 sin entrenar. Se comprobó carga estricta de los 20 checkpoints e inferencia offline con GFS archivado; los resultados y sus límites están en [QA](QA_REGRESION.md).

El cierre técnico añadió una instalación desde cero: descarga real del asset con el script corregido para Windows PowerShell 5.1, entorno nuevo, static importado y consulta GFS externa nueva. Chrome ejecutó la aplicación real, mostró seis gráficos A22 y verificó el editor. [Evidencia](evidence/A22/closure_clean_install.json). Los ajustes del cierre están guardados localmente y aún no se han preparado en staging ni publicado.

**Reproducción histórica de 792 horas:** es una comprobación de inferencia sobre el test oficial, no una repetición del entrenamiento. Requiere `train.npz`, `test.npz`, `sample_submission.csv` y las referencias del ZIP original privado. En el cierre técnico se encontraron los cuatro datos oficiales y las dos auditorías anteriores; se verificaron sus hashes, tensores, tiempos e IDs del sample por separado. Ambas tienen error tensorial máximo cero; la segunda corrige el redondeo y coincide numéricamente con el CSV original. Sus bytes difieren. Se verificó evidencia existente, sin repetir la inferencia histórica. [Registro](evidence/A22/closure_historical.json). El Release público no incluye esos archivos ni referencias privadas.

**Reproducción completa del entrenamiento:** no está acreditada por la distribución de inferencia. El notebook publicado carga pesos y no vuelve a entrenar los 20 miembros; reproducir el entrenamiento completo requiere los procedimientos y artefactos originales correspondientes.

Se mantienen `audit_independent: false` y la distinción entre coincidencia numérica y coincidencia de bytes del CSV. No se afirma una nueva evaluación meteorológica independiente ni identidad exacta del CSV histórico.
