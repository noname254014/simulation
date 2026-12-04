"""Local-only HTTP server for the Hanoi City OS prototype."""

from __future__ import annotations

import json
import hmac
import mimetypes
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

from analysis import run_analysis, validate_analysis_request
from auth import AuthService, AuthValidationError, InvalidCredentials, LoginRateLimited
from contracts import CONTRACT_VERSION, get_contracts_document
from database import SQLiteDatabase
from hydrology import BASIN
import ingest as ingest_mod
from middleware import AuthenticationMiddleware
from simulator import (
    CODE_SHA256,
    DATASET_ID,
    DATASET_SHA256,
    MAX_REQUEST_BYTES,
    NETWORK,
    _LINK_IDS,
    run_scenario,
    validate_request,
)
from store import InMemoryRunStore, compare_stored_runs


ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
CITY_MODEL_PATH = ROOT / "data" / "hanoi-terraprinter.com.stl"
VIEWER_MAP_PATH = ROOT / "data" / "viewer_map.json"
HOST = "127.0.0.1"
PORT = 8000

STATIC_ALLOWLIST = {
    "/": "index.html",
    "/index.html": "index.html",
    "/app.js": "app.js",
    "/styles.css": "styles.css",
    "/login.js": "login.js",
    "/login.css": "login.css",
}


class HanoiCityHTTPServer(ThreadingHTTPServer):
    """Threaded local-only HTTP server holding an in-memory run store."""

    allow_reuse_address = True
    daemon_threads = True

    def __init__(
        self,
        server_address: tuple[str, int],
        run_store: InMemoryRunStore | None = None,
        database_path: str | Path | None = None,
    ) -> None:
        self.database = SQLiteDatabase(database_path)
        self.run_store = run_store or self.database
        self.auth_service = AuthService(self.database)
        self.auth_middleware = AuthenticationMiddleware()
        cookie_secure = os.environ.get("HCOS_COOKIE_SECURE", "false").strip().lower()
        if cookie_secure not in {"true", "false"}:
            raise ValueError("HCOS_COOKIE_SECURE must be 'true' or 'false'.")
        self.cookie_secure = cookie_secure == "true"
        super().__init__(server_address, HanoiCityHandler)


