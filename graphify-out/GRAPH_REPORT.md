# Graph Report - triz  (2026-12-11)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 443 nodes · 1257 edges · 16 communities (9 shown, 7 thin omitted)
- Extraction: 83% EXTRACTED · 17% INFERRED · 0% AMBIGUOUS · INFERRED: 209 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `bcd36f7d`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- main.py
- create_database_engine
- domain/models.py
- MainWindow
- workflow.py
- domain_repository.py
- database.py
- Principle
- pytest
- triz-dss

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 39 edges
2. `create_database_engine()` - 37 edges
3. `migrate()` - 36 edges
4. `seed_principles()` - 28 edges
5. `analyze()` - 26 edges
6. `solve()` - 26 edges
7. `Principle` - 22 edges
8. `ProductionRule` - 20 edges
9. `SolutionTemplate` - 19 edges
10. `KnowledgeSource` - 18 edges

## Surprising Connections (you probably didn't know these)
- `test_physical_contradiction_is_shown_in_window()` --calls--> `MainWindow`  [INFERRED]
  tests/test_contradictions.py → src/triz_dss/main.py
- `test_gui_all_zero_weights_and_restore()` --uses--> `MainWindow`  [INFERRED]
  tests/test_reweight.py → src/triz_dss/main.py
- `test_weight_changes_do_not_reanalyze()` --uses--> `MainWindow`  [INFERRED]
  tests/test_reweight.py → src/triz_dss/main.py
- `test_migration_and_matrix_import()` --uses--> `KnowledgeSource`  [INFERRED]
  tests/test_database.py → src/triz_dss/infrastructure/models.py
- `test_new_cells_are_loaded_without_overwriting_local_entries()` --calls--> `KnowledgeSource`  [INFERRED]
  tests/test_matrix_seed.py → src/triz_dss/infrastructure/models.py

## Import Cycles
- None detected.

## Communities (16 total, 7 thin omitted)

### Community 0 - "main.py"
Cohesion: 0.10
Nodes (33): create_database_engine(), migrate(), seed_expert_knowledge(), import_matrix(), lookup_matrix(), MatrixEntry, seed_parameters(), seed_principles() (+25 more)

### Community 1 - "create_database_engine"
Cohesion: 0.06
Nodes (25): _coordinate(), _Review, _Revision, seed_classical_matrix(), upgrade(), upgrade(), upgrade(), upgrade() (+17 more)

### Community 2 - "domain/models.py"
Cohesion: 0.06
Nodes (32): AnalysisSession, Constraint, Contradiction, detect_general(), detect_physical(), classify_domains(), DomainCandidate, Bound (+24 more)

### Community 4 - "MainWindow"
Cohesion: 0.11
Nodes (9): MainWindow, PrincipleDialog, test_ambiguous_domain_is_shown_for_user_selection(), test_analysis_window(), test_changing_task_clears_previous_answers(), test_conditional_recommendation_requires_answer(), test_manual_correction_changes_recommendations_and_missing_questions(), test_new_task_clears_previous_answers() (+1 more)

### Community 6 - "workflow.py"
Cohesion: 0.06
Nodes (38): ConstraintStatus, Rule, RuleRepository, Truth, check_constraints(), ConstraintCheck, Requirement, rank() (+30 more)

### Community 7 - "domain_repository.py"
Cohesion: 0.19
Nodes (13): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), seed_domains(), update_domain() (+5 more)

### Community 9 - "database.py"
Cohesion: 0.12
Nodes (9): data_directory(), test_full_startup_initializes_isolated_database(), main(), read_academy(), read_foundation(), read_kaplan(), read_numbers(), read_tpu() (+1 more)

### Community 10 - "Principle"
Cohesion: 0.11
Nodes (16): Principle, ProductionRule, SolutionTemplate, applicable_questions(), create_rule(), delete_rule(), set_rule_enabled(), create_template() (+8 more)

### Community 11 - "pytest"
Cohesion: 0.13
Nodes (10): apply_overrides(), ApplicationSetting, load_weights(), save_weights(), validate_weights(), test_unknown_override_rejected(), test_user_overrides_are_isolated_and_take_priority(), test_corrupt_saved_weights_fall_back_without_overwrite() (+2 more)

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 111 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **7 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MainWindow` connect `MainWindow` to `main.py`, `domain/models.py`, `workflow.py`, `domain_repository.py`, `pytest`?**
  _High betweenness centrality (0.087) - this node is a cross-community bridge._
- **Are the 17 inferred relationships involving `MainWindow` (e.g. with `WorkflowResult` and `test_physical_contradiction_is_shown_in_window()`) actually correct?**
  _`MainWindow` has 17 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10304789550072568 - nodes in this community are weakly interconnected._
- **Why does `analyze()` connect `domain/models.py` to `MainWindow`, `workflow.py`, `domain_repository.py`?**
  _High betweenness centrality (0.082) - this node is a cross-community bridge._
- **Are the 24 inferred relationships involving `create_database_engine()` (e.g. with `test_gui_edit_affects_application_analysis()` and `test_seed_edit_and_classification_preserve_user_changes()`) actually correct?**
  _`create_database_engine()` has 24 INFERRED edges - model-reasoned connections that need verification._
- **Should `create_database_engine` be split into smaller, more focused modules?**
  _Cohesion score 0.06308610400682012 - nodes in this community are weakly interconnected._