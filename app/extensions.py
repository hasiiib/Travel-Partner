import os

from flask import request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address


def client_ip() -> str:
    """Rate-limit key: the visitor's own IP address.

    Behind a Cloudflare Tunnel every request reaches the app from the tunnel
    container, so the real visitor address is taken from Cloudflare's
    CF-Connecting-IP header. Only trust it when BEHIND_CLOUDFLARE=1, i.e. when
    the app port is not reachable from the internet except through the tunnel.
    """
    if os.getenv("BEHIND_CLOUDFLARE", "0") == "1":
        forwarded = request.headers.get("CF-Connecting-IP", "").strip()
        if forwarded:
            return forwarded
    return get_remote_address()


# Use Redis storage (RATELIMIT_STORAGE_URI) whenever more than one process serves the app.
limiter = Limiter(key_func=client_ip)
