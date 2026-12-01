"""The way from ashore to the ship: the shortest line over the globe (a great circle), as planes fly it,
and how long it is. Points are (lon, lat) in degrees."""
import math

EARTH_RADIUS_KM = 6371.0


def _vector(point: tuple[float, float]) -> tuple[float, float, float]:
    lon, lat = math.radians(point[0]), math.radians(point[1])
    return (math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat))


def _angle(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    return math.acos(max(-1.0, min(1.0, dot)))


def distance_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    return _angle(_vector(a), _vector(b)) * EARTH_RADIUS_KM


def great_circle(a: tuple[float, float], b: tuple[float, float], steps: int = 96) -> list[tuple[float, float]]:
    """`steps` + 1 points from a to b. Longitudes run on past 180 instead of jumping to -180."""
    va, vb = _vector(a), _vector(b)
    angle = _angle(va, vb)
    if angle == 0:
        return [a, b]
    points = []
    for i in range(steps + 1):
        t = i / steps
        wa, wb = math.sin((1 - t) * angle), math.sin(t * angle)
        x, y, z = (wa * p + wb * q for p, q in zip(va, vb))
        lon = math.degrees(math.atan2(y, x))
        lat = math.degrees(math.atan2(z, math.hypot(x, y)))
        if points:
            while lon - points[-1][0] > 180:
                lon -= 360
            while lon - points[-1][0] < -180:
                lon += 360
        points.append((lon, lat))
    return points
