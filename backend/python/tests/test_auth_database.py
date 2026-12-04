import tempfile
import unittest
from pathlib import Path

from auth import AuthService, InvalidCredentials, LoginRateLimited
from database import SQLiteDatabase


def stored_simulation(run_id, seed):
    return {
        "baseline": {
            "run_id": run_id,
            "output_sha256": f"hash-{run_id}",
            "metrics": {
                "average_speed_kmh": 20.0,
                "delay_pcu_hours": 1.0,
                "requested_pcu": 5.0,
                "origin_queue_pcu": 0.0,
                "remaining_system_pcu": 2.0,
            },
        },
        "scenario": {
            "seed": seed,
            "duration_minutes": 5,
            "demand_pcu_per_hour": 100.0,
            "demand_reduction_percent": 0.0,
            "rainfall_intensity_mm_per_hour": 0.0,
            "rainfall_profile": "uniform",
            "couple_flood_to_traffic": False,
            "enable_pumps": False,
            "closed_link_id": None,
        },
        "flood_lite": {"max_depth_m": 0.0},
        "alternative": None,
    }


class AuthDatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "hcos-test.sqlite3"
        self.database = SQLiteDatabase(self.database_path, max_runs=2)
        self.auth = AuthService(self.database)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_registration_password_hash_and_server_side_session(self):
        user = self.auth.register(
            {
                "email": "Researcher@example.test",
                "password": "a-long-test-password",
                "display_name": "Researcher",
            }
        )
        self.assertEqual(user["email"], "researcher@example.test")
        self.assertEqual(user["role"], "viewer")

        with self.database._connection() as connection:
            row = connection.execute(
                "SELECT password_hash FROM users WHERE id = ?", (user["id"],)
            ).fetchone()
        self.assertNotIn("a-long-test-password", row["password_hash"])

        token, authenticated_user = self.auth.login(
            {"email": "RESEARCHER@example.test", "password": "a-long-test-password"},
            "127.0.0.1",
        )
        self.assertEqual(authenticated_user["id"], user["id"])
        self.assertEqual(self.auth.current_user(token), user)

        with self.database._connection() as connection:
            row = connection.execute(
                "SELECT token_hash FROM sessions WHERE user_id = ?", (user["id"],)
            ).fetchone()
        self.assertNotEqual(row["token_hash"], token)

        self.auth.logout(token)
        self.assertIsNone(self.auth.current_user(token))

    def test_duplicate_email_is_case_insensitive_and_password_is_validated(self):
        self.auth.register(
            {"email": "same@example.test", "password": "a-long-test-password"}
        )
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.auth.register(
                {"email": "SAME@example.test", "password": "another-long-password"}
            )
        with self.assertRaisesRegex(ValueError, "12 to 128"):
            self.auth.register({"email": "new@example.test", "password": "short"})

    def test_login_attempts_are_rate_limited_by_ip_and_account(self):
        subjects = ["hashed-ip", "hashed-account"]
        for attempt in range(5):
            retry_after = self.database.reserve_login_attempt(
                subjects,
                now=1000 + attempt,
                window_seconds=900,
                max_failures=5,
            )
            self.assertEqual(retry_after, 0)
        self.assertEqual(
            self.database.login_retry_after(
                subjects,
                now=1005,
                window_seconds=900,
                max_failures=5,
            ),
            895,
        )
        self.assertEqual(
            self.database.reserve_login_attempt(
                subjects,
                now=1005,
                window_seconds=900,
                max_failures=5,
            ),
            895,
        )
        self.database.clear_login_failures(subjects)
        self.assertEqual(
            self.database.login_retry_after(
                subjects,
                now=1005,
                window_seconds=900,
                max_failures=5,
            ),
            0,
        )

    def test_runs_persist_and_are_scoped_to_the_owner(self):
        first_user = self.auth.register(
            {"email": "one@example.test", "password": "a-long-test-password"}
        )
        second_user = self.auth.register(
            {"email": "two@example.test", "password": "another-long-password"}
        )
        first_run = stored_simulation("run-one", 1)
        second_run = stored_simulation("run-two", 2)
        self.database.save(first_run, first_user["id"])
        self.database.save(second_run, first_user["id"])
        self.database.save(stored_simulation("run-three", 3), first_user["id"])

        restarted_database = SQLiteDatabase(self.database_path, max_runs=2)
        self.assertIsNone(restarted_database.get("run-one", first_user["id"]))
        self.assertEqual(
            restarted_database.get("run-two", first_user["id"])["result"], second_run
        )
        self.assertIsNone(restarted_database.get("run-two", second_user["id"]))
        self.assertEqual(restarted_database.count(first_user["id"]), 2)
        self.assertEqual(restarted_database.count(second_user["id"]), 0)
        self.assertEqual(
            {item["run_id"] for item in restarted_database.list_summaries(
                owner_user_id=first_user["id"]
            )},
            {"run-two", "run-three"},
        )

    def test_invalid_login_uses_same_error_for_unknown_account(self):
        payload = {
            "email": "unknown@example.test",
            "password": "wrong-password",
        }
        for _ in range(4):
            with self.assertRaises(InvalidCredentials):
                self.auth.login(payload, "127.0.0.1")
        with self.assertRaises(LoginRateLimited):
            self.auth.login(
                payload,
                "127.0.0.1",
            )


if __name__ == "__main__":
    unittest.main()
