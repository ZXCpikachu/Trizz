# Graph Report - triz  (2026-12-10)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 332 nodes · 917 edges · 16 communities (8 shown, 8 thin omitted)
- Extraction: 87% EXTRACTED · 13% INFERRED · 0% AMBIGUOUS · INFERRED: 115 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- main.py
- create_database_engine
- domain/models.py
- infrastructure/models.py
- MainWindow
- pytest
- workflow.py
- domain_repository.py
- RuleDialog
- triz-dss

## God Nodes (most connected - your core abstractions)
1. `solve()` - 26 edges
2. `create_database_engine()` - 25 edges
3. `migrate()` - 24 edges
4. `MainWindow` - 23 edges
5. `Principle` - 21 edges
6. `ProductionRule` - 20 edges
7. `SolutionTemplate` - 20 edges
8. `seed_principles()` - 20 edges
9. `analyze()` - 18 edges
10. `seed_expert_knowledge()` - 15 edges

## Surprising Connections (you probably didn't know these)
- `test_migration_and_matrix_import()` --uses--> `Principle`  [INFERRED]
  tests/test_database.py → src/triz_dss/infrastructure/models.py
- `test_seed_is_idempotent_and_preserves_changes()` --uses--> `Principle`  [INFERRED]
  tests/test_database.py → src/triz_dss/infrastructure/models.py
- `test_principle_dialog_saves_user_description()` --uses--> `Principle`  [INFERRED]
  tests/test_principle_reference.py → src/triz_dss/infrastructure/models.py
- `test_sourced_descriptions_preserve_user_data()` --uses--> `Principle`  [INFERRED]
  tests/test_principle_reference.py → src/triz_dss/infrastructure/models.py
- `test_full_startup_initializes_isolated_database()` --uses--> `ProductionRule`  [INFERRED]
  tests/test_startup.py → src/triz_dss/infrastructure/models.py

## Import Cycles
- None detected.

## Communities (16 total, 8 thin omitted)

### Community 0 - "main.py"
Cohesion: 0.16
Nodes (18): data_directory(), import_matrix(), lookup_matrix(), MatrixEntry, Base, KnowledgeSource, MatrixCell, MatrixPrinciple (+10 more)

### Community 1 - "create_database_engine"
Cohesion: 0.13
Nodes (23): Template, create_database_engine(), migrate(), load_expert_knowledge(), seed_expert_knowledge(), Principle, ProductionRule, SolutionTemplate (+15 more)

### Community 2 - "domain/models.py"
Cohesion: 0.06
Nodes (24): AnalysisSession, Constraint, Contradiction, RuleRepository, classify_domains(), DomainCandidate, Bound, extract_quantities() (+16 more)

### Community 3 - "infrastructure/models.py"
Cohesion: 0.07
Nodes (12): upgrade(), upgrade(), upgrade(), upgrade(), PrincipleReference, seed_principle_references(), create_rule(), delete_rule() (+4 more)

### Community 4 - "MainWindow"
Cohesion: 0.11
Nodes (8): MainWindow, PrincipleDialog, test_ambiguous_domain_is_shown_for_user_selection(), test_analysis_window(), test_changing_task_clears_previous_answers(), test_conditional_recommendation_requires_answer(), test_manual_correction_changes_recommendations_and_missing_questions(), test_new_task_clears_previous_answers()

### Community 5 - "pytest"
Cohesion: 0.31
Nodes (3): apply_overrides(), test_unknown_override_rejected(), test_user_overrides_are_isolated_and_take_priority()

### Community 6 - "workflow.py"
Cohesion: 0.08
Nodes (27): ConstraintStatus, Rule, Truth, check_constraints(), ConstraintCheck, Requirement, rank(), Rating (+19 more)

### Community 7 - "domain_repository.py"
Cohesion: 0.17
Nodes (13): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), seed_domains(), update_domain() (+5 more)

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 91 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **8 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `solve()` connect `workflow.py` to `main.py`, `create_database_engine`, `MainWindow`?**
  _High betweenness centrality (0.086) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `solve()` (e.g. with `ConstraintStatus` and `Rule`) actually correct?**
  _`solve()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `create_database_engine` be split into smaller, more focused modules?**
  _Cohesion score 0.13434343434343435 - nodes in this community are weakly interconnected._
- **Why does `MainWindow` connect `MainWindow` to `main.py`, `RuleDialog`, `domain_repository.py`?**
  _High betweenness centrality (0.072) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `create_database_engine()` (e.g. with `test_gui_edit_affects_application_analysis()` and `test_seed_edit_and_classification_preserve_user_changes()`) actually correct?**
  _`create_database_engine()` has 4 INFERRED edges - model-reasoned connections that need verification._
- **Should `domain/models.py` be split into smaller, more focused modules?**
  _Cohesion score 0.060496067755595885 - nodes in this community are weakly interconnected._