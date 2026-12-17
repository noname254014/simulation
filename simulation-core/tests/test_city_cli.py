"""city_cli: Overpass fetch with fallbacks (stubbed transport), build/run/all subcommands on the synthetic city."""

from __future__ import annotations

import io
import json
import urllib.error

import pytest

import city_cli as cli
import hanoi_osm as ho


class FakeResp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_fetch_falls_back_to_the_next_endpoint_and_sends_the_query() -> None:
    calls = []

    def opener(req, timeout):
        calls.append((req.full_url, req.data.decode(), timeout))
        if "kumi" not in req.full_url:
            raise urllib.error.URLError("refused")
        return FakeResp(json.dumps({"elements": [{"type": "node", "id": 1, "lat": 21.0, "lon": 105.8, "tags": {}}]}).encode())

    doc = cli.fetch_overpass((21.0, 105.8, 21.05, 105.865), retries=1, opener=opener, sleep=lambda s: None)
    assert len(doc["elements"]) == 1
    assert [c[0] for c in calls] == [cli.ENDPOINTS[0]] * 2 + [cli.ENDPOINTS[1]]
    assert "data=" in calls[0][1] and "out+geom" in calls[0][1] and "21.000000%2C105.800000" in calls[0][1]


def test_fetch_reports_every_failure_and_rejects_bad_payloads() -> None:
    def always_fail(req, timeout):
        raise urllib.error.URLError("no route")

    with pytest.raises(RuntimeError, match="attempt 1"):
        cli.fetch_overpass(opener=always_fail, retries=0, sleep=lambda s: None)

    def junk(req, timeout):
        return FakeResp(b'{"remark": "runtime error: Query timed out"}')

    with pytest.raises(RuntimeError, match="elements"):
        cli.fetch_overpass(endpoints=cli.ENDPOINTS[:1], opener=junk, retries=0, sleep=lambda s: None)


def test_build_run_and_all_on_the_synthetic_city(tmp_path, capsys) -> None:
    out = tmp_path / "city.json"
    assert cli.main(["build", "--synthetic", "--out", str(out)]) == 0
    city = json.loads(out.read_text(encoding="utf-8"))
    assert city["source"] == "synthetic" and city["meta"]["counts"]["links"] > 150
    rep = tmp_path / "r.json"
    assert cli.main(["run", "--city", str(out), "--scenario", "accident", "--duration", "300", "--out", str(rep)]) == 0
    d = json.loads(rep.read_text(encoding="utf-8"))
    assert d["scenario"]["id"] == "accident" and len(d["frames"]) == 20 and d["synthetic"] is True
    custom = tmp_path / "sc.json"
    custom.write_text(json.dumps({"id": "mine", "duration_s": 300, "events": [{"type": "surge", "factor": 2.0}]}), encoding="utf-8")
    assert cli.main(["run", "--city", str(out), "--scenario", str(custom), "--out", str(tmp_path / "m.json")]) == 0
    assert json.loads((tmp_path / "m.json").read_text(encoding="utf-8"))["scenario"]["id"] == "mine"
    assert cli.main(["all", "--synthetic", "--out-dir", str(tmp_path / "web"), "--duration", "120"]) == 0
    idx = json.loads((tmp_path / "web" / "index.json").read_text(encoding="utf-8"))
    assert idx["synthetic"] is True and len(idx["scenarios"]) == 8 and all((tmp_path / "web" / s["file"]).exists() for s in idx["scenarios"])
    assert cli.main(["list"]) == 0 and "typhoon" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        cli.main(["build", "--out", str(out)])  # neither --osm nor --synthetic


def test_build_from_an_osm_file_uses_the_bbox_centre(tmp_path) -> None:
    import synthetic_city as sc

    osm = tmp_path / "osm.json"
    osm.write_text(json.dumps(sc.synthetic_overpass()), encoding="utf-8")
    out = tmp_path / "c.json"
    assert cli.main(["build", "--osm", str(osm), "--bbox", "21.0085,105.8342,21.0485,105.8742", "--out", str(out)]) == 0
    c = json.loads(out.read_text(encoding="utf-8"))
    assert c["source"] == "openstreetmap-overpass" and c["projection"]["lat0"] == pytest.approx(21.0285) and c["bbox_ll"][0] == 21.0085
    with pytest.raises(SystemExit):
        cli._bbox("1,2,3")
    assert cli._bbox(None) == ho.HANOI_BBOX


def test_shipped_example_custom_scenario_validates_and_runs(tmp_path) -> None:
    import json
    from pathlib import Path

    import city_scenarios
    import city_sim

    path = Path(cli.__file__).resolve().parent / "data" / "city_scenario_example.json"
    sc = json.loads(path.read_text(encoding="utf-8"))
    norm = city_scenarios.validate_scenario(sc)
    assert [e["type"] for e in norm["events"]] == ["wind", "rain", "river_overflow", "closure", "blackout", "ped"]
    import synthetic_city

    city = ho.build_city(synthetic_city.synthetic_overpass(), source="synthetic")
    res = city_sim.run_scenario(city, sc, None, 600.0)
    assert res["audit"]["ctm"]["invariants"]["inv_01_max_relative_mass_error"] < 1e-9
