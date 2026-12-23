"""Test hooks, verification status and open points of the AI layer (DOC-02 section 14.12).

* ``HOOKS``: the eight rows of the 14.12 table (TST-UNIT-15, TST-AI-01/02/03/07/08/09, TST-VAL-07) with the pytest functions of
  this repository that implement each one; ``check_traceability`` fails if a referenced test function does not exist;
* ``shield_block_rates`` (TST-AI-01) and ``fallback_run`` (TST-AI-02): reusable harnesses over ``shield.mod_int_shield`` /
  ``shield.cortex_decide``;
* ``VERIFICATION_STATUS``: the "Trang thai kiem chung cua 14" table as data (labels T / C / U / heuristic / hypothesis);
* ``G3_OPEN_PARAMETERS`` + ``check_g3_manifest``: the U values that must be closed before gate G3, each with a measured source
  and stored in DAT-PRM-16 or the model manifest; anything missing is E-DAT-005 (never silently defaulted).
"""

from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Sequence

import shield

HOOKS: list[dict[str, Any]] = [
    {"n": 1, "id": "TST-UNIT-15", "checks": "action space and shield: mask, bounds, seven checks",
     "criterion": "every green case passes, every red case is blocked", "sections": ["14.1.3", "14.5"],
     "tests": ["test_cortex.py::test_action_menu_and_static_mask", "test_shield.py::test_chi1_schema_bounds_and_mask",
               "test_shield.py::test_chi2_topology_never_cuts_off_an_essential_node", "test_shield.py::test_chi3_budget_and_conflicts",
               "test_shield.py::test_chi4_role_policy", "test_shield.py::test_chi5_service_floor",
               "test_shield.py::test_chi6_dry_run_through_the_real_invariant_gate", "test_shield.py::test_chi7_cooldown_concurrency_reversal"]},
    {"n": 2, "id": "TST-AI-01", "checks": "shield blocks proposals violating chi_1..chi_7",
     "criterion": "100 % of red cases blocked; 0 green cases blocked by mistake", "sections": ["14.5"],
     "tests": ["test_ai_hooks.py::test_tst_ai_01_matrix_blocks_every_red_case_and_no_green_case", "test_shield.py::test_shield_is_fail_closed",
               "test_shield.py::test_shield_is_deterministic"]},
    {"n": 3, "id": "TST-AI-02", "checks": "fallback when a timeout / error is injected",
     "criterion": "pi_0 (or the last safe plan) applied within <= 1 step; the run does not stop", "sections": ["14.5"],
     "tests": ["test_ai_hooks.py::test_tst_ai_02_injected_faults_never_stop_the_run", "test_shield.py::test_f1_timeout_error_or_no_candidate_keeps_the_last_safe_plan_else_pi0",
               "test_shield.py::test_f2_exhaustion_falls_back_to_pi0_and_never_tries_a_fourth_candidate"]},
    {"n": 4, "id": "TST-AI-03", "checks": "ablation against the bandit", "criterion": "decision rule of 14.7 (5 conditions)", "sections": ["14.7"],
     "tests": ["test_cortex.py::test_each_condition_of_the_decision_rule_can_fail_independently",
               "test_cortex.py::test_ablation_decision_keeps_a5_then_a2_then_a0"]},
    {"n": 5, "id": "TST-AI-07", "checks": "explanation: reason + evidence reference for every proposal",
     "criterion": "LinUCB: theta_hat (.) x decomposition and bound; GNC: post-hoc label; every evidence_ref resolves", "sections": ["REQ-F-34"],
     "tests": ["test_explain.py::test_linucb_terms_add_up_to_the_mean_and_the_score_is_mean_plus_bonus",
               "test_explain.py::test_integrated_gradients_is_complete_and_labelled_post_hoc",
               "test_explain.py::test_explain_top_n_produces_a_complete_resolvable_record",
               "test_explain.py::test_check_explanations_catches_each_defect", "test_explain.py::test_tampered_evidence_breaks_the_record"]},
    {"n": 6, "id": "TST-AI-08", "checks": "multi-sector service floor and lever mask (ADR-052)",
     "criterion": "an action lowering an essential node below its floor is blocked at chi_5; package off => lever masked", "sections": ["14.1.3", "14.5"],
     "tests": ["test_ai_hooks.py::test_tst_ai_08_floor_blocks_at_chi5_and_a_missing_pack_masks_its_levers",
               "test_shield.py::test_chi5_service_floor", "test_cortex.py::test_action_menu_and_static_mask"]},
    {"n": 7, "id": "TST-AI-09", "checks": "heterogeneous graph encoder: schema, permutation equivariance, absent package",
     "criterion": "node relabelling leaves the output unchanged (rtol 1e-6); an absent package causes no error; an unknown type is a contract error",
     "sections": ["14.2"],
     "tests": ["test_rgcn.py::test_permutation_equivariance", "test_rgcn.py::test_absent_package_and_empty_neighbourhoods",
               "test_rgcn.py::test_contract_errors_and_limits", "test_cortex.py::test_graph_cell_is_permutation_equivariant_and_drops_empty_relation_terms"]},
    {"n": 8, "id": "TST-VAL-07", "checks": "conformal coverage, ACI, confidence", "criterion": "c_hat >= 1 - alpha - 2 sd_tot; ACI within its bound; INF flag => T red",
     "sections": ["14.8", "14.9"],
     "tests": ["test_conformal.py::test_coverage_gate_is_one_sided_and_requires_enough_calibration_data",
               "test_conformal.py::test_aci_guarantee_holds_on_adversarial_sequences",
               "test_conformal.py::test_non_finite_component_forces_t_to_zero_and_is_reported"]},
]

