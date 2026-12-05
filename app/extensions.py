from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

# The default memory:// backend is appropriate only for this single-process local demo.
limiter = Limiter(key_func=get_remote_address)
