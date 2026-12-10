# Graph Report - triz  (2026-12-10)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 289 nodes · 781 edges · 17 communities (8 shown, 9 thin omitted)
- Extraction: 87% EXTRACTED · 13% INFERRED · 0% AMBIGUOUS · INFERRED: 100 edges (avg confidence: 0.94)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- main.py
- ProductionRule
- domain/models.py
- alembic
- MainWindow
- apply_overrides
- workflow.py
- PrincipleDialog
- test_startup.py
- questions.py
- triz-dss

## God Nodes (most connected - your core abstractions)
1. `solve()` - 26 edges
2. `create_database_engine()` - 22 edges
3. `Principle` - 21 edges
4. `migrate()` - 21 edges
5. `ProductionRule` - 20 edges
6. `SolutionTemplate` - 20 edges
7. `seed_principles()` - 20 edges
8. `MainWindow` - 18 edges
9. `analyze()` - 15 edges
10. `seed_expert_knowledge()` - 15 edges

## Surprising Connections (you probably didn't know these)
- `test_full_startup_initializes_isolated_database()` --uses--> `PrincipleReference`  [INFERRED]
  tests/test_startup.py → src/triz_dss/infrastructure/models.py
- `test_seed_adds_new_hypotheses_without_overwriting_existing_data()` --uses--> `ProductionRule`  [INFERRED]
  tests/test_expert_knowledge.py → src/triz_dss/infrastructure/models.py
- `test_seed_preserves_edits_and_scenario_uses_database()` --uses--> `ProductionRule`  [INFERRED]
  tests/test_expert_knowledge.py → src/triz_dss/infrastructure/models.py
- `test_full_startup_initializes_isolated_database()` --uses--> `ProductionRule`  [INFERRED]
  tests/test_startup.py → src/triz_dss/infrastructure/models.py
- `test_seed_adds_new_hypotheses_without_overwriting_existing_data()` --uses--> `SolutionTemplate`  [INFERRED]
  tests/test_expert_knowledge.py → src/triz_dss/infrastructure/models.py

## Import Cycles
- None detected.

## Communities (17 total, 9 thin omitted)

### Community 0 - "main.py"
Cohesion: 0.09
Nodes (30): create_database_engine(), data_directory(), migrate(), load_expert_knowledge(), import_matrix(), lookup_matrix(), MatrixEntry, Base (+22 more)

### Community 1 - "ProductionRule"
Cohesion: 0.10
Nodes (17): seed_expert_knowledge(), ProductionRule, SolutionTemplate, create_rule(), delete_rule(), set_rule_enabled(), create_template(), delete_template() (+9 more)

### Community 2 - "domain/models.py"
Cohesion: 0.11
Nodes (15): AnalysisSession, Constraint, Contradiction, Bound, extract_quantities(), Quantity, analyze(), _morphology() (+7 more)

### Community 3 - "alembic"
Cohesion: 0.18
Nodes (3): upgrade(), upgrade(), upgrade()

### Community 4 - "MainWindow"
Cohesion: 0.15
Nodes (7): MainWindow, test_analysis_window(), test_changing_task_clears_previous_answers(), test_conditional_recommendation_requires_answer(), test_manual_correction_changes_recommendations_and_missing_questions(), test_new_task_clears_previous_answers(), test_selected_matrix_cell_used()

### Community 5 - "apply_overrides"
Cohesion: 0.31
Nodes (3): apply_overrides(), test_unknown_override_rejected(), test_user_overrides_are_isolated_and_take_priority()

### Community 6 - "workflow.py"
Cohesion: 0.07
Nodes (29): ConstraintStatus, Rule, RuleRepository, Truth, check_constraints(), ConstraintCheck, Requirement, rank() (+21 more)

### Community 10 - "questions.py"
Cohesion: 0.29
Nodes (3): missing_questions(), Question, SelectionTests

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 84 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **9 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `solve()` connect `workflow.py` to `main.py`, `ProductionRule`, `MainWindow`?**
  _High betweenness centrality (0.100) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `solve()` (e.g. with `ConstraintStatus` and `Rule`) actually correct?**
  _`solve()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0906832298136646 - nodes in this community are weakly interconnected._
- **Why does `MainWindow` connect `MainWindow` to `main.py`, `PrincipleDialog`?**
  _High betweenness centrality (0.067) - this node is a cross-community bridge._
- **Are the 12 inferred relationships involving `Principle` (e.g. with `load_expert_knowledge()` and `import_matrix()`) actually correct?**
  _`Principle` has 12 INFERRED edges - model-reasoned connections that need verification._
- **Should `ProductionRule` be split into smaller, more focused modules?**
  _Cohesion score 0.10372340425531915 - nodes in this community are weakly interconnected._