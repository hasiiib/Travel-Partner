"""Small bounded, process-local TTL cache for successful mapping responses."""
from collections import OrderedDict
from copy import deepcopy
from functools import wraps
from threading import RLock
from time import monotonic

from flask import current_app

_CACHE = OrderedDict()
_LOCK = RLock()
_MAX_ENTRIES = 2048


def _freeze(value):
    if isinstance(value, dict):
        return tuple(sorted((str(key), _freeze(item)) for key, item in value.items()))
    if isinstance(value, (list, tuple)):
        return tuple(_freeze(item) for item in value)
    if isinstance(value, set):
        return tuple(sorted(_freeze(item) for item in value))
    try:
        hash(value)
        return value
    except TypeError:
        return repr(value)


def ttl_cache(seconds):
    """Cache successful JSON-like results; never cache exceptions or provider failures."""
    def decorate(function):
        @wraps(function)
        def wrapped(*args, **kwargs):
            config = current_app.config
            namespace = (
                config.get("MAP_PROVIDER"),
                config.get("GEOAPIFY_API_KEY"),
                config.get("GEOAPIFY_GEOCODING_BASE_URL"),
                config.get("GEOAPIFY_ROUTING_BASE_URL"),
                config.get("GEOAPIFY_LANGUAGE"),
                config.get("LOCAL_GEOCODING_BASE_URL"),
                config.get("LOCAL_ROUTING_BASE_URL"),
            )
            key = (function.__module__, function.__name__, namespace, _freeze(args), _freeze(kwargs))
            now = monotonic()
            with _LOCK:
                cached = _CACHE.get(key)
                if cached and cached[0] > now:
                    _CACHE.move_to_end(key)
                    return deepcopy(cached[1])
                if cached:
                    _CACHE.pop(key, None)
            result = function(*args, **kwargs)
            with _LOCK:
                _CACHE[key] = (now + seconds, deepcopy(result))
                _CACHE.move_to_end(key)
                while len(_CACHE) > _MAX_ENTRIES:
                    _CACHE.popitem(last=False)
            return result
        return wrapped
    return decorate
