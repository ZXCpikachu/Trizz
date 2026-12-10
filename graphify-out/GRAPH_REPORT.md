# Graph Report - triz  (2026-12-10)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 300 nodes · 804 edges · 15 communities (8 shown, 7 thin omitted)
- Extraction: 87% EXTRACTED · 13% INFERRED · 0% AMBIGUOUS · INFERRED: 102 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- main.py
- create_database_engine
- domain/models.py
- sqlalchemy
- MainWindow
- main.py
- workflow.py
- SolutionTemplate
- triz-dss

## God Nodes (most connected - your core abstractions)
1. `solve()` - 26 edges
2. `create_database_engine()` - 22 edges
3. `Principle` - 21 edges
4. `migrate()` - 21 edges
5. `ProductionRule` - 20 edges
6. `SolutionTemplate` - 20 edges
7. `seed_principles()` - 20 edges
8. `MainWindow` - 19 edges
9. `analyze()` - 18 edges
10. `seed_expert_knowledge()` - 15 edges

## Surprising Connections (you probably didn't know these)
- `test_disabled_principle_removes_linked_recommendation()` --uses--> `Principle`  [INFERRED]
  tests/test_expert_knowledge.py → src/triz_dss/infrastructure/models.py
- `test_upgrade_from_original_schema_preserves_existing_data()` --uses--> `Principle`  [INFERRED]
  tests/test_expert_knowledge.py → src/triz_dss/infrastructure/models.py
- `test_full_startup_initializes_isolated_database()` --uses--> `PrincipleReference`  [INFERRED]
  tests/test_startup.py → src/triz_dss/infrastructure/models.py
- `test_full_startup_initializes_isolated_database()` --uses--> `ProductionRule`  [INFERRED]
  tests/test_startup.py → src/triz_dss/infrastructure/models.py
- `test_changing_task_clears_previous_answers()` --uses--> `MainWindow`  [INFERRED]
  tests/test_ui.py → src/triz_dss/main.py

## Import Cycles
- None detected.

## Communities (15 total, 7 thin omitted)

### Community 0 - "main.py"
Cohesion: 0.11
Nodes (20): import_matrix(), lookup_matrix(), MatrixEntry, Base, KnowledgeSource, MatrixCell, MatrixPrinciple, Parameter (+12 more)

### Community 1 - "create_database_engine"
Cohesion: 0.11
Nodes (20): Template, create_database_engine(), data_directory(), migrate(), load_expert_knowledge(), seed_expert_knowledge(), ProductionRule, create_rule() (+12 more)

### Community 2 - "domain/models.py"
Cohesion: 0.09
Nodes (20): AnalysisSession, Constraint, Contradiction, classify_domains(), DomainCandidate, Bound, extract_quantities(), Quantity (+12 more)

### Community 3 - "sqlalchemy"
Cohesion: 0.12
Nodes (4): upgrade(), upgrade(), upgrade(), test_full_startup_initializes_isolated_database()

### Community 4 - "MainWindow"
Cohesion: 0.16
Nodes (8): MainWindow, test_ambiguous_domain_is_shown_for_user_selection(), test_analysis_window(), test_changing_task_clears_previous_answers(), test_conditional_recommendation_requires_answer(), test_manual_correction_changes_recommendations_and_missing_questions(), test_new_task_clears_previous_answers(), test_selected_matrix_cell_used()

### Community 5 - "main.py"
Cohesion: 0.13
Nodes (6): apply_overrides(), missing_questions(), Question, SelectionTests, test_unknown_override_rejected(), test_user_overrides_are_isolated_and_take_priority()

### Community 6 - "workflow.py"
Cohesion: 0.07
Nodes (28): ConstraintStatus, Rule, RuleRepository, Truth, check_constraints(), ConstraintCheck, Requirement, rank() (+20 more)

### Community 7 - "SolutionTemplate"
Cohesion: 0.21
Nodes (9): SolutionTemplate, create_template(), delete_template(), list_templates(), update_template(), TemplateDialog, test_create_and_delete_through_dialog(), test_create_delete_and_protect_builtin_template() (+1 more)

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 86 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **7 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `solve()` connect `workflow.py` to `create_database_engine`, `MainWindow`, `main.py`?**
  _High betweenness centrality (0.096) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `solve()` (e.g. with `ConstraintStatus` and `Rule`) actually correct?**
  _`solve()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.11054421768707483 - nodes in this community are weakly interconnected._
- **Why does `analyze()` connect `domain/models.py` to `MainWindow`, `main.py`?**
  _High betweenness centrality (0.082) - this node is a cross-community bridge._
- **Are the 12 inferred relationships involving `Principle` (e.g. with `load_expert_knowledge()` and `import_matrix()`) actually correct?**
  _`Principle` has 12 INFERRED edges - model-reasoned connections that need verification._
- **Should `create_database_engine` be split into smaller, more focused modules?**
  _Cohesion score 0.10676532769556026 - nodes in this community are weakly interconnected._