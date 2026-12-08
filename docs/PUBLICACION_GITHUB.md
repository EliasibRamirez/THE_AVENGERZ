# Preparación para GitHub

Destino: [EliasibRamirez/THE_AVENGERZ](https://github.com/EliasibRamirez/THE_AVENGERZ). Se conserva la rama de trabajo actual. No se han realizado commits, push ni publicación de Release.

## Repositorio

Publicar código, estilos, tests, requirements, scripts, notebook, documentación, licencia y hashes del modelo. `docs/evidence/A22/parity_A22.csv` tiene una excepción explícita en .gitignore.

No incluir `.venv`, respaldos, datos oficiales, static.npz sin autorización, cachés, predicciones, submissions, ZIP original, secretos, archivos temporales ni los inventarios locales anteriores con rutas personales.

`static.npz` se obtiene según [data/README.md](../data/README.md). Su hash se verifica, pero no se deduce de ello una autorización de redistribución.

## Asset del Release

Archivo preparado: `models/A22_INFERENCE.zip`, **136 436 602 bytes**.

SHA-256: `92136a85c7ad03af423cf623deeb6f2fa55eb4f0ec51ad6f63e7783e93921221`.

Incluye exactamente 20 checkpoints y tres archivos originales de configuración/manifiesto/normalización. No se publica el ZIP completo de resultados. El inventario individual está en `models/A22_CHECKPOINTS_SHA256.json`.

GitHub bloquea blobs superiores a 100 MiB. Se usará un asset de Release; Git LFS no es necesario con esa distribución. [Límites oficiales](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github).

La ruta prevista de descarga es `https://github.com/EliasibRamirez/THE_AVENGERZ/releases/latest/download/A22_INFERENCE.zip`. Su uso requiere publicar antes el asset real. La disponibilidad pública todavía no se ha verificado.

## Revisión antes de autorizar la publicación

```powershell
git status --short --branch
git diff --check
.\.venv\Scripts\python.exe -I -B -m pip check
.\.venv\Scripts\python.exe -I -B scripts\diagnosticar_entorno.py --perfil modelo
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
node --test tests/editor_area.test.mjs
```

Revisar el contenido que se añadirá a Git; .gitignore no elimina archivos ya rastreados. Tras la autorización del responsable se podrá crear el commit y publicar el asset. Después deberá probarse su descarga sin autenticación y verificar el SHA-256. La comprobación de disponibilidad del Release no se atribuye a esta preparación local.

[QA y límites](QA_REGRESION.md).
