"""Local password authentication and server-side session management."""

from __future__ import annotations

import base64
import hashlib
import hmac
import re
import secrets
import time
import uuid
from datetime import datetime, timezone
from typing import Any

from database import SQLiteDatabase


PASSWORD_HASH_ITERATIONS = 600_000
SESSION_TTL_SECONDS = 8 * 60 * 60
LOGIN_WINDOW_SECONDS = 15 * 60
LOGIN_MAX_FAILURES = 5
_EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
_DUMMY_SALT = bytes(16)
_DUMMY_HASH = hashlib.pbkdf2_hmac(
    "sha256", b"invalid-account-placeholder", _DUMMY_SALT, PASSWORD_HASH_ITERATIONS
)


class AuthValidationError(ValueError):
    """Request fields for registration or login are invalid."""


class InvalidCredentials(Exception):
    """Credentials were rejected without revealing account existence."""


class LoginRateLimited(Exception):
    def __init__(self, retry_after: int) -> None:
        self.retry_after = retry_after
        super().__init__("Too many sign-in attempts. Try again later.")


def _normalize_email(value: str) -> str:
    return value.strip().casefold()


def _validate_email(value: Any) -> str:
    if not isinstance(value, str):
        raise AuthValidationError("email must be a string.")
    email = _normalize_email(value)
    if len(email) > 254 or not _EMAIL_PATTERN.fullmatch(email):
        raise AuthValidationError("email must be a valid address up to 254 characters.")
    return email


def _password_hash(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_HASH_ITERATIONS
    )
    return "$".join(
        (
            "pbkdf2_sha256",
            str(PASSWORD_HASH_ITERATIONS),
            base64.b64encode(salt).decode("ascii"),
            base64.b64encode(digest).decode("ascii"),
        )
    )


def _verify_password(password: str, encoded_hash: str | None) -> bool:
    if encoded_hash is None:
        encoded_hash = "$".join(
            (
                "pbkdf2_sha256",
                str(PASSWORD_HASH_ITERATIONS),
                base64.b64encode(_DUMMY_SALT).decode("ascii"),
                base64.b64encode(_DUMMY_HASH).decode("ascii"),
            )
        )
    try:
        algorithm, raw_iterations, raw_salt, raw_digest = encoded_hash.split("$")
        iterations = int(raw_iterations)
        salt = base64.b64decode(raw_salt, validate=True)
        expected = base64.b64decode(raw_digest, validate=True)
        if (
            algorithm != "pbkdf2_sha256"
            or not 100_000 <= iterations <= 1_000_000
            or len(salt) != 16
            or len(expected) != 32
        ):
            raise ValueError("Invalid password hash.")
    except (ValueError, TypeError):
        hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            _DUMMY_SALT,
            PASSWORD_HASH_ITERATIONS,
        )
        return False
    candidate = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, iterations
    )
    return hmac.compare_digest(candidate, expected)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace(
        "+00:00", "Z"
    )


class AuthService:
    def __init__(self, database: SQLiteDatabase) -> None:
        self._database = database

    def register(self, payload: Any) -> dict[str, Any]:
        if not isinstance(payload, dict):
            raise AuthValidationError("Request body must be a JSON object.")
        unknown = set(payload) - {"email", "password", "display_name"}
        if unknown:
            raise AuthValidationError(
                f"Unknown field(s): {', '.join(sorted(unknown))}."
            )
        email = _validate_email(payload.get("email"))
        password = payload.get("password")
        if not isinstance(password, str) or not 12 <= len(password) <= 128:
            raise AuthValidationError("password must be 12 to 128 characters.")
        display_name = payload.get("display_name", email.partition("@")[0])
        if not isinstance(display_name, str):
            raise AuthValidationError("display_name must be a string.")
        display_name = display_name.strip()
        if not display_name or len(display_name) > 80:
            raise AuthValidationError("display_name must be 1 to 80 characters.")

        return self._database.create_user(
            user_id=uuid.uuid4().hex,
            email=email,
            display_name=display_name,
            password_hash=_password_hash(password),
            created_at_utc=_utc_now(),
        )

    def login(
        self, payload: Any, client_ip: str
    ) -> tuple[str, dict[str, Any]]:
        if not isinstance(payload, dict):
            raise AuthValidationError("Request body must be a JSON object.")
        unknown = set(payload) - {"email", "password"}
        if unknown:
            raise AuthValidationError(
                f"Unknown field(s): {', '.join(sorted(unknown))}."
            )
        raw_email = payload.get("email")
        raw_password = payload.get("password")
        if not isinstance(raw_email, str) or len(raw_email) > 254:
            raise AuthValidationError("email must be a string up to 254 characters.")
        if not isinstance(raw_password, str) or len(raw_password) > 128:
            raise AuthValidationError("password must be a string up to 128 characters.")
        email = _normalize_email(raw_email)
        subject_hashes = [
            hashlib.sha256(f"ip:{client_ip}".encode("utf-8")).hexdigest(),
            hashlib.sha256(f"email:{email}".encode("utf-8")).hexdigest(),
        ]
        now = int(time.time())
        retry_after = self._database.reserve_login_attempt(
            subject_hashes,
            now=now,
            window_seconds=LOGIN_WINDOW_SECONDS,
            max_failures=LOGIN_MAX_FAILURES,
        )
        if retry_after:
            raise LoginRateLimited(retry_after)

        user = self._database.get_user_by_email(email)
        valid_password = _verify_password(
            raw_password,
            user["password_hash"] if user is not None else None,
        )
        if user is None or not user["is_active"] or not valid_password:
            retry_after = self._database.login_retry_after(
                subject_hashes,
                now=now,
                window_seconds=LOGIN_WINDOW_SECONDS,
                max_failures=LOGIN_MAX_FAILURES,
            )
            if retry_after:
                raise LoginRateLimited(retry_after)
            raise InvalidCredentials()

        self._database.clear_login_failures(subject_hashes)
        self._database.update_last_login(user["id"], _utc_now())
        token = secrets.token_urlsafe(32)
        self._database.create_session(
            SQLiteDatabase.token_hash(token),
            user["id"],
            now,
            now + SESSION_TTL_SECONDS,
        )
        return token, {
            "id": user["id"],
            "email": user["email"],
            "display_name": user["display_name"],
            "role": user["role"],
        }

    def current_user(self, token: str | None) -> dict[str, Any] | None:
        if not token:
            return None
        return self._database.get_user_for_session(
            SQLiteDatabase.token_hash(token), int(time.time())
        )

    def logout(self, token: str | None) -> None:
        if token:
            self._database.revoke_session(SQLiteDatabase.token_hash(token))
