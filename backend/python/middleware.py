"""Authentication middleware helpers for the local HTTP handler."""

from __future__ import annotations

import re
from http.cookies import CookieError, SimpleCookie
from urllib.parse import urlsplit


SESSION_COOKIE_NAME = "hcos_session"
SESSION_TOKEN_PATTERN = re.compile(r"^[A-Za-z0-9_-]{40,64}$")
_AUTHENTICATED_PATHS = ("/api/v1/simulations", "/api/v1/analysis")


class AuthenticationMiddleware:
    """Resolve server-side cookie sessions and guard the simulation application."""

    @staticmethod
    def requires_authentication(method: str, path: str) -> bool:
        if method == "GET" and path in {"/", "/index.html"}:
            return True
        if method in {"GET", "POST"}:
            return any(
                path == prefix or path.startswith(prefix + "/")
                for prefix in _AUTHENTICATED_PATHS
            )
        return False

    @staticmethod
    def session_token(cookie_header: str | None) -> str | None:
        if not cookie_header:
            return None
        cookies = SimpleCookie()
        try:
            cookies.load(cookie_header)
        except CookieError:
            return None
        session_cookie = cookies.get(SESSION_COOKIE_NAME)
        if session_cookie is None or not SESSION_TOKEN_PATTERN.fullmatch(
            session_cookie.value
        ):
            return None
        return session_cookie.value

    @staticmethod
    def same_origin_request(
        *,
        origin: str | None,
        referer: str | None,
        host: str | None,
    ) -> bool:
        request_origin = origin
        if not request_origin and referer:
            parsed_referer = urlsplit(referer)
            if parsed_referer.username or parsed_referer.password:
                return False
            request_origin = f"{parsed_referer.scheme}://{parsed_referer.netloc}"
        if not request_origin or not host:
            return False
        parsed_origin = urlsplit(request_origin)
        return (
            parsed_origin.scheme == "http"
            and parsed_origin.netloc.casefold() == host.casefold()
            and not parsed_origin.username
            and not parsed_origin.password
            and parsed_origin.path in {"", "/"}
            and not parsed_origin.query
            and not parsed_origin.fragment
        )

    @staticmethod
    def session_cookie(token: str, *, secure: bool) -> str:
        cookie = (
            f"{SESSION_COOKIE_NAME}={token}; Path=/; HttpOnly; "
            f"SameSite=Strict; Max-Age=28800"
        )
        return f"{cookie}; Secure" if secure else cookie

    @staticmethod
    def cleared_session_cookie(*, secure: bool) -> str:
        cookie = (
            f"{SESSION_COOKIE_NAME}=; Path=/; HttpOnly; SameSite=Strict; "
            "Max-Age=0; Expires=Thu, 01 Jan 1970 00:00:00 GMT"
        )
        return f"{cookie}; Secure" if secure else cookie
