import unittest

from optimize import PIDController, spsa_calibrate


class OptimizeTests(unittest.TestCase):
    def test_pid_converges_toward_setpoint(self):
        pid = PIDController(kp=0.5, ki=0.1, setpoint=4.0,
                            output_min=0.0, output_max=5.0)
        # Plant: measurement tracks output with lag.
        measurement = 0.0
        for _ in range(200):
            out = pid.step(measurement, dt=0.1)
            measurement += (out - measurement) * 0.2
        self.assertAlmostEqual(pid.setpoint - measurement, 0.0, delta=2.0)

    def test_pid_output_clamped(self):
        pid = PIDController(kp=10.0, setpoint=100.0,
                            output_min=0.0, output_max=1.0)
        for _ in range(50):
            out = pid.step(0.0, dt=0.1)
        self.assertLessEqual(out, 1.0)
        self.assertGreaterEqual(out, 0.0)

    def test_spsa_finds_minimum_of_quadratic(self):
        def objective(x):
            return (x[0] - 3.0) ** 2 + (x[1] + 1.0) ** 2

        result = spsa_calibrate(objective, [0.0, 0.0], iterations=400, seed=42)
        self.assertLess(result["f_best"], 1.0)
        self.assertAlmostEqual(result["x_best"][0], 3.0, delta=0.6)
        self.assertAlmostEqual(result["x_best"][1], -1.0, delta=0.6)

    def test_spsa_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            spsa_calibrate(lambda x: 0.0, [], iterations=1)


if __name__ == "__main__":
    unittest.main()
