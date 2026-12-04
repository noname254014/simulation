import json
import threading
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from unittest.mock import patch
from uuid import uuid4

from server import create_server


class ServerIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.database_dir = TemporaryDirectory()
        database_path = Path(cls.database_dir.name) / "server-test.sqlite3"
        cls.server = create_server("127.0.0.1", 0, database_path=database_path)
        cls.port = cls.server.server_address[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        cls.database_dir.cleanup()

    def setUp(self):
        self.session_cookie = None
        email = f"tester-{uuid4().hex}@example.test"
        password = "test-password-long-enough"
        status, _, _ = self._request(
            "POST",
            "/api/v1/auth/register",
            {
                "email": email,
                "password": password,
                "display_name": "Test user",
            },
        )
        self.assertEqual(status, 201)
        status, _, _ = self._request(
            "POST",
            "/api/v1/auth/login",
            {"email": email, "password": password},
        )
        self.assertEqual(status, 200)
        self.session_cookie = self._cookie_from_response()

    def _cookie_from_response(self):
        set_cookie = self.last_response_headers.get("Set-Cookie", "")
        self.assertIn("HttpOnly", set_cookie)
        return set_cookie.split(";", 1)[0]

    def _request(
        self,
        method: str,
        path: str,
        body: object = None,
        headers: dict[str, str] | None = None,
        raw_body: bytes | None = None,
    ):
        data = raw_body if raw_body is not None else (
            None if body is None else json.dumps(body).encode("utf-8")
        )
        req_headers = dict(headers or {})
        if method.upper() == "POST":
            req_headers.setdefault("Origin", self.base_url)
        if self.session_cookie and "Cookie" not in req_headers:
            req_headers["Cookie"] = self.session_cookie
        if data is not None and "Content-Type" not in req_headers:
            req_headers["Content-Type"] = "application/json"
        req = Request(
            f"{self.base_url}{path}",
            data=data,
            headers=req_headers,
            method=method,
        )
        try:
            with urlopen(req, timeout=5) as resp:
                raw = resp.read()
                self.last_response_headers = resp.headers
                content_type = resp.headers.get("Content-Type", "")
                parsed = (
                    json.loads(raw)
                    if raw and "json" in content_type
                    else raw.decode("utf-8")
                )
                return resp.status, content_type, parsed
        except HTTPError as err:
            try:
                raw = err.read()
                self.last_response_headers = err.headers
                content_type = err.headers.get("Content-Type", "")
                parsed = (
                    json.loads(raw)
                    if raw and "json" in content_type
                    else raw.decode("utf-8")
                )
                return err.code, content_type, parsed
            finally:
                err.close()

    def test_health_metadata_contracts_and_homepage(self):
        status, _, health = self._request("GET", "/api/v1/health")
        self.assertEqual(status, 200)
        self.assertEqual(health["status"], "ok")
        self.assertIn("code_sha256", health)
        self.assertIn("dataset_sha256", health)

        status, _, net = self._request("GET", "/api/v1/network")
        self.assertEqual(status, 200)
        self.assertEqual(len(net["links"]), 4)

        status, _, basin = self._request("GET", "/api/v1/basin")
        self.assertEqual(status, 200)
        self.assertEqual(len(basin["cells"]), 3)

        status, _, contracts = self._request("GET", "/api/v1/contracts")
        self.assertEqual(status, 200)
        self.assertIn("ScenarioRequest", contracts["schemas"])
        self.assertIn(
            "origin_queue_pcu",
            contracts["schemas"]["TrafficMetrics"]["properties"],
        )
        self.assertIn("code", contracts["schemas"]["ProblemDetails"]["properties"])

        status, ctype, html = self._request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", ctype)
        self.assertIn("Hanoi City OS", html)
        self.assertIn('id="sign-out"', html)
        status, _, login_html = self._request(
            "GET", "/login", headers={"Cookie": ""}
        )
        self.assertEqual(status, 200)
        self.assertIn("Tạo tài khoản", login_html)

    def test_validate_run_store_replay_and_compare_flow(self):
        base_payload = {
            "seed": 2026,
            "duration_minutes": 15,
            "demand_pcu_per_hour": 2400,
            "closed_link_id": None,
            "demand_reduction_percent": 15,
            "rainfall_intensity_mm_per_hour": 60,
            "curve_number": 90,
        }
        status, _, val_res = self._request("POST", "/api/v1/simulations/validate", base_payload)
        self.assertEqual(status, 200)
        self.assertTrue(val_res["valid"])

        status, _, sim1 = self._request("POST", "/api/v1/simulations", base_payload)
        self.assertEqual(status, 200)
        run1_id = sim1["baseline"]["run_id"]
        self.assertTrue(sim1["baseline"]["invariants"]["all_passed"])
        metrics = sim1["baseline"]["metrics"]
        self.assertAlmostEqual(
            metrics["requested_pcu"],
            metrics["exited_pcu"] + metrics["remaining_system_pcu"],
            places=8,
        )

        # Stored run lookup & replay verification
        status, _, listed = self._request("GET", "/api/v1/simulations?limit=5")
        self.assertEqual(status, 200)
        self.assertGreaterEqual(listed["total_stored"], 1)
        self.assertTrue(any(item["run_id"] == run1_id for item in listed["runs"]))
        run_summary = next(item for item in listed["runs"] if item["run_id"] == run1_id)
        self.assertIn("origin_queue_pcu", run_summary)

        status, _, fetched = self._request("GET", f"/api/v1/simulations/{run1_id}")
        self.assertEqual(status, 200)
        self.assertEqual(fetched["run_id"], run1_id)

        status, _, replay = self._request("POST", f"/api/v1/simulations/{run1_id}/replay", {})
        self.assertEqual(status, 200)
        self.assertTrue(replay["replay_match"])

        # Coupled flood-to-traffic run + compare endpoint
        coupled_payload = {
            **base_payload,
            "rainfall_intensity_mm_per_hour": 250,
            "couple_flood_to_traffic": True,
        }
        status, _, sim2 = self._request("POST", "/api/v1/simulations", coupled_payload)
        self.assertEqual(status, 200)
        run2_id = sim2["baseline"]["run_id"]
        self.assertIn("impact", sim2)
        self.assertEqual(sim2["impact"]["validity"]["status"], "unverified_placeholder")

        status, _, cmp_res = self._request(
            "GET", f"/api/v1/simulations/compare?base={run1_id}&alt={run2_id}"
        )
        self.assertEqual(status, 200)
        self.assertTrue(cmp_res["provenance_compatible"])
        self.assertIn("origin_queue_wait_pcu_hours", cmp_res["traffic_deltas"])
        self.assertLess(
            cmp_res["traffic_deltas"]["average_speed_kmh"]["delta"], 0.0
        )

    def test_problem_json_error_responses(self):
        status, ctype, problem = self._request(
            "POST",
            "/api/v1/simulations",
            {"seed": 1, "duration_minutes": 30, "demand_pcu_per_hour": 1000, "curve_number": 105},
        )
        self.assertEqual(status, 422)
        self.assertIn("application/problem+json", ctype)
        self.assertIn("curve_number", problem["detail"])

        status, ctype, problem = self._request(
            "POST",
            "/api/v1/simulations",
            {"seed": 1},
            headers={"Content-Type": "text/plain"},
        )
        self.assertEqual(status, 415)
        self.assertIn("application/problem+json", ctype)

        status, ctype, _ = self._request("GET", "/api/v1/simulations/nonexistent-run-id")
        self.assertEqual(status, 404)
        self.assertIn("application/problem+json", ctype)

        status, _, _ = self._request("GET", "/api/v1/simulations/compare?base=only-one")
        self.assertEqual(status, 400)

    def test_registration_login_me_and_logout_use_http_only_session(self):
        email = f"new-{uuid4().hex}@example.test"
        password = "another-long-password"
        status, _, registered = self._request(
            "POST",
            "/api/v1/auth/register",
            {"email": email, "password": password},
        )
        self.assertEqual(status, 201)
        self.assertNotIn("password_hash", registered["user"])

        status, ctype, problem = self._request(
            "POST",
            "/api/v1/auth/login",
            {"email": email, "password": "incorrect-password"},
        )
        self.assertEqual(status, 401)
        self.assertIn("application/problem+json", ctype)
        self.assertEqual(problem["code"], "AUTH_INVALID_CREDENTIALS")

        status, _, logged_in = self._request(
            "POST",
            "/api/v1/auth/login",
            {"email": email, "password": password},
        )
        self.assertEqual(status, 200)
        self.assertEqual(logged_in["user"]["email"], email)
        new_cookie = self._cookie_from_response()
        self.assertIn("SameSite=Strict", self.last_response_headers["Set-Cookie"])

        status, _, current = self._request(
            "GET", "/api/v1/auth/me", headers={"Cookie": new_cookie}
        )
        self.assertEqual(status, 200)
        self.assertEqual(current["user"]["email"], email)

        status, _, _ = self._request(
            "POST", "/api/v1/auth/logout", {}, headers={"Cookie": new_cookie}
        )
        self.assertEqual(status, 204)
        self.assertIn("Max-Age=0", self.last_response_headers["Set-Cookie"])
        status, _, _ = self._request(
            "GET", "/api/v1/auth/me", headers={"Cookie": new_cookie}
        )
        self.assertEqual(status, 401)

    def test_middleware_requires_session_and_rejects_cross_origin_posts(self):
        status, ctype, problem = self._request(
            "GET", "/api/v1/simulations", headers={"Cookie": ""}
        )
        self.assertEqual(status, 401)
        self.assertIn("application/problem+json", ctype)
        self.assertEqual(problem["code"], "AUTH_REQUIRED")

        status, _, login_page = self._request(
            "GET", "/", headers={"Cookie": ""}
        )
        self.assertEqual(status, 200)
        self.assertIn("Đăng nhập", login_page)

        status, _, problem = self._request(
            "POST",
            "/api/v1/simulations/validate",
            {},
            headers={
                "Cookie": self.session_cookie,
                "Origin": "http://attacker.example",
            },
        )
        self.assertEqual(status, 403)
        self.assertEqual(problem["code"], "CSRF_ORIGIN")

    def test_simulation_runs_are_persisted_and_private_per_user(self):
        payload = {
            "seed": 2026,
            "duration_minutes": 5,
            "demand_pcu_per_hour": 2400,
            "closed_link_id": None,
            "demand_reduction_percent": 0,
            "rainfall_intensity_mm_per_hour": 0,
        }
        status, _, result = self._request("POST", "/api/v1/simulations", payload)
        self.assertEqual(status, 200)
        run_id = result["baseline"]["run_id"]

        other_email = f"other-{uuid4().hex}@example.test"
        self.assertEqual(
            self._request(
                "POST",
                "/api/v1/auth/register",
                {"email": other_email, "password": "other-long-password"},
            )[0],
            201,
        )
        self.assertEqual(
            self._request(
                "POST",
                "/api/v1/auth/login",
                {"email": other_email, "password": "other-long-password"},
            )[0],
            200,
        )
        other_cookie = self._cookie_from_response()
        status, _, listed = self._request(
            "GET", "/api/v1/simulations", headers={"Cookie": other_cookie}
        )
        self.assertEqual(status, 200)
        self.assertEqual(listed["total_stored"], 0)
        status, _, _ = self._request(
            "GET",
            f"/api/v1/simulations/{run_id}",
            headers={"Cookie": other_cookie},
        )
        self.assertEqual(status, 404)

    def test_json_null_body_returns_validation_problem(self):
        for path in ("/api/v1/simulations/validate", "/api/v1/simulations"):
            with self.subTest(path=path):
                status, content_type, problem = self._request(
                    "POST", path, raw_body=b"null"
                )
                self.assertEqual(status, 422)
                self.assertIn("application/problem+json", content_type)
                self.assertIn("JSON object", problem["detail"])

    def test_simulation_runtime_failure_returns_sanitized_problem(self):
        payload = {
            "seed": 1,
            "duration_minutes": 15,
            "demand_pcu_per_hour": 1000,
        }
        with patch(
            "server.run_scenario",
            side_effect=RuntimeError("solver detail must stay in server logs"),
        ):
            status, content_type, problem = self._request(
                "POST", "/api/v1/simulations", payload
            )

        self.assertEqual(status, 500)
        self.assertIn("application/problem+json", content_type)
        self.assertEqual(problem["type"], "urn:hcos:error:internal")
        self.assertEqual(problem["code"], "INTERNAL")
        self.assertEqual(problem["detail"], "Internal error.")
        self.assertNotIn("solver detail", json.dumps(problem))

    def test_hanoi_terrain_asset_is_served_from_data(self):
        model_bytes = b"solid hanoi-terrain\nendsolid hanoi-terrain\n"
        with TemporaryDirectory() as temp_dir:
            model_path = Path(temp_dir) / "hanoi.stl"
            model_path.write_bytes(model_bytes)
            with patch("server.CITY_MODEL_PATH", model_path):
                status, content_type, body = self._request(
                    "GET", "/api/v1/assets/hanoi-terrain.stl"
                )

        self.assertEqual(status, 200)
        self.assertEqual(content_type, "model/stl")
        self.assertEqual(body.encode("utf-8"), model_bytes)


if __name__ == "__main__":
    unittest.main()
