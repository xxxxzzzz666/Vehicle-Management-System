"""Use separate HTTP-only session and CSRF cookies for each Vue tab."""

import re

from django.conf import settings
from django.utils.cache import patch_vary_headers


class TabSessionMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        tab = request.headers.get("X-Vehicle-Tab", "")
        if not request.path_info.startswith("/api/") or not re.fullmatch(r"[0-9a-f]{32}", tab):
            return self.get_response(request)

        names = (settings.SESSION_COOKIE_NAME, settings.CSRF_COOKIE_NAME)
        for name in names:
            request.COOKIES.pop(name, None)
            value = request.COOKIES.get(f"{name}_{tab}")
            if value is not None:
                request.COOKIES[name] = value

        response = self.get_response(request)
        patch_vary_headers(response, ("Cookie", "X-Vehicle-Tab"))
        for name in names:
            cookie = response.cookies.pop(name, None)
            if cookie is None:
                continue
            scoped_name = f"{name}_{tab}"
            response.cookies[scoped_name] = cookie.value
            scoped = response.cookies[scoped_name]
            for attribute, value in cookie.items():
                if value != "":
                    scoped[attribute] = value
            scoped["path"] = "/api/"
            scoped["httponly"] = True
            if name == settings.CSRF_COOKIE_NAME and scoped["max-age"] != 0:
                scoped["max-age"] = 8 * 3600
        return response
