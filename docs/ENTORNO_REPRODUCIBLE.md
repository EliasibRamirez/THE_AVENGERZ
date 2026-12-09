# Entorno reproducible

Validado el 8 de diciembre de 2026 en Windows x64: **CPython 3.14.3**, pip 25.3, PyTorch 2.15.0 (runtime CPU), NumPy 2.5.5, pandas 3.1.2, Streamlit 1.68.0, Plotly 6.9.0, Matplotlib 3.11.2, requests 2.34.2 y tzdata 2026.6.

`pip check`: `No broken requirements found.` El inventario completo, sin rutas personales, está en [installed-win-py314.txt](../requirements/installed-win-py314.txt).

## Perfiles

| Archivo | Uso |
|---|---|
| requirements.txt | Perfil del producto: incluye modelo.txt |
| requirements/dashboard.txt | Dashboard y proveedor, sin instalar PyTorch |
| requirements/modelo.txt | Dashboard, A22 y exportación de mapas |
| requirements/desarrollo.txt | Dependencias para unittest y AppTest |
| requirements/entrenamiento.txt | Notebook interactivo opcional; no instalado en esta preparación |
| requirements/windows-py314.txt | Restricciones del entorno comprobado |
| requirements/windows-py312.txt | Archivo histórico conservado; no es el perfil verificado actual |

El producto no requiere TensorFlow, SciPy ni Jupyter. Node.js sólo se utiliza para la suite JavaScript; se ejecutó con la instalación 24.22.1 disponible en el equipo.

## Preparación

```powershell
$pythonBase = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python314\python.exe'
.\scripts\crear_entorno_entrega.ps1 -Python $pythonBase -Perfil modelo
.\.venv\Scripts\python.exe -I -B -m pip check
```

El script utiliza únicamente `.venv`. Una carpeta existente sin intérprete no se borra ni sobrescribe: primero debe respaldarse fuera del repositorio. El entorno anterior de esta preparación se conservó así antes de reconstruirlo.

Si Windows bloquea scripts descargados por firma, ejecuta `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\crear_entorno_entrega.ps1 -Python $pythonBase -Perfil modelo`. Para descargar los pesos, aplica el mismo prefijo a `scripts\descargar_modelo.ps1`. Esto sólo afecta al proceso iniciado; no modifica la política del sistema.

El cierre técnico repitió la instalación en una copia temporal sin `.venv`, datos ni credenciales iniciales, usando el perfil `desarrollo` (incluye `modelo`). Se creó un entorno nuevo desde Python base independiente y se instalaron 49 distribuciones desde los requirements y restricciones oficiales; pip pudo reutilizar ruedas de su caché. Los imports de dependencias se resolvieron dentro del entorno nuevo, sin usar el anterior ni variables opcionales de A22. [Resultados](evidence/A22/closure_clean_install.json).

Después de obtener los pesos y la geografía:

```powershell
.\.venv\Scripts\python.exe -I -B scripts\diagnosticar_entorno.py --perfil modelo
.\.venv\Scripts\python.exe -I -B -m streamlit run streamlit_app.py --server.address 127.0.0.1 --server.port 8501
```

No se certifican otras versiones o sistemas operativos sin ejecutar sus comprobaciones. El refit original registra PyTorch 2.11.0+cu130, NumPy 2.1.3, pandas 2.3.3 y Tesla T4. La carga real y la inferencia CPU actuales están documentadas en [QA](QA_REGRESION.md).
