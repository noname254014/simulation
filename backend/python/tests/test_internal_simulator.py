from __future__ import annotations

import json
import os
import tempfile
import threading
import unittest
from http.client import HTTPResponse
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from server import create_server


class InternalSimulatorEndpointTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.token = "local-test-token_" + "x" * 26
        self.environment = patch.dict(
            os.environ,
            {
                "HCOS_SIMULATOR_TOKEN": self.token,
                "HCOS_SIMULATOR_ONLY": "true",
            },
        )
        self.environment.start()
        self.server = create_server(
            "127.0.0.1",
            0,
            database_path=Path(self.temp_dir.name) / "internal-test.sqlite3",
        )
        self.thread = threading.Thread(target=self.server.serve_forever)
        self.thread.start()
        host, port = self.server.server_address
        self.base_url = f"http://{host}:{port}"

    def tearDown(self) -> None:
        self.server.shutdown()
        self.thread.join()
        self.server.server_close()
        self.environment.stop()
        self.temp_dir.cleanup()

    def post(
        self, path: str, payload: object, token: str | None
    ) -> tuple[int, dict[str, object]]:
        headers = {"Content-Type": "application/json"}
        if token is not None:
            headers["X-HCOS-Simulator-Token"] = token
        request = Request(
            f"{self.base_url}{path}",
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        try:
            response: HTTPResponse
            with urlopen(request, timeout=5) as response:
                return response.status, json.loads(response.read())
        except HTTPError as error:
            with error:
                return error.code, json.loads(error.read())

    def get(self, path: str, token: str | None) -> tuple[int, dict[str, object]]:
        headers = {}
        if token is not None:
            headers["X-HCOS-Simulator-Token"] = token
        request = Request(f"{self.base_url}{path}", headers=headers)
        try:
            with urlopen(request, timeout=5) as response:
                return response.status, json.loads(response.read())
        except HTTPError as error:
            with error:
                return error.code, json.loads(error.read())

    def test_internal_validation_requires_token_and_returns_normalized_input(self) -> None:
        payload = {
            "seed": 2026,
            "duration_minutes": 5,
            "demand_pcu_per_hour": 1200,
        }
        status, denied = self.post(
            "/internal/v1/simulations/validate", payload, None
        )
        self.assertEqual(status, 403)
        self.assertEqual(denied["code"], "INTERNAL_AUTH_REQUIRED")

        status, normalized = self.post(
            "/internal/v1/simulations/validate", payload, self.token
        )
        self.assertEqual(status, 200)
        self.assertEqual(normalized["seed"], 2026)
        self.assertEqual(normalized["rainfall_profile"], "uniform")

    def test_internal_data_is_authenticated_and_legacy_routes_are_hidden(self) -> None:
        status, health = self.get("/internal/v1/health", self.token)
        self.assertEqual(status, 200)
        self.assertEqual(health["service"], "python-simulator")

        status, denied = self.get("/internal/v1/network", None)
        self.assertEqual(status, 403)
        self.assertEqual(denied["code"], "INTERNAL_AUTH_REQUIRED")

        status, network = self.get("/internal/v1/network", self.token)
        self.assertEqual(status, 200)
        self.assertEqual(network["dataset_id"], "hcos-synthetic-demo-v2")

        status, legacy = self.get("/api/v1/network", self.token)
        self.assertEqual(status, 404)
        self.assertEqual(legacy["detail"], "The requested resource does not exist.")

    def test_internal_validation_returns_contract_errors(self) -> None:
        status, problem = self.post(
            "/internal/v1/simulations/validate",
            {"seed": 2026, "duration_minutes": 2, "demand_pcu_per_hour": 1200},
            self.token,
        )
        self.assertEqual(status, 422)
        self.assertEqual(problem["code"], "INVALID_REQUEST")

    def test_internal_run_includes_top_level_run_identifier(self) -> None:
        status, result = self.post(
            "/internal/v1/simulations/run",
            {
                "seed": 2026,
                "duration_minutes": 5,
                "demand_pcu_per_hour": 1200,
            },
            self.token,
        )
        self.assertEqual(status, 200)
        self.assertEqual(result["run_id"], result["baseline"]["run_id"])
        first_snapshot = result["baseline"]["series"][0]
        self.assertEqual(len(first_snapshot["cell_states"]), 16)
        self.assertAlmostEqual(
            sum(cell["count_pcu"] for cell in first_snapshot["cell_states"]),
            first_snapshot["vehicles_in_network"],
            places=9,
        )
        self.assertEqual(len(result["flood_lite"]["series"][0]["depths_m"]), 3)


if __name__ == "__main__":
    unittest.main()
