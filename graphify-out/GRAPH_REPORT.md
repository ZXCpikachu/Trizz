# Graph Report - triz  (2026-12-10)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 274 nodes · 755 edges · 19 communities (10 shown, 9 thin omitted)
- Extraction: 88% EXTRACTED · 12% INFERRED · 0% AMBIGUOUS · INFERRED: 94 edges (avg confidence: 0.94)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Community 0
- Community 1
- Community 2
- Community 3
- Community 4
- Community 5
- Community 6
- Community 7
- Community 8
- Community 9
- Community 10
- Community 11
- Community 17

## God Nodes (most connected - your core abstractions)
1. `solve()` - 26 edges
2. `create_database_engine()` - 22 edges
3. `Principle` - 21 edges
4. `migrate()` - 21 edges
5. `ProductionRule` - 20 edges
6. `SolutionTemplate` - 20 edges
7. `seed_principles()` - 20 edges
8. `MainWindow` - 17 edges
9. `TemplateDialog` - 15 edges
10. `analyze()` - 15 edges

## Surprising Connections (you probably didn't know these)
- `test_disabled_principle_removes_linked_recommendation()` --uses--> `Principle`  [INFERRED]
  tests/test_expert_knowledge.py → src/triz_dss/infrastructure/models.py
- `test_upgrade_from_original_schema_preserves_existing_data()` --uses--> `Principle`  [INFERRED]
  tests/test_expert_knowledge.py → src/triz_dss/infrastructure/models.py
- `test_full_startup_initializes_isolated_database()` --uses--> `PrincipleReference`  [INFERRED]
  tests/test_startup.py → src/triz_dss/infrastructure/models.py
- `test_full_startup_initializes_isolated_database()` --uses--> `ProductionRule`  [INFERRED]
  tests/test_startup.py → src/triz_dss/infrastructure/models.py
- `test_full_startup_initializes_isolated_database()` --uses--> `SolutionTemplate`  [INFERRED]
  tests/test_startup.py → src/triz_dss/infrastructure/models.py

## Import Cycles
- None detected.

## Communities (19 total, 9 thin omitted)

### Community 0 - "Community 0"
Cohesion: 0.11
Nodes (21): data_directory(), import_matrix(), lookup_matrix(), MatrixEntry, Base, KnowledgeSource, MatrixCell, MatrixPrinciple (+13 more)

### Community 1 - "Community 1"
Cohesion: 0.13
Nodes (22): Template, create_database_engine(), migrate(), load_expert_knowledge(), seed_expert_knowledge(), ProductionRule, SolutionTemplate, seed_principles() (+14 more)

### Community 2 - "Community 2"
Cohesion: 0.12
Nodes (15): AnalysisSession, Constraint, Contradiction, Bound, extract_quantities(), Quantity, analyze(), _morphology() (+7 more)

### Community 3 - "Community 3"
Cohesion: 0.12
Nodes (4): upgrade(), upgrade(), upgrade(), test_full_startup_initializes_isolated_database()

### Community 4 - "Community 4"
Cohesion: 0.14
Nodes (6): MainWindow, PrincipleDialog, test_analysis_window(), test_conditional_recommendation_requires_answer(), test_new_task_clears_previous_answers(), test_selected_matrix_cell_used()

### Community 5 - "Community 5"
Cohesion: 0.17
Nodes (5): create_rule(), delete_rule(), set_rule_enabled(), RuleDialog, test_rule_creation_and_linked_template()

### Community 6 - "Community 6"
Cohesion: 0.19
Nodes (11): rank(), Rating, assess_principles(), PrincipleAssessment, Recommendation, _rule(), solve(), WorkflowResult (+3 more)

### Community 7 - "Community 7"
Cohesion: 0.26
Nodes (7): Rule, Truth, evaluate(), infer(), InferenceResult, invert(), RuleTests

### Community 8 - "Community 8"
Cohesion: 0.29
Nodes (8): ConstraintStatus, check_constraints(), ConstraintCheck, Requirement, test_constraint_truth_and_unknown(), test_mandatory_constraint_filters_only_confirmed_violation(), test_optional_constraint_changes_rating_without_filtering(), test_unknown_optional_constraint_does_not_claim_complete_score()

### Community 10 - "Community 10"
Cohesion: 0.25
Nodes (3): missing_questions(), Question, SelectionTests

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 78 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **9 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `solve()` connect `Community 6` to `Community 0`, `Community 1`, `Community 4`, `Community 5`, `Community 7`, `Community 8`?**
  _High betweenness centrality (0.100) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `solve()` (e.g. with `ConstraintStatus` and `Rule`) actually correct?**
  _`solve()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `Community 0` be split into smaller, more focused modules?**
  _Cohesion score 0.11428571428571428 - nodes in this community are weakly interconnected._
- **Why does `analyze()` connect `Community 2` to `Community 0`, `Community 4`?**
  _High betweenness centrality (0.060) - this node is a cross-community bridge._
- **Are the 12 inferred relationships involving `Principle` (e.g. with `load_expert_knowledge()` and `import_matrix()`) actually correct?**
  _`Principle` has 12 INFERRED edges - model-reasoned connections that need verification._
- **Should `Community 1` be split into smaller, more focused modules?**
  _Cohesion score 0.13002114164904863 - nodes in this community are weakly interconnected._