VERIFICATION_STATUS: list[dict[str, str]] = [  # (item, claim, label, note) - section 14.12
    {"item": "LinUCB, Thompson", "claim": "update, UCB, exceedance probability", "label": "T", "note": "numeric example: C"},
    {"item": "simulated regret", "claim": "table of 14.3", "label": "C", "note": "valid only for the stated static linear environment"},
    {"item": "CMDP-LP, Lagrange, primal-dual", "claim": "p*, lambda*, average convergence", "label": "T", "note": "numbers: C; the last iterate does not converge (C)"},
    {"item": "R-GCN", "claim": "message-passing layer", "label": "T", "note": "numbers: C; not tried on city data"},
    {"item": "GNC, three-factor plasticity", "claim": "cell structure, rule omega", "label": "hypothesis (U)", "note": "arithmetic: C; BIBO: T"},
    {"item": "Shield", "claim": "definition of A_safe, scope proposition", "label": "T / definition", "note": "safety is relative to the simulator"},
    {"item": "split conformal, Beta", "claim": "guarantee, coverage distribution", "label": "T", "note": "numbers: C; Monte Carlo agrees"},
    {"item": "sd_tot", "claim": "two sources of variation", "label": "T", "note": "numbers: C; Monte Carlo confirms"},
    {"item": "ACI", "claim": "guarantee bound, shift experiment", "label": "T", "note": "numbers: C; clipping violates the bound (C)"},
    {"item": "Mahalanobis, Hotelling, NIS", "claim": "quantiles, exact thresholds, two-sided region", "label": "T", "note": "numbers: C; Gaussian assumption is approximate"},
    {"item": "CUSUM-Siegmund", "claim": "ARL", "label": "T", "note": "numbers: C; independent residuals assumed"},
    {"item": "confidence score T = min(1 - b)", "claim": "aggregation, thresholds", "label": "heuristic (ADR-020)", "note": "thresholds U, stored in DAT-PRM-16"},
    {"item": "surrogate admission", "claim": "eps_s, speed-up >= 10x", "label": "U", "note": "measured at P7"},
    {"item": "dual decomposition, Jain", "claim": "table of 14.11", "label": "T", "note": "numbers: C"},
    {"item": "redundancy-investment game", "claim": "b_N, b_S, welfare", "label": "stylised", "note": "numbers: C; not calibrated to Hanoi"},
]

G3_OPEN_PARAMETERS: dict[str, str] = {  # parameter -> section (14.12 'open points')
    "alpha": "14.3", "v": "14.3",
    "n_dec": "14.1.4", "deadline_s": "14.1.4", "H": "14.1.4",
    "L": "14.2", "d": "14.2",
    "f_max": "14.6", "m_min": "14.6", "m_max": "14.6", "omega_max": "14.6", "gamma_e": "14.6", "eta": "14.6",
    "delta_min": "14.7", "m_ni": "14.7", "z": "14.8",
    "gamma_aci": "14.8", "W_inf": "14.8", "f_inf": "14.8",
    "g_k": "14.9", "rho_k": "14.9", "theta": "14.9",
    "eps_s": "14.10",
}
STORES = ("DAT-PRM-16", "model_manifest")


def check_g3_manifest(manifest: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    """Every open parameter must be present as {'value': finite number (or non-empty list of them), 'source': measurement source,
    'stored_in': 'DAT-PRM-16' | 'model_manifest'}.  Missing / invalid entries => E-DAT-005 and the list of offenders."""
    missing = sorted(p for p in G3_OPEN_PARAMETERS if p not in manifest)
    invalid: list[dict[str, str]] = []
    for name in sorted(set(G3_OPEN_PARAMETERS) & set(manifest)):
        entry = manifest[name]
        value = entry.get("value")
        vals = value if isinstance(value, (list, tuple)) else [value]
        if not vals or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in vals):
            invalid.append({"parameter": name, "why": "value must be a finite number (or a non-empty list of them)"})
        elif not str(entry.get("source", "")).strip():
            invalid.append({"parameter": name, "why": "no measurement source"})
        elif entry.get("stored_in") not in STORES:
            invalid.append({"parameter": name, "why": f"stored_in must be one of {STORES}"})
    unknown = sorted(set(manifest) - set(G3_OPEN_PARAMETERS))
    ok = not missing and not invalid
    return {"ok": ok, "code": None if ok else "E-DAT-005", "missing": missing, "invalid": invalid, "unknown": unknown,
            "closed": len(G3_OPEN_PARAMETERS) - len(missing) - len(invalid), "total": len(G3_OPEN_PARAMETERS)}


