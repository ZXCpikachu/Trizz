# Graph Report - triz  (2026-12-11)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 503 nodes · 1441 edges · 29 communities (19 shown, 10 thin omitted)
- Extraction: 84% EXTRACTED · 16% INFERRED · 0% AMBIGUOUS · INFERRED: 232 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `b4a65b49`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- create_database_engine
- rule_editor.py
- analyze
- matrix_review.py
- MainWindow
- sqlalchemy
- solve
- domain_repository.py
- evaluate
- database.py
- domain/models.py
- pytest
- triz-dss
- reweight
- typing
- constraints.py
- measurements.py
- rule_editor.py
- database.py
- infrastructure/models.py
- workflow.py
- PrincipleDialog
- 0007_server_goal.py

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 43 edges
2. `create_database_engine()` - 42 edges
3. `migrate()` - 41 edges
4. `analyze()` - 34 edges
5. `solve()` - 34 edges
6. `seed_principles()` - 33 edges
7. `seed_expert_knowledge()` - 23 edges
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
- `test_migration_and_matrix_import()` --uses--> `Principle`  [INFERRED]
  tests/test_database.py → src/triz_dss/infrastructure/models.py
- `test_seed_is_idempotent_and_preserves_changes()` --uses--> `Principle`  [INFERRED]
  tests/test_database.py → src/triz_dss/infrastructure/models.py

## Import Cycles
- None detected.

## Communities (29 total, 10 thin omitted)

### Community 0 - "create_database_engine"
Cohesion: 0.11
Nodes (29): create_database_engine(), migrate(), seed_domains(), load_expert_knowledge(), seed_expert_knowledge(), applicable_questions(), seed_principles(), main() (+21 more)

### Community 1 - "rule_editor.py"
Cohesion: 0.18
Nodes (10): Base, Principle, ProductionRule, SolutionTemplate, create_template(), delete_template(), list_templates(), update_template() (+2 more)

### Community 2 - "analyze"
Cohesion: 0.06
Nodes (27): Constraint, Contradiction, detect_general(), detect_physical(), classify_domains(), DomainCandidate, analyze(), _morphology() (+19 more)

### Community 3 - "matrix_review.py"
Cohesion: 0.14
Nodes (23): import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), _Review, _Revision, seed_classical_matrix(), KnowledgeSource (+15 more)

### Community 4 - "MainWindow"
Cohesion: 0.10
Nodes (12): AnalysisSession, workbook_scenario_questions(), MainWindow, test_user_measurement_filters_only_selected_solution_and_can_be_cleared(), test_solution_window_explains_unchecked_limits(), test_ambiguous_domain_is_shown_for_user_selection(), test_analysis_window(), test_changing_task_clears_previous_answers() (+4 more)

### Community 5 - "sqlalchemy"
Cohesion: 0.15
Nodes (6): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade()

### Community 6 - "solve"
Cohesion: 0.18
Nodes (11): Requirement, solve(), test_constraint_truth_and_unknown(), test_mandatory_constraint_filters_only_confirmed_violation(), test_optional_constraint_changes_rating_without_filtering(), test_unknown_optional_constraint_does_not_claim_complete_score(), test_confirmed_empty_cell_does_not_change_rule_assessments(), test_new_expert_hypotheses_require_individual_confirmation() (+3 more)

### Community 7 - "domain_repository.py"
Cohesion: 0.20
Nodes (11): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), update_domain(), Domain (+3 more)

### Community 8 - "evaluate"
Cohesion: 0.23
Nodes (8): Rule, Truth, evaluate(), infer(), InferenceResult, invert(), _rule(), RuleTests

### Community 9 - "database.py"
Cohesion: 0.18
Nodes (9): main(), normalize(), main(), read_academy(), read_foundation(), read_kaplan(), read_numbers(), read_tpu() (+1 more)

### Community 11 - "pytest"
Cohesion: 0.13
Nodes (10): apply_overrides(), ApplicationSetting, load_weights(), save_weights(), validate_weights(), test_unknown_override_rejected(), test_user_overrides_are_isolated_and_take_priority(), test_corrupt_saved_weights_fall_back_without_overwrite() (+2 more)

### Community 19 - "reweight"
Cohesion: 0.18
Nodes (12): rank(), Rating, Recommendation, reweight(), Template, WorkflowResult, RankingTests, test_all_zero_weights_rejected_even_without_recommendations() (+4 more)

### Community 20 - "typing"
Cohesion: 0.22
Nodes (3): missing_questions(), Question, SelectionTests

### Community 21 - "constraints.py"
Cohesion: 0.16
Nodes (7): check_constraints(), ConstraintCheck, textual_requirements(), test_explanation_includes_known_context_and_actual_matrix_evidence(), test_explicit_goal_and_unknown_text_constraints(), test_identical_recommendations_merge_without_losing_rule_trace(), test_negated_and_multiple_explicit_goals_are_not_guessed()

### Community 22 - "measurements.py"
Cohesion: 0.15
Nodes (13): Measure, quantitative_requirements(), Bound, extract_quantities(), Quantity, test_comparison_negation_and_unit_prefixes(), test_extract_numbers_units_boundaries_and_original_offsets(), test_quantities_available_in_session() (+5 more)

### Community 23 - "rule_editor.py"
Cohesion: 0.15
Nodes (4): create_rule(), delete_rule(), set_rule_enabled(), RuleDialog

### Community 24 - "database.py"
Cohesion: 0.15
Nodes (4): data_directory(), old_conditions(), test_upgrade_updates_only_unchanged_default_rules(), test_full_startup_initializes_isolated_database()

### Community 25 - "infrastructure/models.py"
Cohesion: 0.30
Nodes (4): PrincipleReference, seed_principle_references(), test_principle_dialog_saves_user_description(), test_sourced_descriptions_preserve_user_data()

### Community 28 - "0007_server_goal.py"
Cohesion: 0.70
Nodes (4): _conditions(), downgrade(), _rewrite(), upgrade()

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 130 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **10 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MainWindow` connect `MainWindow` to `create_database_engine`, `reweight`, `analyze`, `pytest`?**
  _High betweenness centrality (0.089) - this node is a cross-community bridge._
- **Are the 20 inferred relationships involving `MainWindow` (e.g. with `test_physical_contradiction_is_shown_in_window()` and `test_gui_edit_affects_application_analysis()`) actually correct?**
  _`MainWindow` has 20 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `create_database_engine` be split into smaller, more focused modules?**
  _Cohesion score 0.11346938775510204 - nodes in this community are weakly interconnected._
- **Why does `analyze()` connect `analyze` to `MainWindow`, `domain_repository.py`, `database.py`, `pytest`, `constraints.py`, `measurements.py`?**
  _High betweenness centrality (0.086) - this node is a cross-community bridge._
- **Are the 29 inferred relationships involving `create_database_engine()` (e.g. with `test_gui_edit_affects_application_analysis()` and `test_seed_edit_and_classification_preserve_user_changes()`) actually correct?**
  _`create_database_engine()` has 29 INFERRED edges - model-reasoned connections that need verification._
- **Should `analyze` be split into smaller, more focused modules?**
  _Cohesion score 0.05961426066627703 - nodes in this community are weakly interconnected._