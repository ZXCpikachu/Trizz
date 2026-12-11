# Graph Report - triz  (2026-12-11)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 425 nodes · 1182 edges · 18 communities (10 shown, 8 thin omitted)
- Extraction: 85% EXTRACTED · 15% INFERRED · 0% AMBIGUOUS · INFERRED: 181 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `4142fc68`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- main.py
- create_database_engine
- domain/models.py
- MainWindow
- main.py
- workflow.py
- domain_repository.py
- pytest
- database.py
- RuleDialog
- main.py
- triz-dss

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 37 edges
2. `create_database_engine()` - 34 edges
3. `migrate()` - 33 edges
4. `analyze()` - 26 edges
5. `solve()` - 25 edges
6. `seed_principles()` - 25 edges
7. `Principle` - 22 edges
8. `ProductionRule` - 20 edges
9. `SolutionTemplate` - 19 edges
10. `seed_expert_knowledge()` - 17 edges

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

## Communities (18 total, 8 thin omitted)

### Community 0 - "main.py"
Cohesion: 0.14
Nodes (21): create_database_engine(), migrate(), load_expert_knowledge(), seed_expert_knowledge(), seed_principles(), test_disabled_principle_removes_linked_recommendation(), test_empty_database_does_not_fall_back_to_builtin_rules(), test_seed_adds_new_hypotheses_without_overwriting_existing_data() (+13 more)

### Community 1 - "create_database_engine"
Cohesion: 0.06
Nodes (28): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), _conditions(), downgrade() (+20 more)

### Community 2 - "domain/models.py"
Cohesion: 0.06
Nodes (31): AnalysisSession, Constraint, Contradiction, RuleRepository, detect_general(), detect_physical(), classify_domains(), DomainCandidate (+23 more)

### Community 4 - "MainWindow"
Cohesion: 0.13
Nodes (8): MainWindow, test_ambiguous_domain_is_shown_for_user_selection(), test_analysis_window(), test_changing_task_clears_previous_answers(), test_conditional_recommendation_requires_answer(), test_manual_correction_changes_recommendations_and_missing_questions(), test_new_task_clears_previous_answers(), test_server_optimization_requires_explicit_goal()

### Community 5 - "main.py"
Cohesion: 0.18
Nodes (18): import_matrix(), lookup_matrix(), MatrixEntry, KnowledgeSource, MatrixCell, MatrixPrinciple, Parameter, seed_agreed_matrix_cells() (+10 more)

### Community 6 - "workflow.py"
Cohesion: 0.06
Nodes (35): ConstraintStatus, Rule, Truth, check_constraints(), ConstraintCheck, Requirement, rank(), Rating (+27 more)

### Community 7 - "domain_repository.py"
Cohesion: 0.19
Nodes (13): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), seed_domains(), update_domain() (+5 more)

### Community 8 - "pytest"
Cohesion: 0.31
Nodes (3): apply_overrides(), test_unknown_override_rejected(), test_user_overrides_are_isolated_and_take_priority()

### Community 9 - "database.py"
Cohesion: 0.11
Nodes (10): data_directory(), old_conditions(), test_upgrade_updates_only_unchanged_default_rules(), test_full_startup_initializes_isolated_database(), main(), read_academy(), read_foundation(), read_kaplan() (+2 more)

### Community 11 - "main.py"
Cohesion: 0.11
Nodes (8): missing_questions(), Question, ApplicationSetting, load_weights(), save_weights(), validate_weights(), PrincipleDialog, SelectionTests

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 106 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **8 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MainWindow` connect `MainWindow` to `main.py`, `domain/models.py`, `main.py`, `workflow.py`, `domain_repository.py`, `main.py`?**
  _High betweenness centrality (0.094) - this node is a cross-community bridge._
- **Are the 15 inferred relationships involving `MainWindow` (e.g. with `test_physical_contradiction_is_shown_in_window()` and `test_gui_edit_affects_application_analysis()`) actually correct?**
  _`MainWindow` has 15 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.13513513513513514 - nodes in this community are weakly interconnected._
- **Why does `analyze()` connect `domain/models.py` to `main.py`, `MainWindow`, `domain_repository.py`?**
  _High betweenness centrality (0.086) - this node is a cross-community bridge._
- **Are the 21 inferred relationships involving `create_database_engine()` (e.g. with `test_gui_edit_affects_application_analysis()` and `test_seed_edit_and_classification_preserve_user_changes()`) actually correct?**
  _`create_database_engine()` has 21 INFERRED edges - model-reasoned connections that need verification._
- **Should `create_database_engine` be split into smaller, more focused modules?**
  _Cohesion score 0.061938061938061936 - nodes in this community are weakly interconnected._