# Graph Report - triz  (2026-12-11)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 446 nodes · 1259 edges · 17 communities (9 shown, 8 thin omitted)
- Extraction: 83% EXTRACTED · 17% INFERRED · 0% AMBIGUOUS · INFERRED: 209 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `fa1b6a59`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- create_database_engine
- create_database_engine
- domain/models.py
- matrix_review.py
- MainWindow
- workflow.py
- domain_repository.py
- database.py
- RuleDialog
- pytest
- triz-dss

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 40 edges
2. `create_database_engine()` - 39 edges
3. `migrate()` - 38 edges
4. `seed_principles()` - 30 edges
5. `solve()` - 27 edges
6. `analyze()` - 26 edges
7. `Principle` - 21 edges
8. `ProductionRule` - 19 edges
9. `seed_expert_knowledge()` - 19 edges
10. `SolutionTemplate` - 18 edges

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

## Communities (17 total, 8 thin omitted)

### Community 0 - "create_database_engine"
Cohesion: 0.09
Nodes (37): create_database_engine(), migrate(), load_expert_knowledge(), seed_expert_knowledge(), Principle, ProductionRule, SolutionTemplate, applicable_questions() (+29 more)

### Community 1 - "create_database_engine"
Cohesion: 0.08
Nodes (13): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), _conditions(), downgrade() (+5 more)

### Community 2 - "domain/models.py"
Cohesion: 0.06
Nodes (29): AnalysisSession, Constraint, Contradiction, detect_general(), detect_physical(), classify_domains(), DomainCandidate, Bound (+21 more)

### Community 3 - "matrix_review.py"
Cohesion: 0.12
Nodes (24): import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), _Review, _Revision, seed_classical_matrix(), Base (+16 more)

### Community 4 - "MainWindow"
Cohesion: 0.09
Nodes (9): MainWindow, PrincipleDialog, test_ambiguous_domain_is_shown_for_user_selection(), test_analysis_window(), test_changing_task_clears_previous_answers(), test_conditional_recommendation_requires_answer(), test_manual_correction_changes_recommendations_and_missing_questions(), test_new_task_clears_previous_answers() (+1 more)

### Community 6 - "workflow.py"
Cohesion: 0.06
Nodes (37): ConstraintStatus, Rule, RuleRepository, Truth, check_constraints(), ConstraintCheck, Requirement, rank() (+29 more)

### Community 7 - "domain_repository.py"
Cohesion: 0.19
Nodes (13): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), seed_domains(), update_domain() (+5 more)

### Community 9 - "database.py"
Cohesion: 0.10
Nodes (11): data_directory(), old_conditions(), test_upgrade_updates_only_unchanged_default_rules(), test_full_startup_initializes_isolated_database(), main(), read_academy(), read_foundation(), read_kaplan() (+3 more)

### Community 11 - "pytest"
Cohesion: 0.11
Nodes (13): apply_overrides(), missing_questions(), Question, ApplicationSetting, load_weights(), save_weights(), validate_weights(), SelectionTests (+5 more)

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 112 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **8 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MainWindow` connect `MainWindow` to `create_database_engine`, `domain/models.py`, `workflow.py`, `domain_repository.py`, `pytest`?**
  _High betweenness centrality (0.093) - this node is a cross-community bridge._
- **Are the 18 inferred relationships involving `MainWindow` (e.g. with `WorkflowResult` and `test_physical_contradiction_is_shown_in_window()`) actually correct?**
  _`MainWindow` has 18 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `create_database_engine` be split into smaller, more focused modules?**
  _Cohesion score 0.09181365897783808 - nodes in this community are weakly interconnected._
- **Why does `analyze()` connect `domain/models.py` to `pytest`, `MainWindow`, `domain_repository.py`?**
  _High betweenness centrality (0.081) - this node is a cross-community bridge._
- **Are the 26 inferred relationships involving `create_database_engine()` (e.g. with `test_gui_edit_affects_application_analysis()` and `test_seed_edit_and_classification_preserve_user_changes()`) actually correct?**
  _`create_database_engine()` has 26 INFERRED edges - model-reasoned connections that need verification._
- **Should `create_database_engine` be split into smaller, more focused modules?**
  _Cohesion score 0.07878787878787878 - nodes in this community are weakly interconnected._