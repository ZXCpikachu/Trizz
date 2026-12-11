# Graph Report - triz  (2026-12-12)

## Corpus Check
- 80 files · ~75,003 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 15 file(s) not represented in the graph (top: .sqlite 12, (none) 1, .cmd 1)

## Summary
- 518 nodes · 1500 edges · 25 communities (17 shown, 8 thin omitted)
- Extraction: 81% EXTRACTED · 19% INFERRED · 0% AMBIGUOUS · INFERRED: 287 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `2d99752b`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- main.py
- Principle
- rule_editor.py
- matrix_review.py
- MainWindow
- database.py
- test_solution_measurements.py
- domain_repository.py
- workflow.py
- database.py
- analyze
- main.py
- triz-dss
- infrastructure/models.py
- PrincipleDialog
- solve
- measurements.py
- workflow.py
- sqlalchemy

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 49 edges
2. `create_database_engine()` - 44 edges
3. `migrate()` - 43 edges
4. `solve()` - 35 edges
5. `seed_principles()` - 35 edges
6. `analyze()` - 34 edges
7. `seed_expert_knowledge()` - 25 edges
8. `Principle` - 20 edges
9. `KnowledgeSource` - 18 edges
10. `ProductionRule` - 16 edges

## Surprising Connections (you probably didn't know these)
- `test_physical_contradiction_is_shown_in_window()` --calls--> `MainWindow`  [INFERRED]
  tests/test_contradictions.py → src/triz_dss/main.py
- `test_gui_all_zero_weights_and_restore()` --uses--> `MainWindow`  [INFERRED]
  tests/test_reweight.py → src/triz_dss/main.py
- `test_weight_changes_do_not_reanalyze()` --uses--> `MainWindow`  [INFERRED]
  tests/test_reweight.py → src/triz_dss/main.py
- `test_non_performance_goal_does_not_invent_performance_contradiction()` --calls--> `analyze()`  [INFERRED]
  tests/test_solution_measurements.py → src/triz_dss/engine/text.py
- `test_negated_and_multiple_explicit_goals_are_not_guessed()` --calls--> `analyze()`  [EXTRACTED]
  tests/test_text_constraints_flow.py → src/triz_dss/engine/text.py

## Import Cycles
- None detected.

## Communities (25 total, 8 thin omitted)

### Community 0 - "main.py"
Cohesion: 0.09
Nodes (7): textual_requirements(), missing_questions(), Question, SelectionTests, test_explanation_includes_known_context_and_actual_matrix_evidence(), test_explicit_goal_and_unknown_text_constraints(), test_negated_and_multiple_explicit_goals_are_not_guessed()

### Community 1 - "Principle"
Cohesion: 0.20
Nodes (12): Base, Principle, ProductionRule, SolutionTemplate, create_template(), delete_template(), list_templates(), update_template() (+4 more)

### Community 2 - "rule_editor.py"
Cohesion: 0.12
Nodes (5): create_rule(), delete_rule(), set_rule_enabled(), workbook_scenario_questions(), RuleDialog

### Community 3 - "matrix_review.py"
Cohesion: 0.09
Nodes (48): create_database_engine(), migrate(), load_expert_knowledge(), seed_expert_knowledge(), import_matrix(), lookup_matrix(), MatrixEntry, _coordinate() (+40 more)

### Community 4 - "MainWindow"
Cohesion: 0.10
Nodes (14): MainWindow, test_user_measurement_filters_only_selected_solution_and_can_be_cleared(), test_solution_window_explains_unchecked_limits(), test_ambiguous_domain_is_shown_for_user_selection(), test_analysis_window(), test_assessments_tab_tracks_current_task(), test_changing_task_clears_previous_answers(), test_conditional_recommendation_requires_answer() (+6 more)

### Community 5 - "database.py"
Cohesion: 0.15
Nodes (4): data_directory(), old_conditions(), test_upgrade_updates_only_unchanged_default_rules(), test_full_startup_initializes_isolated_database()

