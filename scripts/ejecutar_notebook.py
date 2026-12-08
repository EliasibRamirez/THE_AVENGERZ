"""Ejecuta las celdas Python del notebook A22 con el intérprete actual, sin Jupyter."""

import json
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[1]
    path = root / "train/THE_AVENGERZ_A22_REPRODUCIBLE_INFERENCE.ipynb"
    notebook = json.loads(path.read_text(encoding="utf-8"))
    namespace = {"__name__": "__main__"}
    for index, cell in enumerate(notebook["cells"]):
        if cell["cell_type"] == "code":
            print(f"Celda {index}", flush=True)
            exec(compile("".join(cell["source"]), f"notebook:cell_{index}", "exec"), namespace)


if __name__ == "__main__":
    main()
