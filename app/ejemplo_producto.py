"""Compatibilidad del antiguo ejemplo con las utilidades del producto A22.

La interpolación de relleno del starter ya no se usa. El pronóstico operativo
real se ejecuta mediante ``app.pronostico_a22`` y el adaptador A22.
"""

from .producto import a_hora_lima, alerta_heladas, guardar_mapa


def main():
    from .pronostico_a22 import main as ejecutar_pronostico
    ejecutar_pronostico()


if __name__ == "__main__":
    main()
