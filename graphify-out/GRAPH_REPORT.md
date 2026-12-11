# Graph Report - triz  (2026-12-11)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 506 nodes · 1450 edges · 23 communities (16 shown, 7 thin omitted)
- Extraction: 83% EXTRACTED · 17% INFERRED · 0% AMBIGUOUS · INFERRED: 240 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `ceb19ca1`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- create_database_engine
- seed_expert_knowledge
- analyze
- sqlalchemy
- MainWindow
- solve
- domain_repository.py
- evaluate
- database.py
- text.py
- pytest
- triz-dss
- reweight
- typing
- main.py
- measurements.py
- workflow.py

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 43 edges
2. `create_database_engine()` - 43 edges
3. `migrate()` - 42 edges
4. `solve()` - 35 edges
5. `analyze()` - 34 edges
6. `seed_principles()` - 34 edges
7. `seed_expert_knowledge()` - 24 edges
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

## Communities (23 total, 7 thin omitted)

### Community 0 - "create_database_engine"
Cohesion: 0.08
Nodes (36): create_database_engine(), data_directory(), migrate(), load_expert_knowledge(), import_matrix(), lookup_matrix(), MatrixEntry, seed_parameters() (+28 more)

### Community 1 - "seed_expert_knowledge"
Cohesion: 0.08
Nodes (23): seed_expert_knowledge(), Principle, ProductionRule, SolutionTemplate, applicable_questions(), create_rule(), delete_rule(), set_rule_enabled() (+15 more)

### Community 2 - "analyze"
Cohesion: 0.06
Nodes (23): classify_domains(), DomainCandidate, analyze(), _morphology(), Token, tokenize(), _lemmas(), match_workbook_lexicon() (+15 more)

### Community 3 - "sqlalchemy"
Cohesion: 0.07
Nodes (25): _coordinate(), _Review, _Revision, seed_classical_matrix(), upgrade(), upgrade(), upgrade(), upgrade() (+17 more)

### Community 4 - "MainWindow"
Cohesion: 0.09
Nodes (11): MainWindow, PrincipleDialog, test_user_measurement_filters_only_selected_solution_and_can_be_cleared(), test_solution_window_explains_unchecked_limits(), test_ambiguous_domain_is_shown_for_user_selection(), test_analysis_window(), test_changing_task_clears_previous_answers(), test_conditional_recommendation_requires_answer() (+3 more)

### Community 6 - "solve"
Cohesion: 0.13
Nodes (15): Requirement, textual_requirements(), solve(), test_constraint_truth_and_unknown(), test_mandatory_constraint_filters_only_confirmed_violation(), test_optional_constraint_changes_rating_without_filtering(), test_unknown_optional_constraint_does_not_claim_complete_score(), test_explanation_includes_known_context_and_actual_matrix_evidence() (+7 more)

### Community 7 - "domain_repository.py"
Cohesion: 0.19
Nodes (13): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), seed_domains(), update_domain() (+5 more)

### Community 8 - "evaluate"
Cohesion: 0.21
Nodes (9): Rule, Truth, evaluate(), infer(), InferenceResult, invert(), _rule(), RuleTests (+1 more)

### Community 9 - "database.py"
Cohesion: 0.18
Nodes (9): main(), normalize(), main(), read_academy(), read_foundation(), read_kaplan(), read_numbers(), read_tpu() (+1 more)

### Community 10 - "text.py"
Cohesion: 0.19
Nodes (6): AnalysisSession, Constraint, Contradiction, RuleRepository, detect_general(), detect_physical()

### Community 11 - "pytest"
Cohesion: 0.16
Nodes (10): apply_overrides(), ApplicationSetting, load_weights(), save_weights(), validate_weights(), test_unknown_override_rejected(), test_user_overrides_are_isolated_and_take_priority(), test_corrupt_saved_weights_fall_back_without_overwrite() (+2 more)

### Community 19 - "reweight"
Cohesion: 0.27
Nodes (9): Recommendation, reweight(), Template, WorkflowResult, test_all_zero_weights_rejected_even_without_recommendations(), test_gui_all_zero_weights_and_restore(), test_reweight_changes_order_without_losing_unknowns(), test_unknown_score_sorts_after_known_zero() (+1 more)

### Community 20 - "typing"
Cohesion: 0.24
Nodes (3): missing_questions(), Question, SelectionTests

### Community 21 - "main.py"
Cohesion: 0.17
Nodes (4): ConstraintStatus, check_constraints(), ConstraintCheck, Measure

### Community 22 - "measurements.py"
Cohesion: 0.15
Nodes (12): quantitative_requirements(), Bound, extract_quantities(), Quantity, test_comparison_negation_and_unit_prefixes(), test_extract_numbers_units_boundaries_and_original_offsets(), test_quantities_available_in_session(), test_unknown_direction_and_units_are_not_invented() (+4 more)

### Community 26 - "workflow.py"
Cohesion: 0.20
Nodes (5): rank(), Rating, assess_principles(), PrincipleAssessment, RankingTests

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 132 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **7 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MainWindow` connect `MainWindow` to `create_database_engine`, `seed_expert_knowledge`, `analyze`, `domain_repository.py`, `pytest`, `reweight`, `main.py`?**
  _High betweenness centrality (0.090) - this node is a cross-community bridge._
- **Are the 20 inferred relationships involving `MainWindow` (e.g. with `test_physical_contradiction_is_shown_in_window()` and `test_gui_edit_affects_application_analysis()`) actually correct?**
  _`MainWindow` has 20 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `create_database_engine` be split into smaller, more focused modules?**
  _Cohesion score 0.0773405698778833 - nodes in this community are weakly interconnected._
- **Why does `analyze()` connect `analyze` to `MainWindow`, `solve`, `domain_repository.py`, `database.py`, `text.py`, `main.py`, `measurements.py`?**
  _High betweenness centrality (0.086) - this node is a cross-community bridge._
- **Are the 30 inferred relationships involving `create_database_engine()` (e.g. with `test_gui_edit_affects_application_analysis()` and `test_seed_edit_and_classification_preserve_user_changes()`) actually correct?**
  _`create_database_engine()` has 30 INFERRED edges - model-reasoned connections that need verification._
- **Should `seed_expert_knowledge` be split into smaller, more focused modules?**
  _Cohesion score 0.07868852459016394 - nodes in this community are weakly interconnected._