def check_traceability(tests_dir: str | Path) -> dict[str, Any]:
    """Every pytest function named in ``HOOKS`` exists in ``tests_dir`` (so the table cannot silently rot)."""
    root = Path(tests_dir)
    missing: list[str] = []
    for hook in HOOKS:
        for ref in hook["tests"]:
            fname, func = ref.split("::")
            path = root / fname
            if not path.exists() or not re.search(rf"^def {re.escape(func)}\(", path.read_text(encoding="utf-8"), re.M):
                missing.append(f"{hook['id']}: {ref}")
    return {"ok": not missing, "missing": missing, "hooks": len(HOOKS), "tests": sum(len(h["tests"]) for h in HOOKS)}


# =============================================================================================================
# harnesses
# =============================================================================================================
def shield_block_rates(shield_fn: Callable[[Any], Mapping[str, Any]], green: Iterable[Any],
                       red: Iterable[tuple[Any, int | None]]) -> dict[str, Any]:
    """TST-AI-01.  ``shield_fn(action)`` returns a ``mod_int_shield`` verdict.  ``red`` holds (action, expected chi index or None).
    Passes iff every red case is REJECTed (with the expected first-failing check where given) and no green case is."""
    green_l, red_l = list(green), list(red)
    wrong_pass = [a for a, _ in red_l if shield_fn(a)["verdict"] != "REJECT"]
    wrong_reason = [(a, e, shield_fn(a).get("reason")) for a, e in red_l
                    if e is not None and shield_fn(a)["verdict"] == "REJECT" and shield_fn(a).get("reason") != e]
    false_block = [a for a in green_l if shield_fn(a)["verdict"] != "ACCEPT"]
    return {"n_red": len(red_l), "n_green": len(green_l), "red_blocked": len(red_l) - len(wrong_pass),
            "green_blocked": len(false_block), "unblocked_red": wrong_pass, "false_blocks": false_block, "wrong_reason": wrong_reason,
            "red_block_rate": (len(red_l) - len(wrong_pass)) / len(red_l) if red_l else math.nan,
            "passed": bool(red_l) and bool(green_l) and not wrong_pass and not false_block and not wrong_reason}


def fallback_run(n_steps: int, fault_steps: Iterable[int], candidates_at: Callable[[int], Sequence[Any]], shield_fn: Callable[[Any], Mapping[str, Any]],
                 pi0: Any, *, fault_kind: str = "timeout", last_safe_plan: Any = None, plan_valid_steps: int = 0) -> dict[str, Any]:
    """TST-AI-02.  Runs ``n_steps`` decisions; at ``fault_steps`` a timeout / error is injected.  Records for each step the mode and
    the applied action; ``latency`` of a fault = steps until a safe fallback (last safe plan while valid, else pi_0) is applied
    (0 = in the same step).  The run must complete without raising."""
    if fault_kind not in ("timeout", "error"):
        raise ValueError("fault_kind must be 'timeout' or 'error'")
    faults = set(fault_steps)
    rows: list[dict[str, Any]] = []
    plan, plan_age = last_safe_plan, 0
    for k in range(1, n_steps + 1):
        is_fault = k in faults
        res = shield.cortex_decide(candidates_at(k), shield_fn, pi0, timed_out=is_fault and fault_kind == "timeout",
                                   error=is_fault and fault_kind == "error", last_safe_plan=plan,
                                   plan_expired=plan is None or plan_age >= plan_valid_steps)
        if res["mode"] == "accepted":
            plan, plan_age = res["action"], 0
        else:
            plan_age += 1
        rows.append({"step": k, "fault": is_fault, "mode": res["mode"], "action": res["action"], "events": res["events"]})
    latencies = []
    for k in sorted(faults):
        lat = next((i - k for i in range(k, n_steps + 1) if rows[i - 1]["mode"].startswith(("F1", "F2"))), None)
        latencies.append(lat)
    return {"completed": len(rows) == n_steps, "rows": rows, "latencies": latencies,
            "max_latency": max((x for x in latencies if x is not None), default=0),
            "passed": len(rows) == n_steps and all(x is not None and x <= 1 for x in latencies)}
