# Resultados de Kaggle y submissions finales

**Fuente:** captura del registro de submissions de Kaggle compartida por el equipo el 8 de diciembre de 2026, conservada en `docs/evidence/kaggle_submissions_2026-12-08.png`.

## Dos submissions finales seleccionadas

| Archivo exacto | Versión | Public Score | Uso |
|---|---|---:|---|
| `submission_A20.csv` | A20 · Multiscale Vector Wind Specialist + WarmCos | **0.51643** | Referencia comparativa de Kaggle; no integrada al producto. |
| `submission_A22_FINAL.csv` | A22 Final Refit · Core + Wind | **0.51298** | Modelo definitivo integrado en el dashboard y el producto THE AVENGERZ. |

La captura identifica A20 y A22 como las dos submissions finales seleccionadas en Kaggle. Esa selección competitiva se distingue de la elección del predictor del producto: el dashboard utiliza exclusivamente A22 Final Refit.

## Referencias y experimentos no seleccionados

| Archivo | Public Score | Estado |
|---|---:|---|
| `submission_A17.csv` | 0.51651 | Mejor resultado histórico registrado; exclusivamente referencia histórica, no integrado. |
| `submission_A23_Plain.csv` | 0.51453 | Experimento A23 Plain; no integrado. |
| `submission_A23_TerrainFiLM.csv` | 0.51405 | Experimento A23 TerrainFiLM; no integrado. |
| `submission (1).csv` | 0.49333 | Envío anterior. |
| `submission_D5_MOSBlend.csv` | 0.49705 | Experimento D5. |


**Disponibilidad y publicación:** `submission_A22_FINAL.csv` se conserva exclusivamente dentro del ZIP original privado `A22_FINAL_REFIT_RESULTADOS.zip`. El CSV A20 no está presente en esta copia; su nombre y score se conservan como evidencia comparativa de Kaggle. Ninguna submission CSV ni predicción privada de test se incluye en el repositorio público o en `A22_INFERENCE.zip`.

## Interpretación correcta

- A17 (0.51651) y A20 (0.51643) tienen Public Scores superiores a A22 (0.51298). A17 figura exclusivamente como referencia histórica; A20 es una referencia comparativa no integrada.
- A22 es el modelo definitivo por su integración efectiva con el dashboard, la disponibilidad de su arquitectura e implementación, sus 20 checkpoints originales y normalización, y las verificaciones técnicas de carga, inferencia y reproducibilidad del producto. La selección no implica superioridad de A22 en Kaggle.
- No se dispone del paquete completo de artefactos originales de entrenamiento de A20, incluidos los checkpoints de su base A16 y del especialista A20. Por ello no se afirma reproducibilidad completa de A20.
- La validación técnica de A22 no equivale a una evaluación meteorológica independiente. En el cierre técnico se localizaron los datos oficiales y se cotejaron las dos auditorías históricas de 792 horas por separado, sin repetir innecesariamente la inferencia. Se conserva `audit_independent: false`. [Evidencia](evidence/A22/closure_historical.json).

El Public Score es una métrica del leaderboard público. No se infiere de él el Private Score ni la posición final del equipo.
