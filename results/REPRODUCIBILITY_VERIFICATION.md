# Reproducibility verification

Status: **PASS**

Passed checks: **46/46**

The verification starts from the frozen de-identified manuscript inputs. It checks the input manifest, cohort accounting, document-aggregation results, archetype selection, candidate coverage, partial-identification algebra, cross-context ordering, outcome independence, and the disclosure boundary.

## Check table

| Check | Actual | Expected | Pass |
|---|---:|---:|:---:|
| event_n | 3869 | 3869 | yes |
| report_n | 1402 | 1402 | yes |
| facility_n | 1301 | 1301 | yes |
| plan_linked_event_n | 1015 | 1015 | yes |
| candidate_event_partition | 0 | 0 | yes |
| candidate_outcome_independence | False | False | yes |
| reported_inflated_report_n | 208 | 208 | yes |
| evaluable_inflated_report_n | 179 | 179 | yes |
| reported_pseudo_n | 363 | 363 | yes |
| reported_pseudo_denominator | 5479 | 5479 | yes |
| evaluable_pseudo_n | 326 | 326 | yes |
| evaluable_pseudo_denominator | 5178 | 5178 | yes |
| required_opportunity_n | 12378 | 12378 | yes |
| reported_given_required_n | 8225 | 8225 | yes |
| evaluable_given_required_n | 5222 | 5222 | yes |
| evaluable_given_required_fraction | 0.4218775246404912 | 0.4218775246404912 | yes |
| planned_selected_k | 4 | 4 | yes |
| planned_bootstrap_ari | 0.7286213213259944 | 0.7286213213259944 | yes |
| planned_heldout_ari | 0.7646869551985518 | 0.7646869551985518 | yes |
| reported_selected_k | 8 | 8 | yes |
| reported_bootstrap_ari | 0.6018106203524464 | 0.6018106203524464 | yes |
| reported_heldout_ari | 0.591340084482358 | 0.591340084482358 | yes |
| evaluable_selected_k | 9 | 9 | yes |
| evaluable_bootstrap_ari | 0.7644749653884505 | 0.7644749653884505 | yes |
| evaluable_heldout_ari | 0.787185407082846 | 0.787185407082846 | yes |
| archetype_bootstrap_resample_retention | 660/660; skipped=0 | 660/660; skipped=0 | yes |
| candidate_n | 15 | 15 | yes |
| zero_min_candidate_n | 14 | 14 | yes |
| overall_E_min | 0.2597570431636081 | 0.2597570431636081 | yes |
| overall_E_max | 0.6063582321013181 | 0.6063582321013181 | yes |
| ph_worst_context_min_E | 0.1428571428571428 | 0.1428571428571428 | yes |
| spearman_rho_1 | 0.9510105869465038 | 0.9510105869465038 | yes |
| spearman_rho_2 | 0.4225771273642583 | 0.4225771273642583 | yes |
| spearman_rho_3 | 0.2973093626895344 | 0.2973093626895344 | yes |
| spearman_rho_4 | 0.4330127018922192 | 0.4330127018922192 | yes |
| width_min | 0.3972602739726027 | 0.3972602739726027 | yes |
| width_max | 0.7273197208581028 | 0.7273197208581028 | yes |
| width_median | 0.6619281468079607 | 0.6619281468079607 | yes |
| all_pair_n | 1185 | 1185 | yes |
| estimable_nontie_pair_n | 862 | 862 | yes |
| ordering_unidentified_n | 861 | 861 | yes |
| major_n20_nontie_pair_n | 744 | 744 | yes |
| major_n20_unidentified_n | 743 | 743 | yes |
| opposite_direction_n | 0 | 0 | yes |
| sensitivity_endpoints_present | True | True | yes |
| privacy_scan | 0 | 0 | yes |
