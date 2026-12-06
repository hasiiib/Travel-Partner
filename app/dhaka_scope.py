"""Versioned Dhaka service-area guard loaded from reviewed boundary data.

The v1 geometry is a bounding envelope from the published Dhaka City Corporation
GIS layer extent, not a legal cadastral polygon. Replace it with authoritative
DNCC+DSCC polygons before public launch.
"""
import json
import math
from pathlib import Path

_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "geo" / "dhaka_service_area.json"
with _DATA_PATH.open(encoding="utf-8") as source:
    _DATA = json.load(source)

BOUNDARY_VERSION = _DATA["version"]
SOUTH = float(_DATA["bounds"]["south"])
WEST = float(_DATA["bounds"]["west"])
NORTH = float(_DATA["bounds"]["north"])
EAST = float(_DATA["bounds"]["east"])

def is_dhaka_point(latitude, longitude):
    try:
        lat, lon = float(latitude), float(longitude)
    except (TypeError, ValueError):
        return False
    return math.isfinite(lat) and math.isfinite(lon) and SOUTH <= lat <= NORTH and WEST <= lon <= EAST
