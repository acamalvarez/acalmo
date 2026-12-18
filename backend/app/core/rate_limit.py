from slowapi import Limiter
from starlette.requests import Request


def get_client_ip(request: Request) -> str:
    """Extract client IP using trusted rightmost X-Forwarded-For hop behind Cloud Run."""
    app = request.scope.get("app")
    state = getattr(app, "state", None)
    trusted_proxy_count = max(int(getattr(state, "trusted_proxy_count", 1)), 0)

    if trusted_proxy_count > 0:
        forwarded_headers = request.headers.getlist("x-forwarded-for")
        if forwarded_headers:
            hops = [ip.strip() for header in forwarded_headers for ip in header.split(",") if ip.strip()]
            if hops:
                index = max(len(hops) - trusted_proxy_count, 0)
                return hops[index]
    if request.client and request.client.host:
        return request.client.host
    return "127.0.0.1"


def get_rate_limit_key(request: Request) -> str:
    """Namespace rate-limit buckets per app instance so multiple apps do not share state."""
    client_ip = get_client_ip(request)
    app = request.scope.get("app")
    state = getattr(app, "state", None)
    namespace = getattr(state, "rate_limit_namespace", None)
    if isinstance(namespace, str) and namespace:
        return f"{namespace}:{client_ip}"
    return client_ip


def is_rate_limit_exempt(request: Request) -> bool:
    """Check per-app rate_limit_enabled flag without mutating the global Limiter singleton."""
    app = request.scope.get("app")
    state = getattr(app, "state", None)
    return not bool(getattr(state, "rate_limit_enabled", True))


limiter = Limiter(key_func=get_rate_limit_key)
