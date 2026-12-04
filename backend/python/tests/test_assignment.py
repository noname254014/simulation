import unittest

from assignment import assign_static, bpr_time
import invariants


LINKS = {
    "l1": {"free_flow_s": 60.0, "capacity_vph": 1000.0},
    "l2": {"free_flow_s": 120.0, "capacity_vph": 1000.0},
    "l3": {"free_flow_s": 100.0, "capacity_vph": 400.0},
}
DEMANDS = [{"id": "OD1", "demand_vph": 800.0}]
PATHS = [
    {"od": "OD1", "path_index": 0, "links": ["l1", "l2"]},
    {"od": "OD1", "path_index": 1, "links": ["l3"]},
]


class AssignmentTests(unittest.TestCase):
    def test_bpr_time_monotonic(self):
        t0 = bpr_time(60, 1000, 0)
        t1 = bpr_time(60, 1000, 1000)
        self.assertEqual(t0, 60.0)
        self.assertAlmostEqual(t1, 60.0 * 1.15)
        with self.assertRaises(ValueError):
            bpr_time(60, 1000, -1)

    def test_aon_picks_cheapest_path(self):
        # At zero flow path B (l3, t0=100s) beats path A (l1+l2, t0=180s).
        result = assign_static(DEMANDS, PATHS, LINKS, method="aon")
        self.assertEqual(result["link_flows_vph"], {"l3": 800.0})
        self.assertEqual(result["method"], "aon")

    def test_ue_splits_flow_and_converges(self):
        result = assign_static(DEMANDS, PATHS, LINKS, method="ue", iterations=200)
        flows = result["link_flows_vph"]
        # Congestion pushes some demand onto the longer path A.
        self.assertIn("l1", flows)
        self.assertIn("l3", flows)
        self.assertGreater(flows["l1"], 0.0)
        self.assertGreater(flows["l3"], 0.0)
        self.assertLess(result["relative_gap"], 1e-3)
        self.assertTrue(result["converged"])

    def test_so_cost_differs_from_ue(self):
        ue = assign_static(DEMANDS, PATHS, LINKS, method="ue", iterations=200)
        so = assign_static(DEMANDS, PATHS, LINKS, method="so", iterations=200)
        self.assertNotEqual(
            ue["link_flows_vph"], so["link_flows_vph"]
        )

    def test_invalid_method_rejected(self):
        with self.assertRaises(ValueError):
            assign_static(DEMANDS, PATHS, LINKS, method="xxx")

    def test_od_conservation_passes_for_assignment_output(self):
        result = assign_static(DEMANDS, PATHS, LINKS, method="ue", iterations=50)
        inv = invariants.check_od_flow_conservation(
            DEMANDS, result["path_flows_vph"]
        )
        self.assertTrue(inv["ok"])
        self.assertAlmostEqual(
            sum(inv["per_od_assigned_vph"].values()), 800.0, places=3
        )

    def test_od_conservation_catches_missing_flow(self):
        bad = {"OD1:0": 500.0}  # only 500 of 800 assigned
        inv = invariants.check_od_flow_conservation(DEMANDS, bad)
        self.assertFalse(inv["ok"])
        self.assertAlmostEqual(inv["residuals"]["OD1"], 300.0)

    def test_od_conservation_catches_unknown_od(self):
        bad = {"GHOST:0": 100.0}
        inv = invariants.check_od_flow_conservation(DEMANDS, bad)
        self.assertFalse(inv["ok"])
        self.assertEqual(inv["unknown_paths"], ["GHOST:0"])

    def test_wardrop_gap_check(self):
        self.assertTrue(invariants.check_wardrop_gap(1e-4)["ok"])
        self.assertFalse(invariants.check_wardrop_gap(0.5)["ok"])
        self.assertFalse(invariants.check_wardrop_gap(float("nan"))["ok"])

    def test_assignment_output_includes_both_invariants(self):
        import analysis
        out = analysis._analysis_assignment(
            {"demand_pcu_per_hour": 800.0, "closed_link_id": None}, {}
        )
        for method in ("aon", "ue", "so"):
            inv = out["invariants"][method]
            self.assertIn("od_conservation", inv)
            self.assertIn("wardrop_gap", inv)
            self.assertTrue(inv["od_conservation"]["ok"])


if __name__ == "__main__":
    unittest.main()
