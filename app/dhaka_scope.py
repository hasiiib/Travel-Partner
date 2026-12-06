"""Versioned Dhaka service-area guard.

The v1 envelope uses the published extent of the Dhaka City Corporation GIS
layer. It is an operational bounding envelope, not a legal cadastral boundary;
replace it with authoritative DNCC+DSCC polygons before public launch.
"""
SOUTH, WEST, NORTH, EAST = 23.6691869360, 90.3289078340, 23.9006933880, 90.5119809920
BOUNDARY_VERSION = "dhaka-city-corporation-envelope-v1"

def is_dhaka_point(latitude, longitude):
    try:
        lat, lon = float(latitude), float(longitude)
    except (TypeError, ValueError):
        return False
    return SOUTH <= lat <= NORTH and WEST <= lon <= EAST
