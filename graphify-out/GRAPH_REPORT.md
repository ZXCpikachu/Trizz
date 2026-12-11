# Graph Report - triz  (2026-12-11)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 405 nodes · 1121 edges · 16 communities (9 shown, 7 thin omitted)
- Extraction: 84% EXTRACTED · 16% INFERRED · 0% AMBIGUOUS · INFERRED: 180 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `794042be`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- main.py
- create_database_engine
- domain/models.py
- questions.py
- MainWindow
- sqlalchemy
- workflow.py
- domain_repository.py
- main.py
- triz-dss

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 37 edges
2. `create_database_engine()` - 32 edges
3. `migrate()` - 31 edges
4. `analyze()` - 26 edges
5. `solve()` - 25 edges
6. `Principle` - 23 edges
7. `seed_principles()` - 23 edges
8. `ProductionRule` - 21 edges
9. `SolutionTemplate` - 20 edges
10. `seed_expert_knowledge()` - 17 edges

## Surprising Connections (you probably didn't know these)
- `test_physical_contradiction_is_shown_in_window()` --calls--> `MainWindow`  [INFERRED]
  tests/test_contradictions.py → src/triz_dss/main.py
- `test_gui_all_zero_weights_and_restore()` --uses--> `MainWindow`  [INFERRED]
  tests/test_reweight.py → src/triz_dss/main.py
- `test_weight_changes_do_not_reanalyze()` --uses--> `MainWindow`  [INFERRED]
  tests/test_reweight.py → src/triz_dss/main.py
- `test_upgrade_updates_only_unchanged_default_rules()` --calls--> `ProductionRule`  [INFERRED]
  tests/test_goal_migration.py → src/triz_dss/infrastructure/models.py
- `test_create_and_delete_rule_through_dialog()` --uses--> `ProductionRule`  [INFERRED]
  tests/test_rule_editor.py → src/triz_dss/infrastructure/models.py

## Import Cycles
- None detected.

## Communities (16 total, 7 thin omitted)

### Community 0 - "main.py"
Cohesion: 0.10
Nodes (24): create_database_engine(), data_directory(), migrate(), seed_domains(), seed_expert_knowledge(), seed_principles(), main(), test_gui_edit_affects_application_analysis() (+16 more)

### Community 1 - "create_database_engine"
Cohesion: 0.11
Nodes (13): ProductionRule, SolutionTemplate, applicable_questions(), create_rule(), delete_rule(), set_rule_enabled(), create_template(), delete_template() (+5 more)

### Community 2 - "domain/models.py"
Cohesion: 0.07
Nodes (28): AnalysisSession, Contradiction, detect_general(), detect_physical(), classify_domains(), DomainCandidate, Bound, extract_quantities() (+20 more)

### Community 3 - "questions.py"
Cohesion: 0.29
Nodes (3): missing_questions(), Question, SelectionTests

### Community 4 - "MainWindow"
Cohesion: 0.13
Nodes (8): MainWindow, test_ambiguous_domain_is_shown_for_user_selection(), test_analysis_window(), test_changing_task_clears_previous_answers(), test_conditional_recommendation_requires_answer(), test_manual_correction_changes_recommendations_and_missing_questions(), test_new_task_clears_previous_answers(), test_server_optimization_requires_explicit_goal()

### Community 5 - "sqlalchemy"
Cohesion: 0.06
Nodes (31): import_matrix(), lookup_matrix(), MatrixEntry, upgrade(), upgrade(), upgrade(), upgrade(), upgrade() (+23 more)

### Community 6 - "workflow.py"
Cohesion: 0.05
Nodes (38): Constraint, ConstraintStatus, Rule, RuleRepository, Truth, check_constraints(), ConstraintCheck, Requirement (+30 more)

### Community 7 - "domain_repository.py"
Cohesion: 0.20
Nodes (11): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), update_domain(), Domain (+3 more)

### Community 8 - "main.py"
Cohesion: 0.14
Nodes (10): apply_overrides(), ApplicationSetting, load_weights(), save_weights(), validate_weights(), test_unknown_override_rejected(), test_user_overrides_are_isolated_and_take_priority(), test_corrupt_saved_weights_fall_back_without_overwrite() (+2 more)

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 102 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **7 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MainWindow` connect `MainWindow` to `main.py`, `domain/models.py`, `sqlalchemy`, `workflow.py`, `main.py`?**
  _High betweenness centrality (0.098) - this node is a cross-community bridge._
- **Are the 15 inferred relationships involving `MainWindow` (e.g. with `test_physical_contradiction_is_shown_in_window()` and `test_gui_edit_affects_application_analysis()`) actually correct?**
  _`MainWindow` has 15 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10404040404040404 - nodes in this community are weakly interconnected._
- **Why does `analyze()` connect `domain/models.py` to `create_database_engine`, `MainWindow`, `sqlalchemy`, `workflow.py`, `domain_repository.py`?**
  _High betweenness centrality (0.087) - this node is a cross-community bridge._
- **Are the 18 inferred relationships involving `create_database_engine()` (e.g. with `test_gui_edit_affects_application_analysis()` and `test_seed_edit_and_classification_preserve_user_changes()`) actually correct?**
  _`create_database_engine()` has 18 INFERRED edges - model-reasoned connections that need verification._
- **Should `create_database_engine` be split into smaller, more focused modules?**
  _Cohesion score 0.10853658536585366 - nodes in this community are weakly interconnected._