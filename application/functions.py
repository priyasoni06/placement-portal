from functools import wraps
from flask import make_response

def no_cache(view):
    @wraps(view) # Identity Protector
    def no_cache_wrapper(*args, **kwargs): # The Wrapper (Inner Function)
        response = make_response(view(*args, **kwargs)) # converts that return value into a proper Flask Response object
        response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
        return response
    return no_cache_wrapper

