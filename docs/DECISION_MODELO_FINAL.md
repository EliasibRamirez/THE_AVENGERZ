# Decisión del modelo final

**A22 Final Refit es el modelo definitivo y el único predictor utilizado por el dashboard y el producto THE AVENGERZ.** A20 y A22 son las dos submissions finales seleccionadas en la competencia según [la evidencia de Kaggle](RESULTADOS_KAGGLE.md); esa selección de submissions no convierte A20 en un predictor integrado.

| Modelo | Public Score | Papel |
|---|---:|---|
| A17 | 0.51651 | Mejor resultado histórico registrado; exclusivamente referencia histórica, no integrado |
| A20 | 0.51643 | Referencia comparativa no integrada; submission `submission_A20.csv` |
| A22 Final Refit | 0.51298 | Modelo definitivo integrado; submission `submission_A22_FINAL.csv` |
| A23 Plain | 0.51453 | Experimento no integrado |
| A23 TerrainFiLM | 0.51405 | Experimento no integrado |

A17 y A20 tienen Public Scores superiores a A22. A20 supera a A22 por 0.00345; A17 conserva el mejor resultado histórico registrado. La decisión de integrar A22 no se presenta como superioridad en el leaderboard.

La selección de A22 considera conjuntamente:

- Integración efectiva con el contrato, el dashboard y el recorrido GFS → A22 → WRF.
- Arquitectura e implementación disponibles: Core/Wind, GeoUNet/GeoFNO, preprocesamiento y mezclas congeladas.
- Disponibilidad de los 20 checkpoints originales, normalización, configuración y manifiesto.
- Validación técnica ejecutada: carga estricta, inferencia real con GFS archivado, comprobaciones numéricas y pruebas del producto.
- Reproducibilidad de la inferencia desde los pesos conservados, diferenciando ejecución offline y reproducción histórica.

No se dispone del paquete completo de artefactos originales de entrenamiento de A20, incluidos los checkpoints A16+A20. Su resultado de Kaggle se conserva como evidencia comparativa, pero no se afirma reproducibilidad completa ni se integra al dashboard. A17 permanece exclusivamente como referencia histórica. Las submissions A17, A20 y A23 no están presentes como CSV locales en esta entrega; sus resultados están documentados mediante la captura.

La evidencia actual distingue inferencia archivada, consulta GFS nueva en instalación limpia, paridad de la optimización y auditoría histórica. Se verificaron las dos auditorías existentes de 792 horas contra los datos oficiales y la referencia original, sin repetir innecesariamente la inferencia. No se realizó evaluación meteorológica independiente. Se conserva `audit_independent: false`. [Cierre histórico](evidence/A22/closure_historical.json).

Los CSV de submissions y las predicciones privadas de test se excluyen de GitHub. El paquete público `A22_INFERENCE.zip` contiene exclusivamente los artefactos necesarios para la inferencia.

[Verificaciones y límites](QA_REGRESION.md).
