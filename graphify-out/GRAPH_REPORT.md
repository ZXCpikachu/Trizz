# Graph Report - triz  (2026-12-11)

## Corpus Check
- 79 files · ~73,506 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: (none) 1, .0, Culture=neutral, PublicKeyToken=null 1)

## Summary
- 507 nodes · 1454 edges · 21 communities (14 shown, 7 thin omitted)
- Extraction: 83% EXTRACTED · 17% INFERRED · 0% AMBIGUOUS · INFERRED: 240 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `494f11bd`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- create_database_engine
- sqlalchemy
- analyze
- matrix_review.py
- MainWindow
- database.py
- solve
- domain_repository.py
- evaluate
- database.py
- text.py
- pytest
- triz-dss
- domains.py
- measurements.py

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 43 edges
2. `create_database_engine()` - 43 edges
3. `migrate()` - 42 edges
4. `solve()` - 35 edges
5. `analyze()` - 34 edges
6. `seed_principles()` - 34 edges
7. `seed_expert_knowledge()` - 24 edges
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
- `test_gui_edit_affects_application_analysis()` --uses--> `MainWindow`  [INFERRED]
  tests/test_domain_repository.py → src/triz_dss/main.py

## Import Cycles
- None detected.

## Communities (21 total, 7 thin omitted)

### Community 0 - "create_database_engine"
Cohesion: 0.11
Nodes (30): create_database_engine(), migrate(), load_expert_knowledge(), seed_expert_knowledge(), applicable_questions(), seed_parameters(), seed_principles(), main() (+22 more)

### Community 1 - "sqlalchemy"
Cohesion: 0.05
Nodes (29): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), _conditions(), downgrade() (+21 more)

### Community 2 - "analyze"
Cohesion: 0.20
Nodes (9): analyze(), test_general_contradiction_does_not_force_engineering_matrix(), test_multiple_physical_conflicts_in_separate_sentences(), test_negated_general_goal_is_not_treated_as_goal(), test_negated_or_alternative_physical_conditions_do_not_assert_conflict(), test_physical_contradiction_is_potential_and_keeps_evidence(), test_physical_contradiction_is_shown_in_window(), test_server_conflict_is_not_duplicated_as_general() (+1 more)

### Community 3 - "matrix_review.py"
Cohesion: 0.14
Nodes (20): import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), _Review, _Revision, seed_classical_matrix(), Base (+12 more)

### Community 4 - "MainWindow"
Cohesion: 0.07
Nodes (12): workbook_scenario_questions(), MainWindow, PrincipleDialog, test_user_measurement_filters_only_selected_solution_and_can_be_cleared(), test_solution_window_explains_unchecked_limits(), test_ambiguous_domain_is_shown_for_user_selection(), test_analysis_window(), test_changing_task_clears_previous_answers() (+4 more)

### Community 5 - "database.py"
Cohesion: 0.15
Nodes (4): data_directory(), old_conditions(), test_upgrade_updates_only_unchanged_default_rules(), test_full_startup_initializes_isolated_database()

### Community 6 - "solve"
Cohesion: 0.06
Nodes (35): Rule, RuleRepository, check_constraints(), ConstraintCheck, Requirement, textual_requirements(), rank(), Rating (+27 more)

### Community 7 - "domain_repository.py"
Cohesion: 0.19
Nodes (13): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), seed_domains(), update_domain() (+5 more)

### Community 8 - "evaluate"
Cohesion: 0.20
Nodes (6): Truth, evaluate(), infer(), InferenceResult, invert(), RuleTests

### Community 9 - "database.py"
Cohesion: 0.11
Nodes (13): load_workbook_lexicon(), test_ambiguous_objects_are_not_guessed(), test_negated_goal_is_not_assumed(), test_workbook_matches_extract_object_and_goal_without_confirming_rule(), main(), normalize(), main(), read_academy() (+5 more)

### Community 10 - "text.py"
Cohesion: 0.13
Nodes (10): AnalysisSession, Constraint, Contradiction, detect_general(), detect_physical(), _morphology(), Token, tokenize() (+2 more)

### Community 11 - "pytest"
Cohesion: 0.10
Nodes (13): apply_overrides(), missing_questions(), Question, ApplicationSetting, load_weights(), save_weights(), validate_weights(), SelectionTests (+5 more)

### Community 19 - "domains.py"
Cohesion: 0.22
Nodes (5): classify_domains(), DomainCandidate, test_ambiguous_domains_are_not_resolved_by_sort_order(), test_domain_from_morphological_forms(), test_repetition_does_not_inflate_evidence()

### Community 22 - "measurements.py"
Cohesion: 0.14
Nodes (15): ConstraintStatus, Measure, quantitative_requirements(), Bound, extract_quantities(), Quantity, test_comparison_negation_and_unit_prefixes(), test_extract_numbers_units_boundaries_and_original_offsets() (+7 more)

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 132 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **7 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MainWindow` connect `MainWindow` to `create_database_engine`, `analyze`, `solve`, `domain_repository.py`, `pytest`?**
  _High betweenness centrality (0.091) - this node is a cross-community bridge._
- **Are the 20 inferred relationships involving `MainWindow` (e.g. with `test_physical_contradiction_is_shown_in_window()` and `test_gui_edit_affects_application_analysis()`) actually correct?**
  _`MainWindow` has 20 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `create_database_engine` be split into smaller, more focused modules?**
  _Cohesion score 0.11372549019607843 - nodes in this community are weakly interconnected._
- **Why does `analyze()` connect `analyze` to `MainWindow`, `solve`, `domain_repository.py`, `database.py`, `text.py`, `pytest`, `domains.py`, `measurements.py`?**
  _High betweenness centrality (0.086) - this node is a cross-community bridge._
- **Are the 30 inferred relationships involving `create_database_engine()` (e.g. with `test_gui_edit_affects_application_analysis()` and `test_seed_edit_and_classification_preserve_user_changes()`) actually correct?**
  _`create_database_engine()` has 30 INFERRED edges - model-reasoned connections that need verification._
- **Should `sqlalchemy` be split into smaller, more focused modules?**
  _Cohesion score 0.05434173669467787 - nodes in this community are weakly interconnected._