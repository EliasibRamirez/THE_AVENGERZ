"""Geometría de presentación para mapas GFS y WRF."""

from dataclasses import dataclass
from functools import lru_cache
from math import cos, radians

import numpy as np


def edges(coordinates):
    axis = np.asarray(coordinates, dtype=float)
    middles = (axis[:-1] + axis[1:]) / 2
    return np.r_[2 * axis[0] - middles[0], middles, 2 * axis[-1] - middles[-1]]


@dataclass(frozen=True)
class Area:
    west: float
    south: float
    east: float
    north: float

    def coordinates(self):
        return [self.west, self.south, self.east, self.north]

    def mask(self, grid):
        latitude = (grid.latitudes >= self.south) & (grid.latitudes <= self.north)
        longitude = (grid.longitudes >= self.west) & (grid.longitudes <= self.east)
        return latitude[:, None] & longitude[None, :]

    def dimensions_km(self):
        middle = (self.south + self.north) / 2
        return (111.195 * cos(radians(middle)) * (self.east - self.west),
                111.195 * (self.north - self.south))


def domain(grid):
    west, east = sorted(edges(grid.longitudes)[[0, -1]])
    south, north = sorted(edges(grid.latitudes)[[0, -1]])
    return Area(west, south, east, north)


def default_area(grid, position):
    lat, lon = position

    def five_cells(axis, center):
        size = min(5, len(axis))
        index = int(np.abs(axis - center).argmin())
        start = int(np.clip(index - size // 2, 0, len(axis) - size))
        return sorted(edges(axis)[[start, start + size]])

    west, east = five_cells(grid.longitudes, lon)
    south, north = five_cells(grid.latitudes, lat)
    return Area(west, south, east, north)


def validate_area(coordinates, limits, minimum_step):
    if not isinstance(coordinates, (list, tuple)) or len(coordinates) != 4:
        raise ValueError("La selección debe contener cuatro límites geográficos.")
    try:
        area = Area(*(float(value) for value in coordinates))
    except (TypeError, ValueError) as exc:
        raise ValueError("La selección contiene coordenadas inválidas.") from exc
    if not np.isfinite(area.coordinates()).all():
        raise ValueError("La selección contiene coordenadas inválidas.")
    if not (limits.west <= area.west < area.east <= limits.east
            and limits.south <= area.south < area.north <= limits.north):
        raise ValueError("El área debe quedar dentro del dominio GFS.")
    longitude_step, latitude_step = minimum_step
    if area.east - area.west + 1e-9 < longitude_step or area.north - area.south + 1e-9 < latitude_step:
        raise ValueError("El área debe tener al menos la anchura y la altura de una celda GFS.")
    return area


@lru_cache(maxsize=4)
def grid_geometry(latitudes, longitudes):
    lat_edges, lon_edges = edges(latitudes), edges(longitudes)
    features = []
    for row in range(len(latitudes)):
        south, north = sorted(lat_edges[row:row + 2])
        for col in range(len(longitudes)):
            west, east = sorted(lon_edges[col:col + 2])
            ring = [[west, south], [east, south], [east, north], [west, north], [west, south]]
            features.append({
                "type": "Feature", "id": f"{row}:{col}",
                "geometry": {"type": "Polygon", "coordinates": [ring]},
            })
    return {"type": "FeatureCollection", "features": features}
