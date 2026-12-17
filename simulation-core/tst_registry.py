"""DOC-02 test-hook registry: every ``TST-*`` id cited in the specification -> the pytest functions that exercise it.

Each entry is ``(status, [(test_file_stem, name_substring), ...], note)`` where the substring must occur in at least one
``def test_*`` of ``tests/test_<stem>.py`` (checked by ``tests/test_tst_registry.py``).  Status:
  covered  the worked examples / properties the document attaches to the id are reproduced by those tests;
  partial  the logic is covered but the document's id also needs data or an environment that is not available here;
  gap      no test (the note says why).
The mapping is by CONTENT (the tests were written per worked example), not by a naming convention, which is why only a
fraction of the ids occur literally in the test files.
"""

from __future__ import annotations

TST_REGISTRY: dict[str, tuple[str, list[tuple[str, str]], str]] = {
    # ---- unit tests ------------------------------------------------------------------------------------------
    "TST-UNIT-02": ("covered", [("centrality", "standard_brandes"), ("percolation", "critical_fraction_table")], "Brandes vs exact counts; k-core example"),
    "TST-UNIT-03": ("covered", [("lwr_ctm", "golden_four_cell_table"), ("lwr_ctm", "flux_shape_demand_supply_godunov"), ("lwr_ctm", "triangular_fd_calc_parameters"), ("node_model", "doc_table_merge_cases"), ("node_model", "doc_table_two_in_two_out"), ("traffic_kpis", "vsp_examples_of_the_document")], "FD, Godunov flux, 4-cell golden case, SS3.4 junction table, SS3.9 VSP"),
    "TST-UNIT-04": ("covered", [("microscopic", "converges_to_the_equilibrium_gap"), ("microzone", "permission_is_granted_in_position_order")], "IDM equilibrium, zone permission"),
    "TST-UNIT-05": ("covered", [("traffic_equilibrium", "two_route_ue_frank_wolfe_matches_spec"), ("traffic_equilibrium", "two_route_msa_2000_rounds"), ("asg_epoch", "converges_to_user_equilibrium_within_the_asg_gap_budget")], "BPR, UE, MSA, Frank-Wolfe, SS4.2 quasi-dynamic ASG"),
    "TST-UNIT-06": ("covered", [("signals", "webster_optimal_cycle_and_greens_match_the_doc_example"), ("signals", "max_pressure_phase_matches_the_doc_example")], "Webster, max-pressure, green wave"),
    "TST-UNIT-07": ("covered", [("spec_hydrology", "scs_cn_doc_table"), ("spec_hydrology", "idf_alternating_block_example"), ("spec_hydrology", "streeter_phelps_doc_example")], "rain forcing, SCS-CN, Streeter-Phelps"),
    "TST-UNIT-08": ("covered", [("powergrid_impact", "depth_curve_table"), ("powergrid_impact", "hysteresis_table_from_the_doc"), ("powergrid_impact", "cascade_table_from_the_doc"), ("hazard_impact", "pump_outage_acts_one_step_late"), ("hazard_impact", "traction_outage_waits_for_the_ups_then_snaps_to_the_next_boundary")], "impact curve, hysteresis, cascade, SS8.6 hazard mapping"),
    "TST-UNIT-09": ("covered", [("viability", "safe_horizon_is_twelve_steps_from_090"), ("resilience", "")], "N*=12; R_comp = 0.898437"),
    "TST-UNIT-14": ("covered", [("invariant_gate", "inv10_units"), ("airquality", "road_emission_bridge_units")], "unit labels at module boundaries"),
    "TST-UNIT-15": ("covered", [("ai_hooks", "hook_table_and_traceability"), ("shield", "")], "action space and the seven shield checks"),
    "TST-UNIT-16": ("covered", [("metro_demand", "furness_reproduces_the_doc_example_in_13_iterations")], "IPF/Furness"),
    "TST-UNIT-17": ("covered", [("metro_demand", "batch_queue_doc_example"), ("metro_demand", "dwell_time_doc_example"), ("metro_demand", "line_cascade_doc_example"), ("metro_demand", "logit_doc_example"), ("metro_ops", "frequency_milp_reproduces_the_document_example"), ("metro_ops", "kpi14_batch_on_the_unstable_document_queue")], "dwell, batch queue, logit, cascade, SS6.6 MILP, SS6.4 KPI-14"),
    "TST-UNIT-18": ("covered", [("optimize_uq", "pid_with_clamping_matches_spec_table"), ("mpc", "lp_reproduces_the_document_example_cost_and_peak"), ("nsga2", "schaffer_front_and_hypervolume_against_the_document")], "PID, SPSA, LP, MPC, NSGA-II"),
    # ---- manufactured / closed-form solutions ---------------------------------------------------------------------
    "TST-MMS-01": ("covered", [("mms", "lwr_godunov_first_order_on_smooth_subcritical_solution"), ("lwr_ctm", "rankine_hugoniot_shock_30_to_140")], "LWR Rankine-Hugoniot / Godunov"),
    "TST-MMS-02": ("covered", [("lwr_ctm", "greenshields_rarefaction_fan_is_exact"), ("lwr_ctm", "riemann_wave_table")], "exact Riemann solutions"),
    "TST-MMS-03": ("covered", [("spec_hydrology", "steady_state_excess_depth_is_the_manning_normal_depth")], "Manning normal depth"),
    "TST-MMS-04": ("covered", [("spec_hydrology", "scs_cn_doc_table"), ("spec_hydrology", "scs_cn_derivative_is_in_zero_one")], "SCS-CN closed form"),
    "TST-MMS-05": ("covered", [("traffic_equilibrium", "pigou_ue_so_poa_and_toll"), ("traffic_equilibrium", "poa_bound_table")], "Pigou, PoA"),
    "TST-MMS-06": ("covered", [("traffic_equilibrium", "braess_without_and_with_shortcut"), ("traffic_equilibrium", "braess_so_matches_closed_form_for_general_n")], "Braess"),
    "TST-MMS-07": ("covered", [("metro_demand", "erlang_c_doc_example")], "Erlang-C"),
    "TST-MMS-08": ("covered", [("signals", "webster_optimal_cycle_and_greens_match_the_doc_example"), ("signals", "webster_cycle_is_within_one_percent_of_the_numeric_optimum")], "Webster"),
    "TST-MMS-09": ("covered", [("traffic_equilibrium", "two_route_ue_frank_wolfe_matches_spec")], "two-route UE closed form"),
    "TST-MMS-10": ("covered", [("metro_demand", "erlang_c_with_one_server_is_mm1_and_littles_law_holds")], "M/M/1 and Little's law"),
    # ---- convergence -----------------------------------------------------------------------------------------------
    "TST-CONV-01": ("covered", [("lwr_ctm", "shock_aligned_converges_with_order_one"), ("lwr_ctm", "unaligned_discontinuities_have_wildly_varying_pairwise_orders"), ("optimize_uq", "p_fit_and_p_obs_match_document_table")], "p_fit vs p_obs, >= 4 grids"),
    "TST-CONV-02": ("covered", [("coupling", "lie_is_first_order_and_strang_second_order"), ("optimize_uq", "convergence_gate_pass_fail_rule")], "splitting order; convergence gate"),
    "TST-CONV-03": ("covered", [("traffic_equilibrium", "algorithms_agree_and_gap_is_nonnegative"), ("traffic_equilibrium", "determinism_and_iteration_limit_is_reported_not_hidden")], "relative-gap convergence"),
    "TST-CONV-04": ("covered", [("uq", "convergence_slope_gate_tst_conv_04"), ("percolation", "")], "1/sqrt(N) slope; ER percolation within 3 SE"),
    # ---- determinism -----------------------------------------------------------------------------------------------
    "TST-DET-01": ("covered", [("traffic_equilibrium", "enumerate_paths_braess_and_determinism"), ("coupling", "engine_is_deterministic_and_hash_chained")], "same triple -> same hash"),
    "TST-DET-02": ("covered", [("nsga2", "same_seed_is_bitwise_identical_and_other_seeds_differ"), ("microzone", "identical_seed_gives_bit_identical_state_and_other_seeds_differ")], "seeded reproducibility"),
    "TST-DET-04": ("covered", [("uq", "spawned_streams_are_independent_and_prefix_stable"), ("centrality", "streams_are_independent")], "keyed streams independent of worker count"),
    "TST-DET-05": ("covered", [("invariant_gate", "inv13_bit_exact_first_divergent_step_and_cross_platform_kpis")], "cross-platform KPI rtol 1e-9 (rule only: one platform here)"),
    # ---- golden cases ----------------------------------------------------------------------------------------------
    "TST-GOLD-01": ("covered", [("traffic_equilibrium", "braess_without_and_with_shortcut")], "Braess 80 vs 65"),
    "TST-GOLD-02": ("covered", [("lwr_ctm", "golden_four_cell_table"), ("lwr_ctm", "golden_case_invariants_reported_by_production_code"), ("signals", "delay_sweep_matches_the_doc_table")], "4-cell CTM golden case"),
    "TST-GOLD-03": ("covered", [("spec_hydrology", "flood_lite_golden_three_cell_case_reproduces_the_doc_table")], "3-cell flood golden case"),
    "TST-GOLD-05": ("covered", [("invariant_gate", "inv19_document_table"), ("invariant_gate", "inv20_document_cases")], "three-node multi-sector frame"),
    "TST-GOLD-06": ("covered", [("invariant_gate", "inv15_continuity_and_head_consistency"), ("sectorinv", "inv15_r1_refinement_schedule_and_escalation")], "single-pressure-level hydraulics"),
    # ---- invariants (one-to-one) ---------------------------------------------------------------------------------------
    "TST-INV-01": ("covered", [("invariant_gate", "inv01_conservation_threshold_is_relative"), ("invariant_gate", "F1_leaky_interfaces_only_inv01_red")], "conservation"),
    "TST-INV-02": ("covered", [("invariant_gate", "inv02_cfl_hard_and_design_limits")], "CFL"),
    "TST-INV-03": ("covered", [("invariant_gate", "inv03_component_budgets_and_total")], "error budget"),
    "TST-INV-04": ("covered", [("invariant_gate", "inv04_causality_clauses"), ("coupling", "event_ordering_by_time_priority_seq")], "causality"),
    "TST-INV-05": ("covered", [("invariant_gate", "inv05_document_example_is_level_1"), ("invariant_gate", "inv05_green_spike_and_memory_levels")], "compute-budget gate logic"),
    "TST-INV-06": ("covered", [("invariant_gate", "inv06_density_is_relative_to_capacity_and_origin_queues_are_unbounded")], "density bound"),
    "TST-INV-07": ("covered", [("invariant_gate", "inv07_link_and_node_flux_bounds")], "flux bounds"),
    "TST-INV-08": ("covered", [("invariant_gate", "inv08_water_volume_with_pumps_and_boundary_outflow"), ("flood2d", "budget_closes_with_rain_infiltration_and_drainage")], "water volume"),
    "TST-INV-09": ("covered", [("invariant_gate", "inv09_finite_nonneg_bounds_and_reported_clipping"), ("invariants_legacy", "finite_nonneg")], "finite and non-negative"),
    "TST-INV-10": ("covered", [("invariant_gate", "inv10_units_label_dimension_and_scale")], "units"),
    "TST-INV-11": ("covered", [("invariant_gate", "inv11_passenger_conservation")], "passenger conservation"),
    "TST-INV-12": ("covered", [("invariant_gate", "inv12_assignment_od_sum_nodes_and_nonnegativity")], "assignment conservation"),
    "TST-INV-13": ("covered", [("invariant_gate", "inv13_bit_exact_first_divergent_step_and_cross_platform_kpis"), ("invariant_gate", "hash_chain_is_deterministic_order_sensitive_and_rejects_sets")], "determinism hash chain"),
    "TST-INV-14": ("covered", [("invariant_gate", "inv14_single_writer")], "single writer"),
    "TST-INV-15": ("covered", [("invariant_gate", "inv15_continuity_and_head_consistency")], "hydraulics"),
    "TST-INV-16": ("covered", [("invariant_gate", "inv16_stock_balance_and_bounds")], "stock balance"),
    "TST-INV-17": ("covered", [("invariant_gate", "inv17_compartments_system_balance_and_evacuation")], "compartments"),
    "TST-INV-18": ("covered", [("invariant_gate", "lognormal_fragility_and_inv18_monotone_damage")], "service damage"),
    "TST-INV-19": ("covered", [("invariant_gate", "inv19_document_table"), ("interdependent", "fixed_point_equation_and_first_order_jump")], "IO stability"),
    "TST-INV-20": ("covered", [("invariant_gate", "inv20_document_cases"), ("invariant_gate", "inv20_back_edge_without_cycle_is_still_red_and_validation")], "same-step acyclicity"),
    # ---- validation ---------------------------------------------------------------------------------------------------
    "TST-VAL-01": ("partial", [("metrics_validation", "gate_accepts_a_good_fit_and_rejects_biased_total"), ("calibration", "calibrate_screens_identifies_fits_and_validates_once")], "gates reproduced on synthetic data; no Hanoi observations (ASM-12)"),
    "TST-VAL-02": ("partial", [("metrics_validation", "geh_acceptance_example_fails_although_total_passes"), ("metrics_validation", "secondary_flow_bands")], "GEH gate on the document example; no real counts"),
    "TST-VAL-03": ("partial", [("metrics_validation", "depth_series_example"), ("metrics_validation", "contingency_scores_document_example")], "flood metrics on the document example; no observed depths"),
    "TST-VAL-04": ("partial", [("metrics_validation", "wmape_handles_zero_references_mape_does_not")], "wMAPE; ridership data (DAT-OBS-06) not available"),
    "TST-VAL-05": ("covered", [("uq", "rank_stability_tst_val_05")], "Sobol rank stability"),
    "TST-VAL-06": ("covered", [("calibration", "posterior_predictive_pvalue_flags_the_tails")], "posterior predictive check"),
    "TST-VAL-07": ("covered", [("conformal", "beta_coverage_table_of_the_document"), ("conformal", "aci_guarantee_bound_values"), ("conformal", "inf_rate_monitor_and_decision_gate")], "conformal coverage, ACI, INF flag"),
    "TST-VAL-08": ("covered", [("shallowwater", "lake_at_rest_is_preserved_on_variable_bed"), ("powergrid_impact", "dc_power_flow_doc_example"), ("airquality", "point_source_doc_examples"), ("cascade_network", "")], "analytic benchmarks"),
    # ---- coupling / integration / constraint ------------------------------------------------------------------------------
    "TST-INT-07": ("partial", [("multirate_checked", "flood_coupled_run_tracks_the_one_shot_pipeline"), ("powergrid_impact", "flooded_road_length_kpi07_counts_overlap_of_cells_above_threshold")], "HYD->IMP->TRF pieces are tested separately plus the two-rate run; no single end-to-end depth->capacity->assignment test"),
    "TST-CON-05": ("covered", [("invariant_gate", "inv10_units_label_dimension_and_scale")], "unit consistency at module boundaries"),
    # ---- performance -------------------------------------------------------------------------------------------------------
    "TST-PERF-02": ("gap", [("invariant_gate", "inv05_green_spike_and_memory_levels")], "wall-clock budget needs the ASM-10 reference machine; only the gate logic is tested"),
    "TST-PERF-03": ("gap", [("invariant_gate", "inv05_document_example_is_level_1")], "degrade-level selection tested on numbers, not on a measured run"),
    # ---- AI -------------------------------------------------------------------------------------------------------------------
    "TST-AI-01": ("covered", [("ai_hooks", "tst_ai_01_matrix_blocks_every_red_case_and_no_green_case")], "shield blocks every red case"),
    "TST-AI-02": ("covered", [("ai_hooks", "tst_ai_02_injected_faults_never_stop_the_run"), ("ai_hooks", "shield_rejections_fall_back_to_pi0_without_stopping")], "fallback pi0"),
    "TST-AI-03": ("covered", [("cortex", "each_condition_of_the_decision_rule_can_fail_independently"), ("cortex", "ablation_decision_keeps_a5_then_a2_then_a0")], "ablation decision rule"),
    "TST-AI-07": ("covered", [("explain", "explain_top_n_produces_a_complete_resolvable_record"), ("explain", "linucb_terms_add_up_to_the_mean_and_the_score_is_mean_plus_bonus")], "explanations with resolvable evidence"),
    "TST-AI-08": ("covered", [("ai_hooks", "tst_ai_08_floor_blocks_at_chi5_and_a_missing_pack_masks_its_levers")], "service floor and lever mask"),
    "TST-AI-09": ("covered", [("rgcn", "permutation_equivariance"), ("rgcn", "absent_package_and_empty_neighbourhoods")], "graph encoder equivariance"),
    # ---- documentation -----------------------------------------------------------------------------------------------------------
    "TST-DOC-03": ("covered", [("docgate", "")], "id/markdown lint gate"),
}
