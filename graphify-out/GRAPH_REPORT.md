# Graph Report - triz  (2026-12-11)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 477 nodes · 1358 edges · 23 communities (16 shown, 7 thin omitted)
- Extraction: 84% EXTRACTED · 16% INFERRED · 0% AMBIGUOUS · INFERRED: 218 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `8c89bc98`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- create_database_engine
- sqlalchemy
- analyze
- matrix_review.py
- MainWindow
- database.py
- workflow.py
- domain_repository.py
- PrincipleDialog
- database.py
- quantities.py
- pytest
- triz-dss
- text.py
- domains.py
- workbook_data.py
- tokenize

## God Nodes (most connected - your core abstractions)
1. `create_database_engine()` - 42 edges
2. `migrate()` - 41 edges
3. `MainWindow` - 40 edges
4. `seed_principles()` - 33 edges
5. `analyze()` - 31 edges
6. `solve()` - 29 edges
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

## Communities (23 total, 7 thin omitted)

### Community 0 - "create_database_engine"
Cohesion: 0.08
Nodes (30): create_database_engine(), migrate(), load_expert_knowledge(), seed_expert_knowledge(), applicable_questions(), create_rule(), delete_rule(), set_rule_enabled() (+22 more)

### Community 1 - "sqlalchemy"
Cohesion: 0.08
Nodes (22): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), _conditions(), downgrade() (+14 more)

### Community 2 - "analyze"
Cohesion: 0.18
Nodes (10): AnalysisSession, analyze(), test_general_contradiction_does_not_force_engineering_matrix(), test_multiple_physical_conflicts_in_separate_sentences(), test_negated_general_goal_is_not_treated_as_goal(), test_negated_or_alternative_physical_conditions_do_not_assert_conflict(), test_physical_contradiction_is_potential_and_keeps_evidence(), test_physical_contradiction_is_shown_in_window() (+2 more)

### Community 3 - "matrix_review.py"
Cohesion: 0.14
Nodes (23): import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), _Review, _Revision, seed_classical_matrix(), KnowledgeSource (+15 more)

### Community 4 - "MainWindow"
Cohesion: 0.13
Nodes (8): MainWindow, test_ambiguous_domain_is_shown_for_user_selection(), test_analysis_window(), test_changing_task_clears_previous_answers(), test_conditional_recommendation_requires_answer(), test_manual_correction_changes_recommendations_and_missing_questions(), test_new_task_clears_previous_answers(), test_server_optimization_requires_explicit_goal()

### Community 5 - "database.py"
Cohesion: 0.15
Nodes (4): data_directory(), old_conditions(), test_upgrade_updates_only_unchanged_default_rules(), test_full_startup_initializes_isolated_database()

### Community 6 - "workflow.py"
Cohesion: 0.05
Nodes (40): ConstraintStatus, Rule, RuleRepository, Truth, check_constraints(), ConstraintCheck, Requirement, missing_questions() (+32 more)

### Community 7 - "domain_repository.py"
Cohesion: 0.14
Nodes (13): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), seed_domains(), update_domain() (+5 more)

### Community 8 - "PrincipleDialog"
Cohesion: 0.18
Nodes (5): PrincipleReference, seed_principle_references(), PrincipleDialog, test_principle_dialog_saves_user_description(), test_sourced_descriptions_preserve_user_data()

### Community 9 - "database.py"
Cohesion: 0.18
Nodes (9): main(), normalize(), main(), read_academy(), read_foundation(), read_kaplan(), read_numbers(), read_tpu() (+1 more)

### Community 10 - "quantities.py"
Cohesion: 0.28
Nodes (7): Bound, extract_quantities(), Quantity, test_comparison_negation_and_unit_prefixes(), test_extract_numbers_units_boundaries_and_original_offsets(), test_quantities_available_in_session(), test_unknown_direction_and_units_are_not_invented()

### Community 11 - "pytest"
Cohesion: 0.14
Nodes (10): apply_overrides(), ApplicationSetting, load_weights(), save_weights(), validate_weights(), test_unknown_override_rejected(), test_user_overrides_are_isolated_and_take_priority(), test_corrupt_saved_weights_fall_back_without_overwrite() (+2 more)

### Community 19 - "text.py"
Cohesion: 0.23
Nodes (5): Constraint, Contradiction, detect_general(), detect_physical(), _morphology()

### Community 20 - "domains.py"
Cohesion: 0.22
Nodes (5): classify_domains(), DomainCandidate, test_ambiguous_domains_are_not_resolved_by_sort_order(), test_domain_from_morphological_forms(), test_repetition_does_not_inflate_evidence()

### Community 21 - "workbook_data.py"
Cohesion: 0.24
Nodes (4): load_workbook_lexicon(), test_ambiguous_objects_are_not_guessed(), test_negated_goal_is_not_assumed(), test_workbook_matches_extract_object_and_goal_without_confirming_rule()

### Community 22 - "tokenize"
Cohesion: 0.28
Nodes (4): Token, tokenize(), _lemmas(), match_workbook_lexicon()

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 122 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **7 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `analyze()` connect `analyze` to `domain_repository.py`, `database.py`, `quantities.py`, `text.py`, `domains.py`, `workbook_data.py`, `tokenize`?**
  _High betweenness centrality (0.089) - this node is a cross-community bridge._
- **Are the 29 inferred relationships involving `create_database_engine()` (e.g. with `test_gui_edit_affects_application_analysis()` and `test_seed_edit_and_classification_preserve_user_changes()`) actually correct?**
  _`create_database_engine()` has 29 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `create_database_engine` be split into smaller, more focused modules?**
  _Cohesion score 0.07987711213517665 - nodes in this community are weakly interconnected._
- **Why does `MainWindow` connect `MainWindow` to `create_database_engine`, `analyze`, `workflow.py`, `domain_repository.py`, `PrincipleDialog`, `pytest`?**
  _High betweenness centrality (0.085) - this node is a cross-community bridge._
- **Are the 29 inferred relationships involving `migrate()` (e.g. with `test_gui_edit_affects_application_analysis()` and `test_seed_edit_and_classification_preserve_user_changes()`) actually correct?**
  _`migrate()` has 29 INFERRED edges - model-reasoned connections that need verification._
- **Should `sqlalchemy` be split into smaller, more focused modules?**
  _Cohesion score 0.0780399274047187 - nodes in this community are weakly interconnected._