# Graph Report - triz  (2026-12-11)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 377 nodes · 1076 edges · 16 communities (9 shown, 7 thin omitted)
- Extraction: 84% EXTRACTED · 16% INFERRED · 0% AMBIGUOUS · INFERRED: 169 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `fc2577a7`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- main.py
- create_database_engine
- domain/models.py
- infrastructure/models.py
- MainWindow
- sqlalchemy
- workflow.py
- domain_repository.py
- main.py
- triz-dss

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 35 edges
2. `create_database_engine()` - 31 edges
3. `migrate()` - 30 edges
4. `Principle` - 24 edges
5. `solve()` - 24 edges
6. `seed_principles()` - 23 edges
7. `ProductionRule` - 22 edges
8. `SolutionTemplate` - 22 edges
9. `analyze()` - 18 edges
10. `seed_expert_knowledge()` - 17 edges

## Surprising Connections (you probably didn't know these)
- `test_gui_all_zero_weights_and_restore()` --uses--> `MainWindow`  [INFERRED]
  tests/test_reweight.py → src/triz_dss/main.py
- `test_weight_changes_do_not_reanalyze()` --uses--> `MainWindow`  [INFERRED]
  tests/test_reweight.py → src/triz_dss/main.py
- `test_seed_adds_new_hypotheses_without_overwriting_existing_data()` --uses--> `ProductionRule`  [INFERRED]
  tests/test_expert_knowledge.py → src/triz_dss/infrastructure/models.py
- `test_seed_preserves_edits_and_scenario_uses_database()` --uses--> `ProductionRule`  [INFERRED]
  tests/test_expert_knowledge.py → src/triz_dss/infrastructure/models.py
- `test_create_and_delete_rule_through_dialog()` --uses--> `ProductionRule`  [INFERRED]
  tests/test_rule_editor.py → src/triz_dss/infrastructure/models.py

## Import Cycles
- None detected.

## Communities (16 total, 7 thin omitted)

### Community 0 - "main.py"
Cohesion: 0.14
Nodes (21): create_database_engine(), data_directory(), migrate(), load_expert_knowledge(), seed_expert_knowledge(), seed_principles(), main(), test_disabled_principle_removes_linked_recommendation() (+13 more)

### Community 1 - "create_database_engine"
Cohesion: 0.11
Nodes (13): ProductionRule, SolutionTemplate, applicable_questions(), create_rule(), delete_rule(), set_rule_enabled(), create_template(), delete_template() (+5 more)

### Community 2 - "domain/models.py"
Cohesion: 0.08
Nodes (20): AnalysisSession, Constraint, Contradiction, classify_domains(), DomainCandidate, Bound, extract_quantities(), Quantity (+12 more)

### Community 3 - "infrastructure/models.py"
Cohesion: 0.11
Nodes (20): import_matrix(), lookup_matrix(), MatrixEntry, Base, KnowledgeSource, MatrixCell, MatrixPrinciple, Parameter (+12 more)

### Community 4 - "MainWindow"
Cohesion: 0.13
Nodes (7): MainWindow, test_ambiguous_domain_is_shown_for_user_selection(), test_analysis_window(), test_changing_task_clears_previous_answers(), test_conditional_recommendation_requires_answer(), test_manual_correction_changes_recommendations_and_missing_questions(), test_new_task_clears_previous_answers()

### Community 5 - "sqlalchemy"
Cohesion: 0.09
Nodes (7): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), test_full_startup_initializes_isolated_database()

### Community 6 - "workflow.py"
Cohesion: 0.06
Nodes (38): ConstraintStatus, Rule, RuleRepository, Truth, check_constraints(), ConstraintCheck, Requirement, missing_questions() (+30 more)

### Community 7 - "domain_repository.py"
Cohesion: 0.19
Nodes (13): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), seed_domains(), update_domain() (+5 more)

### Community 8 - "main.py"
Cohesion: 0.14
Nodes (10): apply_overrides(), ApplicationSetting, load_weights(), save_weights(), validate_weights(), test_unknown_override_rejected(), test_user_overrides_are_isolated_and_take_priority(), test_corrupt_saved_weights_fall_back_without_overwrite() (+2 more)

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 99 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **7 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MainWindow` connect `MainWindow` to `main.py`, `domain/models.py`, `workflow.py`, `domain_repository.py`, `main.py`?**
  _High betweenness centrality (0.094) - this node is a cross-community bridge._
- **Are the 13 inferred relationships involving `MainWindow` (e.g. with `test_gui_edit_affects_application_analysis()` and `test_gui_all_zero_weights_and_restore()`) actually correct?**
  _`MainWindow` has 13 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.13513513513513514 - nodes in this community are weakly interconnected._
- **Why does `solve()` connect `workflow.py` to `main.py`, `main.py`, `MainWindow`?**
  _High betweenness centrality (0.067) - this node is a cross-community bridge._
- **Are the 12 inferred relationships involving `create_database_engine()` (e.g. with `test_gui_edit_affects_application_analysis()` and `test_seed_edit_and_classification_preserve_user_changes()`) actually correct?**
  _`create_database_engine()` has 12 INFERRED edges - model-reasoned connections that need verification._
- **Should `create_database_engine` be split into smaller, more focused modules?**
  _Cohesion score 0.10853658536585366 - nodes in this community are weakly interconnected._