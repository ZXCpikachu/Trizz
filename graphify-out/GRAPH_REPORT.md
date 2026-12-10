# Graph Report - triz  (2026-12-10)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 360 nodes · 1018 edges · 15 communities (7 shown, 8 thin omitted)
- Extraction: 84% EXTRACTED · 16% INFERRED · 0% AMBIGUOUS · INFERRED: 159 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- main.py
- create_database_engine
- domain/models.py
- infrastructure/models.py
- MainWindow
- workflow.py
- domain_repository.py
- PrincipleDialog
- triz-dss

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 33 edges
2. `create_database_engine()` - 28 edges
3. `migrate()` - 27 edges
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
- `test_migration_and_matrix_import()` --uses--> `Principle`  [INFERRED]
  tests/test_database.py → src/triz_dss/infrastructure/models.py
- `test_seed_is_idempotent_and_preserves_changes()` --uses--> `Principle`  [INFERRED]
  tests/test_database.py → src/triz_dss/infrastructure/models.py
- `test_disabled_principle_removes_linked_recommendation()` --uses--> `Principle`  [INFERRED]
  tests/test_expert_knowledge.py → src/triz_dss/infrastructure/models.py

## Import Cycles
- None detected.

## Communities (15 total, 8 thin omitted)

### Community 0 - "main.py"
Cohesion: 0.14
Nodes (20): create_database_engine(), data_directory(), migrate(), seed_principle_references(), seed_parameters(), seed_principles(), seed_verified_matrix_cells(), main() (+12 more)

### Community 1 - "create_database_engine"
Cohesion: 0.11
Nodes (20): load_expert_knowledge(), seed_expert_knowledge(), Principle, ProductionRule, SolutionTemplate, applicable_questions(), create_rule(), delete_rule() (+12 more)

### Community 2 - "domain/models.py"
Cohesion: 0.08
Nodes (20): AnalysisSession, Constraint, Contradiction, classify_domains(), DomainCandidate, Bound, extract_quantities(), Quantity (+12 more)

### Community 3 - "infrastructure/models.py"
Cohesion: 0.07
Nodes (18): import_matrix(), lookup_matrix(), MatrixEntry, upgrade(), upgrade(), upgrade(), upgrade(), upgrade() (+10 more)

### Community 4 - "MainWindow"
Cohesion: 0.08
Nodes (10): apply_overrides(), MainWindow, test_unknown_override_rejected(), test_user_overrides_are_isolated_and_take_priority(), test_ambiguous_domain_is_shown_for_user_selection(), test_analysis_window(), test_changing_task_clears_previous_answers(), test_conditional_recommendation_requires_answer() (+2 more)

### Community 6 - "workflow.py"
Cohesion: 0.05
Nodes (38): ConstraintStatus, Rule, RuleRepository, Truth, check_constraints(), ConstraintCheck, Requirement, missing_questions() (+30 more)

### Community 7 - "domain_repository.py"
Cohesion: 0.19
Nodes (13): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), seed_domains(), update_domain() (+5 more)

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 98 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **8 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MainWindow` connect `MainWindow` to `main.py`, `domain/models.py`, `workflow.py`, `domain_repository.py`?**
  _High betweenness centrality (0.098) - this node is a cross-community bridge._
- **Are the 12 inferred relationships involving `MainWindow` (e.g. with `WorkflowResult` and `test_gui_edit_affects_application_analysis()`) actually correct?**
  _`MainWindow` has 12 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.14204545454545456 - nodes in this community are weakly interconnected._
- **Why does `solve()` connect `workflow.py` to `main.py`, `create_database_engine`, `MainWindow`?**
  _High betweenness centrality (0.069) - this node is a cross-community bridge._
- **Are the 9 inferred relationships involving `create_database_engine()` (e.g. with `test_gui_edit_affects_application_analysis()` and `test_seed_edit_and_classification_preserve_user_changes()`) actually correct?**
  _`create_database_engine()` has 9 INFERRED edges - model-reasoned connections that need verification._
- **Should `create_database_engine` be split into smaller, more focused modules?**
  _Cohesion score 0.10799319727891156 - nodes in this community are weakly interconnected._