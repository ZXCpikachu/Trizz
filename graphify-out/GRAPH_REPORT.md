# Graph Report - triz  (2026-12-11)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 487 nodes · 1387 edges · 24 communities (16 shown, 8 thin omitted)
- Extraction: 84% EXTRACTED · 16% INFERRED · 0% AMBIGUOUS · INFERRED: 223 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `10c4aab5`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- create_database_engine
- rule_editor.py
- analyze
- matrix_review.py
- MainWindow
- sqlalchemy
- solve
- domain_repository.py
- evaluate
- database.py
- workflow.py
- pytest
- triz-dss
- reweight
- test_engine.py
- test_text_constraints_flow.py
- rank
- RuleRepository

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 42 edges
2. `create_database_engine()` - 42 edges
3. `migrate()` - 41 edges
4. `analyze()` - 33 edges
5. `solve()` - 33 edges
6. `seed_principles()` - 33 edges
7. `seed_expert_knowledge()` - 23 edges
8. `Principle` - 20 edges
9. `KnowledgeSource` - 18 edges
10. `ProductionRule` - 16 edges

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

## Communities (24 total, 8 thin omitted)

### Community 0 - "create_database_engine"
Cohesion: 0.12
Nodes (27): create_database_engine(), migrate(), seed_domains(), load_expert_knowledge(), seed_expert_knowledge(), applicable_questions(), seed_principles(), main() (+19 more)

### Community 1 - "rule_editor.py"
Cohesion: 0.11
Nodes (15): Principle, ProductionRule, SolutionTemplate, create_rule(), delete_rule(), set_rule_enabled(), create_template(), delete_template() (+7 more)

### Community 2 - "analyze"
Cohesion: 0.05
Nodes (34): Constraint, Contradiction, detect_general(), detect_physical(), classify_domains(), DomainCandidate, Bound, extract_quantities() (+26 more)

### Community 3 - "matrix_review.py"
Cohesion: 0.09
Nodes (29): import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), _Review, _Revision, seed_classical_matrix(), Base (+21 more)

### Community 4 - "MainWindow"
Cohesion: 0.10
Nodes (11): AnalysisSession, workbook_scenario_questions(), MainWindow, test_solution_window_explains_unchecked_limits(), test_ambiguous_domain_is_shown_for_user_selection(), test_analysis_window(), test_changing_task_clears_previous_answers(), test_conditional_recommendation_requires_answer() (+3 more)

### Community 5 - "sqlalchemy"
Cohesion: 0.07
Nodes (14): data_directory(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), _conditions() (+6 more)

### Community 6 - "solve"
Cohesion: 0.19
Nodes (11): Requirement, solve(), test_constraint_truth_and_unknown(), test_mandatory_constraint_filters_only_confirmed_violation(), test_optional_constraint_changes_rating_without_filtering(), test_unknown_optional_constraint_does_not_claim_complete_score(), test_confirmed_empty_cell_does_not_change_rule_assessments(), test_new_expert_hypotheses_require_individual_confirmation() (+3 more)

### Community 7 - "domain_repository.py"
Cohesion: 0.20
Nodes (11): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), update_domain(), Domain (+3 more)

### Community 8 - "evaluate"
Cohesion: 0.20
Nodes (8): Rule, evaluate(), infer(), InferenceResult, invert(), _rule(), RuleTests, test_identical_recommendations_merge_without_losing_rule_trace()

### Community 9 - "database.py"
Cohesion: 0.18
Nodes (9): main(), normalize(), main(), read_academy(), read_foundation(), read_kaplan(), read_numbers(), read_tpu() (+1 more)

### Community 10 - "workflow.py"
Cohesion: 0.26
Nodes (4): ConstraintStatus, Truth, check_constraints(), ConstraintCheck

### Community 11 - "pytest"
Cohesion: 0.13
Nodes (12): apply_overrides(), missing_questions(), Question, ApplicationSetting, load_weights(), save_weights(), validate_weights(), test_unknown_override_rejected() (+4 more)

### Community 19 - "reweight"
Cohesion: 0.27
Nodes (9): Recommendation, reweight(), Template, WorkflowResult, test_all_zero_weights_rejected_even_without_recommendations(), test_gui_all_zero_weights_and_restore(), test_reweight_changes_order_without_losing_unknowns(), test_unknown_score_sorts_after_known_zero() (+1 more)

### Community 20 - "test_engine.py"
Cohesion: 0.24
Nodes (3): assess_principles(), PrincipleAssessment, SelectionTests

### Community 21 - "test_text_constraints_flow.py"
Cohesion: 0.25
Nodes (4): textual_requirements(), test_explanation_includes_known_context_and_actual_matrix_evidence(), test_explicit_goal_and_unknown_text_constraints(), test_negated_and_multiple_explicit_goals_are_not_guessed()

### Community 22 - "rank"
Cohesion: 0.32
Nodes (3): rank(), Rating, RankingTests

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 124 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **8 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `analyze()` connect `analyze` to `MainWindow`, `domain_repository.py`, `database.py`, `pytest`, `test_text_constraints_flow.py`?**
  _High betweenness centrality (0.089) - this node is a cross-community bridge._
- **Are the 20 inferred relationships involving `MainWindow` (e.g. with `WorkflowResult` and `test_physical_contradiction_is_shown_in_window()`) actually correct?**
  _`MainWindow` has 20 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `create_database_engine` be split into smaller, more focused modules?**
  _Cohesion score 0.11613475177304965 - nodes in this community are weakly interconnected._
- **Why does `MainWindow` connect `MainWindow` to `create_database_engine`, `reweight`, `analyze`, `pytest`?**
  _High betweenness centrality (0.086) - this node is a cross-community bridge._
- **Are the 29 inferred relationships involving `create_database_engine()` (e.g. with `test_gui_edit_affects_application_analysis()` and `test_seed_edit_and_classification_preserve_user_changes()`) actually correct?**
  _`create_database_engine()` has 29 INFERRED edges - model-reasoned connections that need verification._
- **Should `rule_editor.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10570824524312897 - nodes in this community are weakly interconnected._