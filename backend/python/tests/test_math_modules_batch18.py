"""Batch-18 tests: extended chemistry ODE (VOC pathway + O3 photolysis production) + isopleth."""

import unittest

import chemistry


class TestExtendedChemistry(unittest.TestCase):
    def test_pss_ratio_at_steady_state(self):
        # long integration, no sources/deposition -> NO2/NO -> k1*O3/k2
        out = chemistry.simulate_no_no2_o3(
            t_end_min=400.0, dt_min=0.5,
            no0=20.0, no20=10.0, o30=40.0,
            k1=0.05, k2=0.02,
            nox_source_ppb_per_min=0.0,
            o3_deposition_per_min=0.0,
        )
        f = out["final_ppb"]
        self.assertGreater(f["NO2"], 0)
        self.assertGreater(f["NO"], 0)
        ratio = f["NO2"] / f["NO"]
        expected = 0.05 * f["O3"] / 0.02
        self.assertAlmostEqual(ratio, expected, places=4)

    def test_o3_produced_by_photolysis_with_voc(self):
        # VOC present -> NO->NO2 without O3 loss -> net O3 production
        out = chemistry.simulate_no_no2_o3(
            t_end_min=120.0, dt_min=1.0,
            no0=20.0, no20=10.0, o30=30.0,
            k1=0.05, k2=0.02,
            voc_ppb=100.0, k3_voc_per_ppb_min=0.02,
            o3_deposition_per_min=0.005,
        )
        self.assertGreater(out["final_ppb"]["O3"], 30.0)

    def test_voc_increases_o3_vs_no_voc(self):
        base = dict(
            t_end_min=180.0, dt_min=1.0,
            no0=20.0, no20=10.0, o30=30.0,
            k1=0.05, k2=0.02,
            nox_source_ppb_per_min=1.0,
            o3_deposition_per_min=0.005,
        )
        with_voc = chemistry.simulate_no_no2_o3(**base, voc_ppb=150.0)
        without = chemistry.simulate_no_no2_o3(**base, voc_ppb=0.0)
        self.assertGreater(with_voc["final_ppb"]["O3"], without["final_ppb"]["O3"])

    def test_nonnegative_bounded(self):
        out = chemistry.simulate_no_no2_o3(
            t_end_min=240.0, dt_min=0.1,
            voc_ppb=200.0, k3_voc_per_ppb_min=0.05,
            nox_source_ppb_per_min=2.0,
            o3_deposition_per_min=0.01,
        )
        self.assertTrue(all(v >= -1e-9 for v in out["min_values"].values()))
        self.assertTrue(all(v >= -1e-9 for v in out["final_ppb"].values()))

    def test_unstable_dt_raises_not_nan(self):
        # k1*O3 titration is stiff; dt=0.5 with strong VOC/source diverges
        with self.assertRaises(ValueError):
            chemistry.simulate_no_no2_o3(
                t_end_min=240.0, dt_min=0.5,
                voc_ppb=200.0, k3_voc_per_ppb_min=0.05,
                nox_source_ppb_per_min=2.0,
                o3_deposition_per_min=0.01,
            )


class TestIsopleth(unittest.TestCase):
    def test_grid_shape_and_argmax(self):
        iso = chemistry.o3_isopleth(
            [0.0, 50.0, 100.0], [0.0, 0.5, 1.0],
            t_end_min=240.0, dt_min=0.2,
        )
        self.assertEqual(len(iso["o3_peak_grid_ppb"]), 3)
        self.assertTrue(all(len(r) == 3 for r in iso["o3_peak_grid_ppb"]))
        self.assertEqual(iso["argmax"]["voc_ppb"], 100.0 if iso["max_o3_ppb"] == max(max(r) for r in iso["o3_peak_grid_ppb"]) else iso["argmax"]["voc_ppb"])
        self.assertGreater(iso["max_o3_ppb"], 0.0)

    def test_zero_voc_no_o3_gain(self):
        iso = chemistry.o3_isopleth(
            [0.0], [0.0, 1.0], t_end_min=120.0, dt_min=0.2,
        )
        # VOC=0 -> no r3 pathway; O3 can't exceed initial 30 by production
        self.assertTrue(all(v <= 30.0 + 1e-6 for v in iso["o3_peak_grid_ppb"][0]))

    def test_voc_limited_regime_visible(self):
        # at fixed moderate VOC, pushing NOx source high should not keep
        # increasing peak O3 (titration wins) -> non-monotone in NOx
        iso = chemistry.o3_isopleth(
            [100.0], [0.0, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0],
            t_end_min=300.0, dt_min=0.2,
        )
        row = iso["o3_peak_grid_ppb"][0]
        # peak should occur at low/intermediate NOx, not at the max
        self.assertLess(row.index(max(row)), len(row) - 1)

    def test_empty_levels_rejected(self):
        with self.assertRaises(ValueError):
            chemistry.o3_isopleth([], [1.0])
        with self.assertRaises(ValueError):
            chemistry.o3_isopleth([1.0], [])