class HanoiCityHandler(BaseHTTPRequestHandler):
    server_version = "HanoiCityOSPrototype/0.2"

    @property
    def _store(self) -> InMemoryRunStore | SQLiteDatabase:
        server = self.server
        if isinstance(server, HanoiCityHTTPServer):
            return server.run_store
        raise RuntimeError("Handler requires HanoiCityHTTPServer.")

    @property
    def _auth(self) -> AuthService:
        server = self.server
        if isinstance(server, HanoiCityHTTPServer):
            return server.auth_service
        raise RuntimeError("Handler requires HanoiCityHTTPServer.")

    @property
    def _auth_middleware(self) -> AuthenticationMiddleware:
        server = self.server
        if isinstance(server, HanoiCityHTTPServer):
            return server.auth_middleware
        raise RuntimeError("Handler requires HanoiCityHTTPServer.")

    @property
    def _cookie_secure(self) -> bool:
        server = self.server
        if isinstance(server, HanoiCityHTTPServer):
            return server.cookie_secure
        raise RuntimeError("Handler requires HanoiCityHTTPServer.")

    def _session_token(self) -> str | None:
        return self._auth_middleware.session_token(self.headers.get("Cookie"))

    def _current_user(self) -> dict[str, Any] | None:
        return self._auth.current_user(self._session_token())

    def do_GET(self) -> None:
        parsed = urlsplit(self.path)
        path = parsed.path

        if path in {
            "/internal/v1/health",
            "/internal/v1/network",
            "/internal/v1/basin",
            "/internal/v1/contracts",
            "/internal/v1/ingests",
        }:
            if not self._internal_access_allowed():
                self._send_problem(
                    403,
                    "Forbidden",
                    "Internal simulator access denied.",
                    code="INTERNAL_AUTH_REQUIRED",
                )
                return
            if path.endswith("/health"):
                result = {
                    "status": "ok",
                    "service": "python-simulator",
                    "contract_version": CONTRACT_VERSION,
                    "dataset_id": DATASET_ID,
                }
            elif path.endswith("/network"):
                result = {
                    **NETWORK,
                    "dataset_id": DATASET_ID,
                    "dataset_sha256": DATASET_SHA256,
                    "viewer_map": json.loads(VIEWER_MAP_PATH.read_text(encoding="utf-8")),
                }
            elif path.endswith("/basin"):
                result = {
                    **BASIN,
                    "dataset_id": DATASET_ID,
                    "dataset_sha256": DATASET_SHA256,
                }
            elif path.endswith("/ingests"):
                result = {"ingests": ingest_mod.list_ingests(), "count": len(ingest_mod.list_ingests())}
            else:
                result = get_contracts_document(_LINK_IDS)
            self._send_json(200, result)
            return

        if os.environ.get("HCOS_SIMULATOR_ONLY", "").strip().lower() == "true":
            self._send_problem(404, "Not Found", "The requested resource does not exist.")
            return

        if path in {"/login", "/login.html"}:
            if self._current_user() is not None:
                self._send_redirect("/")
                return
            self._send_bytes(
                200,
                (STATIC / "login.html").read_bytes(),
                "text/html; charset=utf-8",
            )
            return

        if path == "/api/v1/auth/me":
            user = self._current_user()
            if user is None:
                self._send_problem(
                    401, "Unauthorized", "Please sign in.", code="AUTH_REQUIRED"
                )
                return
            self._send_json(200, {"user": user})
            return

        if self._auth_middleware.requires_authentication("GET", path):
            if self._current_user() is None:
                if path.startswith("/api/"):
                    self._send_problem(
                        401, "Unauthorized", "Please sign in.", code="AUTH_REQUIRED"
                    )
                else:
                    self._send_redirect("/login")
                return

        if path == "/api/v1/health":
            self._send_json(
                200,
                {
                    "status": "ok",
                    "service": "local-prototype",
                    "contract_version": CONTRACT_VERSION,
                    "code_sha256": CODE_SHA256,
                    "dataset_id": DATASET_ID,
                    "dataset_sha256": DATASET_SHA256,
                    "stored_runs": self._store.count(),
                },
            )
            return

        if path == "/api/v1/network":
            self._send_json(
                200,
                {
                    **NETWORK,
                    "dataset_id": DATASET_ID,
                    "dataset_sha256": DATASET_SHA256,
                    "viewer_map": json.loads(VIEWER_MAP_PATH.read_text(encoding="utf-8")),
                },
            )
            return

        if path == "/api/v1/basin":
            self._send_json(
                200,
                {
                    **BASIN,
                    "dataset_id": DATASET_ID,
                    "dataset_sha256": DATASET_SHA256,
                },
            )
            return

        if path == "/api/v1/contracts":
            self._send_json(200, get_contracts_document(_LINK_IDS))
            return

        if path == "/api/v1/assets/hanoi-terrain.stl":
            if not CITY_MODEL_PATH.is_file():
                self._send_problem(404, "Not Found", "The Hanoi terrain model is unavailable.")
                return
            self._send_bytes(
                200,
                CITY_MODEL_PATH.read_bytes(),
                "model/stl",
                cache_control="public, max-age=86400",
            )
            return

        if path == "/api/v1/simulations":
            self._handle_list_simulations(parsed.query)
            return

        if path == "/api/v1/simulations/compare":
            self._handle_compare_simulations(parsed.query)
            return

        if path.startswith("/api/v1/simulations/"):
            run_id = path.removeprefix("/api/v1/simulations/")
            if run_id and "/" not in run_id:
                user = self._current_user()
                if user is None:
                    self._send_problem(
                        401, "Unauthorized", "Please sign in.", code="AUTH_REQUIRED"
                    )
                    return
                record = self._store.get(run_id, user["id"])
                if record is None:
                    self._send_problem(
                        404, "Not Found", f"Simulation run '{run_id}' was not found."
                    )
                    return
                self._send_json(200, record)
                return

        file_name = STATIC_ALLOWLIST.get(path)
        if file_name is None:
            self._send_problem(404, "Not Found", "The requested resource does not exist.")
            return

        file_path = STATIC / file_name
        content_type = mimetypes.guess_type(file_name)[0] or "application/octet-stream"
        self._send_bytes(200, file_path.read_bytes(), content_type)

    def do_POST(self) -> None:
        path = urlsplit(self.path).path

        if path in {
            "/internal/v1/simulations/validate",
            "/internal/v1/simulations/run",
            "/internal/v1/analysis",
            "/internal/v1/ingest",
        }:
            self._handle_internal_simulation(path)
            return

        if os.environ.get("HCOS_SIMULATOR_ONLY", "").strip().lower() == "true":
            self._send_problem(404, "Not Found", "The requested resource does not exist.")
            return

        if not self._auth_middleware.same_origin_request(
            origin=self.headers.get("Origin"),
            referer=self.headers.get("Referer"),
            host=self.headers.get("Host"),
        ):
            self._send_problem(
                403,
                "Forbidden",
                "Request must originate from this application.",
                code="CSRF_ORIGIN",
            )
            return

        if path == "/api/v1/auth/register":
            body_valid, payload = self._read_json_body()
            if not body_valid:
                return
            try:
                user = self._auth.register(payload)
            except AuthValidationError as error:
                self._send_problem(422, "Unprocessable Content", str(error))
                return
            except ValueError as error:
                self._send_problem(409, "Conflict", str(error))
                return
            self._send_json(201, {"user": user})
            return

        if path == "/api/v1/auth/login":
            body_valid, payload = self._read_json_body()
            if not body_valid:
                return
            try:
                token, user = self._auth.login(
                    payload, self.client_address[0]
                )
            except AuthValidationError as error:
                self._send_problem(422, "Unprocessable Content", str(error))
                return
            except InvalidCredentials:
                self._send_problem(
                    401,
                    "Unauthorized",
                    "Email or password is incorrect.",
                    code="AUTH_INVALID_CREDENTIALS",
                )
                return
            except LoginRateLimited as error:
                self._send_problem(
                    429,
                    "Too Many Requests",
                    str(error),
                    code="AUTH_RATE_LIMITED",
                    headers={"Retry-After": str(error.retry_after)},
                )
                return
            self._send_json(
                200,
                {"user": user},
                headers={
                    "Set-Cookie": self._auth_middleware.session_cookie(
                        token, secure=self._cookie_secure
                    )
                },
            )
            return

        if path == "/api/v1/auth/logout":
            user = self._current_user()
            if user is None:
                self._send_problem(
                    401, "Unauthorized", "Please sign in.", code="AUTH_REQUIRED"
                )
                return
            self._auth.logout(self._session_token())
            self._send_bytes(
                204,
                b"",
                "application/json; charset=utf-8",
                headers={
                    "Set-Cookie": self._auth_middleware.cleared_session_cookie(
                        secure=self._cookie_secure
                    )
                },
            )
            return

        if self._auth_middleware.requires_authentication("POST", path):
            if self._current_user() is None:
                self._send_problem(
                    401, "Unauthorized", "Please sign in.", code="AUTH_REQUIRED"
                )
                return

        if path == "/api/v1/simulations/validate":
            body_valid, payload = self._read_json_body()
            if not body_valid:
                return
            try:
                normalized = validate_request(payload)
            except ValueError as error:
                self._send_problem(422, "Unprocessable Content", str(error))
                return
            self._send_json(
                200,
                {
                    "valid": True,
                    "contract_version": CONTRACT_VERSION,
                    "normalized": normalized,
                },
            )
            return

        if path == "/api/v1/simulations":
            body_valid, payload = self._read_json_body()
            if not body_valid:
                return
            try:
                result = run_scenario(payload)
            except ValueError as error:
                self._send_problem(422, "Unprocessable Content", str(error))
                return
            except RuntimeError as error:
                print(f"Simulation execution failed: {error}")
                self._send_problem(
                    500,
                    "Internal error",
                    "Internal error.",
                    type_uri="urn:hcos:error:internal",
                    code="INTERNAL",
                )
                return
            user = self._current_user()
            if user is None:
                self._send_problem(
                    401, "Unauthorized", "Please sign in.", code="AUTH_REQUIRED"
                )
                return
            self._store.save(result, user["id"])
            self._send_json(200, result)
            return

        if path == "/api/v1/analysis":
            body_valid, payload = self._read_json_body()
            if not body_valid:
                return
            try:
                result = run_analysis(payload)
            except ValueError as error:
                self._send_problem(422, "Unprocessable Content", str(error))
                return
            except RuntimeError as error:
                print(f"Analysis execution failed: {error}")
                self._send_problem(
                    500,
                    "Internal error",
                    "Internal error.",
                    type_uri="urn:hcos:error:internal",
                    code="INTERNAL",
                )
                return
            self._send_json(200, result)
            return

        if path.startswith("/api/v1/simulations/") and path.endswith("/replay"):
            run_id = path.removeprefix("/api/v1/simulations/").removesuffix("/replay")
            if run_id and "/" not in run_id:
                self._handle_replay_simulation(run_id)
                return

        self._send_problem(404, "Not Found", "The requested resource does not exist.")

    def _handle_internal_simulation(self, path: str) -> None:
        if not self._internal_access_allowed():
            self._send_problem(
                403,
                "Forbidden",
                "Internal simulator access denied.",
                code="INTERNAL_AUTH_REQUIRED",
            )
            return

        body_valid, payload = self._read_json_body()
        if not body_valid:
            return
        try:
            if path == "/internal/v1/ingest":
                record = ingest_mod.ingest_csv(
                    kind=payload.get("kind"),
                    filename=payload.get("filename"),
                    content=payload.get("content"),
                    note=payload.get("note"),
                )
                ingest_mod.save_ingest(record)
                result = {"ingest": record, "stored": True}
            elif path == "/internal/v1/analysis":
                result = run_analysis(payload)
            elif path.endswith("/validate"):
                result = validate_request(payload)
            else:
                result = run_scenario(payload)
                result["run_id"] = result["baseline"]["run_id"]
        except ValueError as error:
            self._send_problem(
                422,
                "Unprocessable Content",
                str(error),
                code="INVALID_REQUEST",
            )
            return
        except RuntimeError as error:
            print(f"Internal simulation execution failed: {error}")
            self._send_problem(
                500,
                "Internal error",
                "Internal error.",
                type_uri="urn:hcos:error:internal",
                code="INTERNAL",
            )
            return
        self._send_json(200, result)

    def _internal_access_allowed(self) -> bool:
        expected_token = os.environ.get("HCOS_SIMULATOR_TOKEN", "")
        supplied_token = self.headers.get("X-HCOS-Simulator-Token", "")
        return (
            self.client_address[0] in {"127.0.0.1", "::1"}
            and bool(expected_token)
            and len(supplied_token) == 43
            and supplied_token.isascii()
            and all(
                char
                in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
                for char in supplied_token
            )
            and hmac.compare_digest(supplied_token, expected_token)
        )

    def _handle_list_simulations(self, query: str) -> None:
        user = self._current_user()
        if user is None:
            self._send_problem(
                401, "Unauthorized", "Please sign in.", code="AUTH_REQUIRED"
            )
            return
        params = parse_qs(query, keep_blank_values=True)
        limit_values = params.get("limit")
        limit = 20
        if limit_values is not None:
            try:
                limit = int(limit_values[0])
            except ValueError:
                self._send_problem(400, "Bad Request", "limit must be a positive integer.")
                return
            if limit <= 0:
                self._send_problem(400, "Bad Request", "limit must be a positive integer.")
                return
        self._send_json(
            200,
            {
                "runs": self._store.list_summaries(
                    limit=limit, owner_user_id=user["id"]
                ),
                "total_stored": self._store.count(user["id"]),
            },
        )

    def _handle_compare_simulations(self, query: str) -> None:
        user = self._current_user()
        if user is None:
            self._send_problem(
                401, "Unauthorized", "Please sign in.", code="AUTH_REQUIRED"
            )
            return
        params = parse_qs(query, keep_blank_values=False)
        base_id = params.get("base", [None])[0]
        alt_id = params.get("alt", [None])[0]
        if not base_id or not alt_id:
            self._send_problem(
                400,
                "Bad Request",
                "Both 'base' and 'alt' query parameters are required.",
            )
            return
        base_record = self._store.get(base_id, user["id"])
        if base_record is None:
            self._send_problem(
                404, "Not Found", f"Baseline run '{base_id}' was not found."
            )
            return
        alt_record = self._store.get(alt_id, user["id"])
        if alt_record is None:
            self._send_problem(
                404, "Not Found", f"Comparison run '{alt_id}' was not found."
            )
            return
        self._send_json(200, compare_stored_runs(base_record, alt_record))

    def _handle_replay_simulation(self, run_id: str) -> None:
        user = self._current_user()
        if user is None:
            self._send_problem(
                401, "Unauthorized", "Please sign in.", code="AUTH_REQUIRED"
            )
            return
        record = self._store.get(run_id, user["id"])
        if record is None:
            self._send_problem(
                404, "Not Found", f"Simulation run '{run_id}' was not found."
            )
            return
        stored_result = record["result"]
        stored_scenario = stored_result["scenario"]
        replayed = run_scenario(stored_scenario)
        original_hash = stored_result["baseline"]["output_sha256"]
        replayed_hash = replayed["baseline"]["output_sha256"]
        self._send_json(
            200,
            {
                "run_id": run_id,
                "replay_match": original_hash == replayed_hash,
                "original_output_sha256": original_hash,
                "replayed_output_sha256": replayed_hash,
                "result": replayed,
            },
        )

    def _read_json_body(self) -> tuple[bool, Any]:
        content_type = self.headers.get("Content-Type")
        if content_type is not None:
            media_type = content_type.split(";", 1)[0].strip().lower()
            if media_type and media_type != "application/json":
                self._send_problem(
                    415,
                    "Unsupported Media Type",
                    "Content-Type must be application/json.",
                )
                return False, None

        content_length = self.headers.get("Content-Length")
        if content_length is None:
            self._send_problem(411, "Length Required", "Content-Length is required.")
            return False, None
        try:
            body_length = int(content_length)
        except ValueError:
            self._send_problem(400, "Bad Request", "Content-Length must be an integer.")
            return False, None
        if body_length < 0 or body_length > MAX_REQUEST_BYTES:
            self._send_problem(
                413, "Content Too Large", "Request body exceeds 64 KiB."
            )
            return False, None

        raw_body = self.rfile.read(body_length)
        if len(raw_body) != body_length:
            self._send_problem(400, "Bad Request", "Incomplete request body.")
            return False, None
        try:
            return True, json.loads(raw_body)
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._send_problem(
                400, "Bad Request", "Request body must contain valid JSON."
            )
            return False, None

    def log_message(self, format: str, *args: object) -> None:
        print(
            f"[{self.log_date_time_string()}] {self.address_string()} {format % args}"
        )

    def _send_problem(
        self,
        status: int,
        title: str,
        detail: str,
        *,
        type_uri: str = "about:blank",
        code: str | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        problem = {
            "type": type_uri,
            "title": title,
            "status": status,
            "detail": detail,
        }
        if code is not None:
            problem["code"] = code
        self._send_json(
            status,
            problem,
            "application/problem+json; charset=utf-8",
            headers=headers,
        )

    def _send_redirect(self, location: str) -> None:
        self._send_bytes(
            303,
            b"",
            "text/plain; charset=utf-8",
            headers={"Location": location},
        )

    def _send_json(
        self,
        status: int,
        payload: object,
        content_type: str = "application/json; charset=utf-8",
        headers: dict[str, str] | None = None,
    ) -> None:
        body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode(
            "utf-8"
        )
        self._send_bytes(status, body, content_type, headers=headers)

    def _send_bytes(
        self,
        status: int,
        body: bytes,
        content_type: str,
        cache_control: str = "no-store",
        headers: dict[str, str] | None = None,
    ) -> None:
        try:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", cache_control)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; connect-src 'self'; img-src 'self' data:; "
                "style-src 'self'; script-src 'self'; base-uri 'none'; frame-ancestors 'none'",
            )
            for name, value in (headers or {}).items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass


def create_server(
    host: str = HOST,
    port: int = PORT,
    run_store: InMemoryRunStore | None = None,
    database_path: str | Path | None = None,
) -> HanoiCityHTTPServer:
    """Create a configured local-only HTTP server instance."""
    return HanoiCityHTTPServer(
        (host, port), run_store=run_store, database_path=database_path
    )


def main() -> None:
    host = os.environ.get("HCOS_SIMULATOR_HOST", HOST)
    port = int(os.environ.get("HCOS_SIMULATOR_PORT", str(PORT)))
    server = create_server(host, port)
    print(f"Hanoi City OS simulator running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping local server.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