### Community 6 - "test_solution_measurements.py"
Cohesion: 0.21
Nodes (7): check_constraints(), ConstraintCheck, quantitative_requirements(), test_ambiguous_quantities_do_not_turn_into_solution_measurements(), test_explicit_preference_affects_rating_without_excluding_solution(), test_length_and_volume_use_distinct_units(), test_named_bounds_convert_units_and_preserve_unknown()

### Community 7 - "domain_repository.py"
Cohesion: 0.19
Nodes (13): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), seed_domains(), update_domain() (+5 more)

### Community 8 - "workflow.py"
Cohesion: 0.18
Nodes (7): ConstraintStatus, Truth, evaluate(), infer(), InferenceResult, invert(), RuleTests

### Community 9 - "database.py"
Cohesion: 0.10
Nodes (9): main(), normalize(), main(), read_academy(), read_foundation(), read_kaplan(), read_numbers(), read_tpu() (+1 more)

### Community 10 - "analyze"
Cohesion: 0.06
Nodes (29): AnalysisSession, Constraint, Contradiction, detect_general(), detect_physical(), classify_domains(), DomainCandidate, analyze() (+21 more)

### Community 11 - "main.py"
Cohesion: 0.08
Nodes (22): apply_overrides(), rank(), Rating, Recommendation, reweight(), Template, WorkflowResult, ApplicationSetting (+14 more)

### Community 19 - "infrastructure/models.py"
Cohesion: 0.23
Nodes (4): PrincipleReference, seed_principle_references(), test_principle_dialog_saves_user_description(), test_sourced_descriptions_preserve_user_data()

### Community 21 - "solve"
Cohesion: 0.21
Nodes (11): Requirement, solve(), test_constraint_truth_and_unknown(), test_mandatory_constraint_filters_only_confirmed_violation(), test_optional_constraint_changes_rating_without_filtering(), test_unknown_optional_constraint_does_not_claim_complete_score(), test_confirmed_empty_cell_does_not_change_rule_assessments(), test_new_expert_hypotheses_require_individual_confirmation() (+3 more)

### Community 22 - "measurements.py"
Cohesion: 0.23
Nodes (8): Measure, Bound, extract_quantities(), Quantity, test_comparison_negation_and_unit_prefixes(), test_extract_numbers_units_boundaries_and_original_offsets(), test_quantities_available_in_session(), test_unknown_direction_and_units_are_not_invented()

### Community 27 - "workflow.py"
Cohesion: 0.20
Nodes (6): Rule, RuleRepository, assess_principles(), PrincipleAssessment, _rule(), test_identical_recommendations_merge_without_losing_rule_trace()

### Community 29 - "sqlalchemy"
Cohesion: 0.13
Nodes (10): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), _conditions(), downgrade() (+2 more)

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 134 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **8 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MainWindow` connect `MainWindow` to `main.py`, `matrix_review.py`, `domain_repository.py`, `analyze`, `main.py`?**
  _High betweenness centrality (0.093) - this node is a cross-community bridge._
- **Are the 23 inferred relationships involving `MainWindow` (e.g. with `test_physical_contradiction_is_shown_in_window()` and `test_gui_edit_affects_application_analysis()`) actually correct?**
  _`MainWindow` has 23 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.09230769230769231 - nodes in this community are weakly interconnected._
- **Why does `analyze()` connect `analyze` to `main.py`, `MainWindow`, `measurements.py`, `domain_repository.py`?**
  _High betweenness centrality (0.086) - this node is a cross-community bridge._
- **Are the 31 inferred relationships involving `create_database_engine()` (e.g. with `test_gui_edit_affects_application_analysis()` and `test_seed_edit_and_classification_preserve_user_changes()`) actually correct?**
  _`create_database_engine()` has 31 INFERRED edges - model-reasoned connections that need verification._
- **Should `rule_editor.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12318840579710146 - nodes in this community are weakly interconnected._