class TestAnalysisChemistryParams(unittest.TestCase):
    def test_isopleth_via_analysis_module(self):
        import analysis
        out = analysis.run_analysis(
            {
                "scenario": {
                    "seed": 7, "duration_minutes": 10,
                    "demand_pcu_per_hour": 1200,
                    "rainfall_intensity_mm_per_hour": 0,
                    "curve_number": 88, "rainfall_profile": "uniform",
                    "enable_pumps": False, "couple_flood_to_traffic": False,
                    "demand_reduction_percent": 0,
                },
                "modules": ["chemistry"],
                "params": {
                    "chemistry": {
                        "t_end_min": 120.0, "dt_min": 2.0,
                        "voc_ppb": 100.0,
                        "isopleth": True,
                        "isopleth_voc_levels": [0.0, 100.0],
                        "isopleth_nox_levels": [0.0, 1.0],
                        "isopleth_t_end_min": 180.0,
                    }
                },
            }
        )
        self.assertEqual(out["module_errors"], {})
        res = out["analyses"]["chemistry"]
        self.assertIn("isopleth", res)
        self.assertEqual(len(res["isopleth"]["o3_peak_grid_ppb"]), 2)


if __name__ == "__main__":
    unittest.main()


class TestViewerDataBatch19(unittest.TestCase):
    """Batch-19: per-cell occupancy snapshots + georeferenced viewer layout."""

    def test_link_cells_counts_shape(self):
        import simulator

        res = simulator.run_scenario(
            {
                "seed": 7,
                "duration_minutes": 5,
                "demand_pcu_per_hour": 1500,
                "closed_link_id": None,
                "demand_reduction_percent": 10,
                "rainfall_intensity_mm_per_hour": 20,
                "curve_number": 90,
                "rainfall_profile": "uniform",
                "enable_pumps": False,
                "couple_flood_to_traffic": True,
                "edge_depth_mode": "max",
            }
        )
        series = res["baseline"]["series"]
        self.assertTrue(series)
        for snap in series:
            counts = snap["link_cells_counts"]
            self.assertEqual(
                set(counts), {"edge-01", "edge-02", "edge-03", "edge-04"}
            )
            for link_id, cells in counts.items():
                # 600 m / 150 m cells = 4 CTM cells per link
                self.assertEqual(len(cells), 4, link_id)
                for c in cells:
                    self.assertGreaterEqual(c, 0.0)
            # tổng occupancy khớp vehicles_in_network (sai số float)
            total = sum(sum(v) for v in counts.values())
            self.assertAlmostEqual(total, snap["vehicles_in_network"], delta=0.02)

    def test_viewer_map_layout(self):
        import json
        from pathlib import Path

        path = Path(__file__).resolve().parent.parent / "data" / "viewer_map.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(doc["crs"], "local-tangent-equirectangular")
        self.assertIn("anchor", doc)
        self.assertEqual(len(doc["links"]), 4)
        self.assertEqual(len(doc["cells"]), 3)
        for link in doc["links"]:
            self.assertGreaterEqual(len(link["polyline_m"]), 2)
            for p in link["points"]:
                self.assertTrue(-90 <= p["lat"] <= 90)
                self.assertTrue(-180 <= p["lon"] <= 180)
        for nid, n in doc["nodes"].items():
            self.assertIn("x_m", n)
            self.assertIn("lat", n)
            self.assertIn("lon", n)
            self.assertTrue(nid)
