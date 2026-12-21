import unittest

from simulator import (
    DATASET_SHA256,
    _LINK_IDS,
    _node_flows,
    _run_once,
    _simulate_ctm,
    run_scenario,
    validate_request,
)


def scenario(**overrides):
    request = {
        "seed": 2026,
        "duration_minutes": 30,
        "demand_pcu_per_hour": 3600,
        "closed_link_id": None,
        "demand_reduction_percent": 15,
    }
    request.update(overrides)
    return request


def triangular_test_cells(count, cell_length_m, step_seconds):
    free_speed = 13.9
    capacity_per_lane = 1800.0
    jam_density = 150 / 1000
    critical_density = (capacity_per_lane / 3600) / free_speed
    backward_wave_speed = (
        (capacity_per_lane / 3600) / (jam_density - critical_density)
    )
    return [
        {
            "lambda": free_speed * step_seconds / cell_length_m,
            "omega": backward_wave_speed * step_seconds / cell_length_m,
            "capacity_per_step": capacity_per_lane * step_seconds / 3600,
            "storage": jam_density * cell_length_m,
            "capacity_factor": 1.0,
        }
        for _ in range(count)
    ]


class SimulationTests(unittest.TestCase):
    def test_same_version_triple_replays_bit_for_bit(self):
        first = run_scenario(scenario())
        second = run_scenario(scenario())

        self.assertEqual(first["baseline"]["run_id"], second["baseline"]["run_id"])
        self.assertEqual(
            first["baseline"]["output_sha256"],
            second["baseline"]["output_sha256"],
        )
        self.assertEqual(first["baseline"], second["baseline"])
        self.assertEqual(first["baseline"]["manifest"]["dataset_sha256"], DATASET_SHA256)

    def test_minute_snapshots_preserve_reconciled_ctm_cell_states(self):
        baseline = run_scenario(scenario(duration_minutes=5))["baseline"]
        self.assertEqual(len(baseline["series"]), 5)
        for point in baseline["series"]:
            cells = point["cell_states"]
            self.assertEqual(len(cells), 16)
            self.assertEqual(len({cell["id"] for cell in cells}), 16)
            self.assertAlmostEqual(
                sum(cell["count_pcu"] for cell in cells),
                point["vehicles_in_network"],
                places=10,
            )
            for cell in cells:
                self.assertIn(cell["link_id"], _LINK_IDS)
                self.assertGreaterEqual(cell["count_pcu"], 0.0)
                self.assertGreaterEqual(cell["density_pcu_per_km_per_lane"], 0.0)
                self.assertGreaterEqual(cell["speed_kmh"], 0.0)
                self.assertGreaterEqual(cell["occupancy_ratio"], 0.0)
                self.assertLessEqual(cell["occupancy_ratio"], 1.0 + 1e-10)
                self.assertGreater(cell["length_m"], 0.0)

    def test_seed_is_part_of_the_reproducible_run(self):
        first = run_scenario(scenario(seed=2026))["baseline"]
        second = run_scenario(scenario(seed=2027))["baseline"]

        self.assertNotEqual(first["run_id"], second["run_id"])
        self.assertNotEqual(first["output_sha256"], second["output_sha256"])

    def test_corridor_conserves_vehicles_and_respects_storage(self):
        result = run_scenario(scenario(demand_reduction_percent=0))["baseline"]
        metrics = result["metrics"]

        self.assertLessEqual(abs(metrics["mass_balance_error_pcu"]), 1e-8)
        self.assertAlmostEqual(
            metrics["entered_pcu"],
            metrics["exited_pcu"] + metrics["remaining_pcu"],
            places=8,
        )
        self.assertAlmostEqual(
            metrics["requested_pcu"],
            metrics["entered_pcu"] + metrics["origin_queue_pcu"],
            places=8,
        )
        self.assertAlmostEqual(
            metrics["requested_pcu"],
            metrics["exited_pcu"] + metrics["remaining_system_pcu"],
            places=8,
        )
        self.assertTrue(all(link["congested_length_m"] >= 0 for link in result["links"]))

    def test_production_ctm_accounts_for_demand_queued_before_network_entry(self):
        result = _run_once(
            validate_request(
                scenario(
                    duration_minutes=15,
                    demand_pcu_per_hour=2400,
                    closed_link_id="edge-01",
                    demand_reduction_percent=0,
                )
            ),
            0.0,
        )
        metrics = result["metrics"]

        self.assertEqual(metrics["entered_pcu"], 0.0)
        self.assertEqual(metrics["exited_pcu"], 0.0)
        self.assertEqual(metrics["remaining_pcu"], 0.0)
        self.assertGreater(metrics["requested_pcu"], 0.0)
        self.assertAlmostEqual(
            metrics["origin_queue_pcu"], metrics["requested_pcu"], places=10
        )
        self.assertAlmostEqual(
            metrics["remaining_system_pcu"], metrics["requested_pcu"], places=10
        )
        self.assertGreater(metrics["origin_queue_wait_pcu_hours"], 0.0)
        self.assertAlmostEqual(
            metrics["total_system_time_pcu_hours"],
            metrics["in_network_system_time_pcu_hours"]
            + metrics["origin_queue_wait_pcu_hours"],
            places=10,
        )
        self.assertAlmostEqual(
            metrics["delay_pcu_hours"],
            metrics["origin_queue_wait_pcu_hours"],
            places=10,
        )
        self.assertEqual(metrics["in_network_delay_pcu_hours"], 0.0)
        self.assertGreater(result["series"][-1]["origin_queue_pcu"], 0.0)
        self.assertTrue(result["invariants"]["all_passed"])

    def test_four_cell_ctm_golden_case(self):
        cell_length = 100.0
        step_seconds = 5.0
        cells = triangular_test_cells(4, cell_length, step_seconds)
        result = _simulate_ctm(
            cells,
            [2.5] * 30 + [0.0] * 30,
            [1000 * step_seconds / 3600] * 40 + [2.5] * 20,
            step_seconds,
            cell_length,
            buffer_origin_demand=True,
        )
        checkpoints = {
            10: ([3.5971, 3.6331, 4.1475, 6.1886], 0.0000, 25.0000, 7.4337),
            20: ([5.1460, 6.4341, 7.6995, 8.4566], 0.9411, 50.0000, 21.3226),
            30: ([7.5066, 8.1868, 8.5345, 8.6475], 6.9131, 75.0000, 35.2115),
            40: ([0.4290, 8.1571, 8.6499, 8.6636], 0.0000, 75.0000, 49.1004),
            60: ([0.0000, 0.0000, 0.0000, 0.0000], 0.0000, 75.0000, 75.0000),
        }

        for step, (expected_cells, expected_queue, expected_in, expected_out) in (
            checkpoints.items()
        ):
            with self.subTest(step=step):
                state = result["states"][step - 1]
                for actual, expected in zip(state["counts"], expected_cells):
                    self.assertAlmostEqual(actual, expected, delta=0.00005)
                self.assertAlmostEqual(
                    state["origin_queue"], expected_queue, delta=0.00005
                )
                self.assertAlmostEqual(
                    state["cumulative_demand"], expected_in, delta=0.00005
                )
                self.assertAlmostEqual(
                    state["total_outflow"], expected_out, delta=0.00005
                )
                self.assertLessEqual(abs(state["mass_balance_error"]), 1e-12)

        self.assertAlmostEqual(
            result["total_distance_pcu_m"], 30000, delta=0.005
        )
        self.assertAlmostEqual(
            result["total_system_time_pcu_seconds"], 5453.46, delta=0.005
        )
        self.assertAlmostEqual(
            result["total_origin_queue_time_pcu_seconds"], 259.71, delta=0.005
        )
        self.assertAlmostEqual(result["states"][-1]["origin_queue"], 0.0)

    def test_junction_model_matches_documented_merge_and_diverge_cases(self):
        cases = [
            (
                "equal_merge",
                [2.0, 2.0],
                [2.5],
                [[1.0], [1.0]],
                [0.5, 0.5],
                [1.25, 1.25],
                [2.5],
            ),
            (
                "priority_merge",
                [2.0, 2.0],
                [2.5],
                [[1.0], [1.0]],
                [0.7, 0.3],
                [1.75, 0.75],
                [2.5],
            ),
            (
                "bounded_merge",
                [0.6, 2.0],
                [2.5],
                [[1.0], [1.0]],
                [0.5, 0.5],
                [0.6, 1.9],
                [2.5],
            ),
            (
                "fifo_diverge",
                [2.5],
                [2.0, 0.6],
                [[0.7, 0.3]],
                [1.0],
                [2.0],
                [1.4, 0.6],
            ),
            (
                "two_by_two",
                [2.5, 2.0],
                [1.5, 2.0],
                [[0.6, 0.4], [0.3, 0.7]],
                [0.5, 0.5],
                [1.5, 1.4285714285714286],
                [1.3285714285714285, 1.6],
            ),
        ]
        for name, sending, receiving, turns, priorities, expected_in, expected_out in cases:
            with self.subTest(case=name):
                incoming_flows, movement_flows = _node_flows(
                    sending, receiving, turns, priorities
                )
                for actual, expected in zip(incoming_flows, expected_in):
                    self.assertAlmostEqual(actual, expected, places=10)
                actual_out = [
                    sum(row[index] for row in movement_flows)
                    for index in range(len(receiving))
                ]
                for actual, expected in zip(actual_out, expected_out):
                    self.assertAlmostEqual(actual, expected, places=10)
                for actual, capacity in zip(actual_out, receiving):
                    self.assertLessEqual(actual, capacity + 1e-12)

    def test_junction_model_rejects_invalid_turning_proportions(self):
        with self.assertRaisesRegex(ValueError, "sum to one"):
            _node_flows([1.0], [1.0, 1.0], [[0.7, 0.2]], [1.0])
        with self.assertRaisesRegex(ValueError, "must be numbers"):
            _node_flows([1.0], [1.0], [[True]], [1.0])

    def test_ctm_routes_demand_through_a_split_and_priority_merge(self):
        cells = [
            {
                "lambda": 1.0,
                "omega": 1.0,
                "capacity_per_step": 10.0,
                "storage": 10.0,
            },
            {
                "lambda": 1.0,
                "omega": 1.0,
                "capacity_per_step": 10.0,
                "storage": 10.0,
            },
            {
                "lambda": 1.0,
                "omega": 1.0,
                "capacity_per_step": 10.0,
                "storage": 10.0,
            },
            {
                "lambda": 1.0,
                "omega": 1.0,
                "capacity_per_step": 3.0,
                "storage": 10.0,
            },
        ]
        topology = {
            "origin_cells": [0],
            "origin_turning_proportions": [1.0],
            "internal_connections": [],
            "junctions": [
                {
                    "incoming_cells": [0],
                    "outgoing_cells": [1, 2],
                    "turning_proportions": [[0.5, 0.5]],
                    "priorities": [1.0],
                },
                {
                    "incoming_cells": [1, 2],
                    "outgoing_cells": [3],
                    "turning_proportions": [[1.0], [1.0]],
                    "priorities": [0.7, 0.3],
                },
            ],
            "sink_cells": [3],
        }

        result = _simulate_ctm(
            cells,
            [4.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            [float("inf")] * 6,
            1.0,
            1.0,
            buffer_origin_demand=True,
            topology=topology,
        )

        self.assertAlmostEqual(result["states"][1]["counts"][1], 2.0)
        self.assertAlmostEqual(result["states"][1]["counts"][2], 2.0)
        self.assertAlmostEqual(result["total_outflow"], 4.0)
        self.assertAlmostEqual(sum(result["counts"]), 0.0)
        self.assertAlmostEqual(result["origin_queue"], 0.0)
        self.assertTrue(result["invariants"]["all_passed"])
        self.assertTrue(
            all(abs(state["mass_balance_error"]) <= 1e-12 for state in result["states"])
        )

    def test_ctm_topology_requires_each_cell_to_have_one_upstream_and_downstream(self):
        cells = triangular_test_cells(2, 100.0, 5.0)
        with self.assertRaisesRegex(ValueError, "exactly one upstream"):
            _simulate_ctm(
                cells,
                [0.0],
                [float("inf")],
                5.0,
                100.0,
                topology={
                    "origin_cells": [0],
                    "origin_turning_proportions": [1.0],
                    "internal_connections": [(0, 1), (0, 1)],
                    "junctions": [],
                    "sink_cells": [1],
                },
            )

    def test_closed_link_blocks_entry_and_drains_vehicles_already_inside(self):
        cells = triangular_test_cells(3, 100.0, 5.0)
        total_steps = 100
        receiving_enabled = [[True, True, True] for _ in range(total_steps)]
        for step in range(20, total_steps):
            receiving_enabled[step][1] = False

        result = _simulate_ctm(
            cells,
            [2.5] * 20 + [0.0] * 80,
            [2.5] * total_steps,
            5.0,
            100.0,
            buffer_origin_demand=True,
            receiving_enabled_schedule=receiving_enabled,
        )

        self.assertGreater(sum(result["states"][19]["counts"][1:]), 0.0)
        self.assertAlmostEqual(sum(result["counts"][1:]), 0.0, delta=1e-10)
        self.assertGreater(
            result["states"][-1]["total_outflow"],
            result["states"][19]["total_outflow"],
        )
        self.assertTrue(
            all(
                abs(state["mass_balance_error"]) <= 1e-12
                for state in result["states"]
            )
        )

    def test_flood_closed_link_keeps_residual_capacity_for_clearance(self):
        normalized = validate_request(
            scenario(
                duration_minutes=60,
                demand_pcu_per_hour=2400,
                demand_reduction_percent=0,
            )
        )
        open_step = {
            link_id: {"phi_q": 1.0, "phi_v": 1.0, "passable": True}
            for link_id in _LINK_IDS
        }
        closed_step = {
            link_id: {"phi_q": 1.0, "phi_v": 1.0, "passable": True}
            for link_id in _LINK_IDS
        }
        closed_step["edge-02"] = {
            "phi_q": 0.02,
            "phi_v": 0.216,
            "passable": False,
        }
        result = _run_once(
            normalized,
            0.0,
            impact_steps=[open_step] * 50 + [closed_step] * 10,
        )
        closed_link = next(link for link in result["links"] if link["id"] == "edge-02")

        self.assertTrue(closed_link["closed"])
        self.assertEqual(closed_link["capacity_factor"], 0.0)
        self.assertAlmostEqual(closed_link["clearance_capacity_factor"], 0.02)
        self.assertAlmostEqual(closed_link["clearance_speed_factor"], 0.216)
        self.assertGreater(closed_link["average_speed_kmh"], 0.0)
        self.assertLessEqual(
            abs(result["metrics"]["mass_balance_error_pcu"]), 1e-8
        )

    def test_ctm_queue_wave_matches_rankine_hugoniot(self):
        upstream_flow = 1600.0
        bottleneck_flow = 1200.0
        free_speed = 13.9
        jam_density = 150 / 1000
        cell_length = 100.0
        step_seconds = 5.0
        duration_seconds = 600.0
        cells = triangular_test_cells(50, cell_length, step_seconds)
        upstream_density = upstream_flow / 3600 / free_speed
        backward_wave_speed = cells[0]["omega"] * cell_length / step_seconds
        queue_density = jam_density - (bottleneck_flow / 3600) / backward_wave_speed
        density_threshold = (upstream_density + queue_density) / 2 * 1000
        result = _simulate_ctm(
            cells,
            [upstream_flow * step_seconds / 3600] * 120,
            [bottleneck_flow * step_seconds / 3600] * 120,
            step_seconds,
            cell_length,
            buffer_origin_demand=True,
            initial_counts=[upstream_density * cell_length] * len(cells),
        )

        front_positions = []
        for step, state in enumerate(result["states"], start=1):
            densities = [
                count / cell_length * 1000 for count in state["counts"]
            ]
            crossing = next(
                (
                    index
                    for index in range(len(densities) - 1)
                    if densities[index] < density_threshold <= densities[index + 1]
                ),
                None,
            )
            if crossing is None:
                continue
            lower_density = densities[crossing]
            fraction = (density_threshold - lower_density) / (
                densities[crossing + 1] - lower_density
            )
            front_x = (crossing + 0.5 + fraction) * cell_length
            front_positions.append(
                (step * step_seconds, len(cells) * cell_length - front_x)
            )

        sample = [(time, position) for time, position in front_positions if time >= 120]
        mean_time = sum(time for time, _ in sample) / len(sample)
        mean_position = sum(position for _, position in sample) / len(sample)
        measured_speed = sum(
            (time - mean_time) * (position - mean_position)
            for time, position in sample
        ) / sum((time - mean_time) ** 2 for time, _ in sample)
        theoretical_speed = abs(
            ((bottleneck_flow - upstream_flow) / 3600)
            / (queue_density - upstream_density)
        )
        expected_tail_distance = theoretical_speed * duration_seconds

        self.assertLessEqual(
            abs(measured_speed - theoretical_speed) / theoretical_speed, 0.01
        )
        self.assertAlmostEqual(
            front_positions[-1][1], expected_tail_distance, delta=0.01 * expected_tail_distance
        )

    def test_demand_reduction_changes_the_alternative_run(self):
        result = run_scenario(scenario())

        self.assertIsNotNone(result["alternative"])
        self.assertNotEqual(
            result["baseline"]["output_sha256"],
            result["alternative"]["output_sha256"],
        )
        self.assertLess(
            result["alternative"]["metrics"]["entered_pcu"],
            result["baseline"]["metrics"]["entered_pcu"],
        )

    def test_rainfall_runs_the_separate_flood_lite_model(self):
        dry = run_scenario(scenario(rainfall_intensity_mm_per_hour=0))
        wet = run_scenario(scenario(rainfall_intensity_mm_per_hour=60))

        self.assertEqual(dry["flood_lite"]["cumulative_runoff_volume_m3"], 0)
        self.assertAlmostEqual(wet["flood_lite"]["total_rainfall_mm"], 30)
        self.assertGreater(wet["flood_lite"]["cumulative_runoff_volume_m3"], 0)
        self.assertLessEqual(
            abs(wet["flood_lite"]["mass_balance_error_m3"]), 1e-9
        )

    def test_closed_link_has_no_capacity_and_is_reported(self):
        result = run_scenario(
            scenario(closed_link_id="edge-02", demand_reduction_percent=0)
        )["baseline"]
        closed = next(link for link in result["links"] if link["id"] == "edge-02")

        self.assertTrue(closed["closed"])
        self.assertEqual(closed["average_speed_kmh"], 0.0)
        self.assertGreater(result["metrics"]["remaining_pcu"], 0.0)

    def test_invalid_or_unknown_inputs_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "duration_minutes"):
            validate_request(scenario(duration_minutes=1))
        with self.assertRaisesRegex(ValueError, "closed_link_id"):
            validate_request(scenario(closed_link_id="real-hanoi-road"))
        with self.assertRaisesRegex(ValueError, "closed_link_id"):
            validate_request(scenario(closed_link_id=[]))
        with self.assertRaisesRegex(ValueError, "rainfall_intensity"):
            validate_request(scenario(rainfall_intensity_mm_per_hour=501))
        with self.assertRaisesRegex(ValueError, "curve_number"):
            validate_request(scenario(curve_number=101))
        with self.assertRaisesRegex(ValueError, "Unknown field"):
            validate_request(scenario(unreviewed_option=True))

    def test_seed_must_not_be_a_boolean(self):
        with self.assertRaisesRegex(ValueError, "seed"):
            validate_request(scenario(seed=True))

    def test_coupled_flood_to_traffic_reduces_capacity_and_marks_unverified(self):
        uncoupled = run_scenario(
            scenario(
                duration_minutes=60,
                demand_pcu_per_hour=2400,
                rainfall_intensity_mm_per_hour=300,
                couple_flood_to_traffic=False,
            )
        )
        coupled = run_scenario(
            scenario(
                duration_minutes=60,
                demand_pcu_per_hour=2400,
                rainfall_intensity_mm_per_hour=300,
                couple_flood_to_traffic=True,
            )
        )

        self.assertNotIn("impact", uncoupled)
        self.assertIn("impact", coupled)
        self.assertEqual(coupled["impact"]["validity"]["status"], "unverified_placeholder")
        self.assertEqual(
            coupled["baseline"]["validity"]["status"], "unverified_placeholder"
        )
        self.assertTrue(coupled["baseline"]["invariants"]["all_passed"])
        self.assertLessEqual(
            abs(coupled["baseline"]["metrics"]["mass_balance_error_pcu"]), 1e-8
        )
        self.assertLess(
            coupled["baseline"]["metrics"]["average_speed_kmh"],
            uncoupled["baseline"]["metrics"]["average_speed_kmh"],
        )
        self.assertTrue(
            any(link["capacity_factor"] < 1.0 for link in coupled["baseline"]["links"])
        )

    def test_idf_rainfall_profile_and_pumps_via_run_scenario(self):
        result = run_scenario(
            scenario(
                duration_minutes=60,
                rainfall_profile="idf_alternating_block",
                enable_pumps=True,
            )
        )
        self.assertEqual(result["flood_lite"]["rainfall_profile"], "idf_alternating_block")
        self.assertAlmostEqual(result["flood_lite"]["total_rainfall_mm"], 58.86, delta=0.01)
        self.assertTrue(result["flood_lite"]["pumping_enabled"])
        self.assertLessEqual(abs(result["flood_lite"]["mass_balance_error_m3"]), 1e-9)

    def test_new_contract_fields_validate_strictly(self):
        with self.assertRaisesRegex(ValueError, "rainfall_profile"):
            validate_request(scenario(rainfall_profile="monsoon"))
        with self.assertRaisesRegex(ValueError, "couple_flood_to_traffic"):
            validate_request(scenario(couple_flood_to_traffic="yes"))
        with self.assertRaisesRegex(ValueError, "edge_depth_mode"):
            validate_request(scenario(edge_depth_mode="min"))
        with self.assertRaisesRegex(ValueError, "enable_pumps"):
            validate_request(scenario(enable_pumps=1))
        with self.assertRaisesRegex(ValueError, "idf_parameters"):
            validate_request(
                scenario(
                    rainfall_profile="uniform",
                    idf_parameters={"a": 1500, "b": 15, "c": 0.75, "block_minutes": 10},
                )
            )
        with self.assertRaisesRegex(ValueError, "block_minutes"):
            validate_request(
                scenario(
                    duration_minutes=30,
                    rainfall_profile="idf_alternating_block",
                    idf_parameters={"a": 1500, "b": 15, "c": 0.75, "block_minutes": 7},
                )
            )


if __name__ == "__main__":
    unittest.main()
