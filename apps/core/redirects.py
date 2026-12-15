from django.http import HttpRequest
from django.utils.http import url_has_allowed_host_and_scheme


def safe_next(request: HttpRequest, fallback: str = "/") -> str:
    """The "next" address a form posted, if it stays on this site; otherwise the fallback.

    Send the result with HttpResponseRedirect, not redirect(): redirect() reads a bare word as a route name.
    """
    nxt = request.POST.get("next", "")
    if url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return nxt
    return fallback
