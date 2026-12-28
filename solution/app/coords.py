"""Coordinate conversion between GCJ-02 (legacy) and WGS-84 (v2).

Implemented from the formula in materials/api-v2-spec.md. Points outside
the China bounding box are returned unchanged.
"""
import math

_A = 6378245.0
_EE = 0.00669342162296594323


def _out_of_china(lat, lng):
    return not (0.8293 < lat < 55.8271 and 72.004 < lng < 137.8347)


def _transform_lat(x, y):
    ret = -100.0 + 2.0 * x + 3.0 * y + 0.2 * y * y + 0.1 * x * y + 0.2 * math.sqrt(abs(x))
    ret += (20.0 * math.sin(6.0 * x * math.pi) + 20.0 * math.sin(2.0 * x * math.pi)) * 2.0 / 3.0
    ret += (20.0 * math.sin(y * math.pi) + 40.0 * math.sin(y / 3.0 * math.pi)) * 2.0 / 3.0
    ret += (160.0 * math.sin(y / 12.0 * math.pi) + 320.0 * math.sin(y * math.pi / 30.0)) * 2.0 / 3.0
    return ret


def _transform_lng(x, y):
    ret = 300.0 + x + 2.0 * y + 0.1 * x * x + 0.1 * x * y + 0.1 * math.sqrt(abs(x))
    ret += (20.0 * math.sin(6.0 * x * math.pi) + 20.0 * math.sin(2.0 * x * math.pi)) * 2.0 / 3.0
    ret += (20.0 * math.sin(x * math.pi) + 40.0 * math.sin(x / 3.0 * math.pi)) * 2.0 / 3.0
    ret += (150.0 * math.sin(x / 12.0 * math.pi) + 300.0 * math.sin(x / 30.0 * math.pi)) * 2.0 / 3.0
    return ret


def wgs84_to_gcj02(lat, lng):
    if _out_of_china(lat, lng):
        return lat, lng
    d_lat = _transform_lat(lng - 105.0, lat - 35.0)
    d_lng = _transform_lng(lng - 105.0, lat - 35.0)
    rad_lat = lat / 180.0 * math.pi
    magic = 1 - _EE * math.sin(rad_lat) ** 2
    sqrt_magic = math.sqrt(magic)
    d_lat = (d_lat * 180.0) / ((_A * (1 - _EE)) / (magic * sqrt_magic) * math.pi)
    d_lng = (d_lng * 180.0) / (_A / sqrt_magic * math.cos(rad_lat) * math.pi)
    return lat + d_lat, lng + d_lng


def gcj02_to_wgs84(gcj_lat, gcj_lng):
    if _out_of_china(gcj_lat, gcj_lng):
        return gcj_lat, gcj_lng
    wgs_lat, wgs_lng = gcj_lat, gcj_lng
    for _ in range(50):
        est_lat, est_lng = wgs84_to_gcj02(wgs_lat, wgs_lng)
        d_lat = gcj_lat - est_lat
        d_lng = gcj_lng - est_lng
        wgs_lat += d_lat
        wgs_lng += d_lng
        if abs(d_lat) < 1e-9 and abs(d_lng) < 1e-9:
            break
    return wgs_lat, wgs_lng
