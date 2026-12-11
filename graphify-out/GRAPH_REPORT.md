# Graph Report - triz  (2026-12-12)

## Corpus Check
- 79 files · ~73,851 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 15 file(s) not represented in the graph (top: .sqlite 12, (none) 1, .cmd 1)

## Summary
- 514 nodes · 1483 edges · 30 communities (20 shown, 10 thin omitted)
- Extraction: 82% EXTRACTED · 18% INFERRED · 0% AMBIGUOUS · INFERRED: 265 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `faa57a4e`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- create_database_engine
- Principle
- sqlalchemy
- matrix_review.py
- MainWindow
- rule_editor.py
- check_constraints
- domain_repository.py
- evaluate
- database.py
- analyze
- pytest
- triz-dss
- infrastructure/models.py
- reweight
- solve
- measurements.py
- test_engine.py
- test_text_constraints_flow.py
- rank
- workflow.py
- Rule
- PrincipleDialog
- 0007_server_goal.py

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 47 edges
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
- `test_gui_edit_affects_application_analysis()` --uses--> `MainWindow`  [INFERRED]
  tests/test_domain_repository.py → src/triz_dss/main.py
- `test_custom_rule_question_supports_another_domain()` --uses--> `MainWindow`  [INFERRED]
  tests/test_rule_editor.py → src/triz_dss/main.py

## Import Cycles
- None detected.

## Communities (30 total, 10 thin omitted)

### Community 0 - "create_database_engine"
Cohesion: 0.12
Nodes (27): create_database_engine(), migrate(), load_expert_knowledge(), seed_expert_knowledge(), applicable_questions(), seed_principles(), main(), test_disabled_principle_removes_linked_recommendation() (+19 more)

### Community 1 - "Principle"
Cohesion: 0.18
Nodes (10): Base, Principle, ProductionRule, SolutionTemplate, create_template(), delete_template(), list_templates(), update_template() (+2 more)

### Community 2 - "sqlalchemy"
Cohesion: 0.15
Nodes (6): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade()

### Community 3 - "matrix_review.py"
Cohesion: 0.14
Nodes (23): import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), _Review, _Revision, seed_classical_matrix(), KnowledgeSource (+15 more)

### Community 4 - "MainWindow"
Cohesion: 0.11
Nodes (13): MainWindow, test_solution_window_explains_unchecked_limits(), test_ambiguous_domain_is_shown_for_user_selection(), test_analysis_window(), test_changing_task_clears_previous_answers(), test_conditional_recommendation_requires_answer(), test_domain_choice_updates_questions_and_clears_hidden_answers(), test_manual_correction_changes_recommendations_and_missing_questions() (+5 more)

### Community 5 - "rule_editor.py"
Cohesion: 0.15
Nodes (4): create_rule(), delete_rule(), set_rule_enabled(), RuleDialog

### Community 6 - "check_constraints"
Cohesion: 0.25
Nodes (7): check_constraints(), ConstraintCheck, Requirement, test_constraint_truth_and_unknown(), test_mandatory_constraint_filters_only_confirmed_violation(), test_optional_constraint_changes_rating_without_filtering(), test_unknown_optional_constraint_does_not_claim_complete_score()

### Community 7 - "domain_repository.py"
Cohesion: 0.19
Nodes (13): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), seed_domains(), update_domain() (+5 more)

### Community 8 - "evaluate"
Cohesion: 0.16
Nodes (9): AnalysisSession, Constraint, ConstraintStatus, Truth, evaluate(), infer(), InferenceResult, invert() (+1 more)

### Community 9 - "database.py"
Cohesion: 0.09
Nodes (13): data_directory(), old_conditions(), test_upgrade_updates_only_unchanged_default_rules(), test_full_startup_initializes_isolated_database(), main(), normalize(), main(), read_academy() (+5 more)

### Community 10 - "analyze"
Cohesion: 0.06
Nodes (28): Contradiction, detect_general(), detect_physical(), classify_domains(), DomainCandidate, analyze(), _morphology(), Token (+20 more)

### Community 11 - "pytest"
Cohesion: 0.10
Nodes (10): apply_overrides(), missing_questions(), Question, ApplicationSetting, workbook_scenario_questions(), load_weights(), save_weights(), validate_weights() (+2 more)

### Community 19 - "infrastructure/models.py"
Cohesion: 0.30
Nodes (4): PrincipleReference, seed_principle_references(), test_principle_dialog_saves_user_description(), test_sourced_descriptions_preserve_user_data()

### Community 20 - "reweight"
Cohesion: 0.31
Nodes (9): Recommendation, reweight(), Template, WorkflowResult, test_all_zero_weights_rejected_even_without_recommendations(), test_gui_all_zero_weights_and_restore(), test_reweight_changes_order_without_losing_unknowns(), test_unknown_score_sorts_after_known_zero() (+1 more)

### Community 21 - "solve"
Cohesion: 0.29
Nodes (6): solve(), test_confirmed_empty_cell_does_not_change_rule_assessments(), test_new_expert_hypotheses_require_individual_confirmation(), test_no_recommendations_without_confirmation(), test_server_optimizations_require_matching_goal(), test_workflow_uses_confirmed_facts_and_returns_all_assessments()

### Community 22 - "measurements.py"
Cohesion: 0.15
Nodes (14): Measure, quantitative_requirements(), Bound, extract_quantities(), Quantity, test_comparison_negation_and_unit_prefixes(), test_extract_numbers_units_boundaries_and_original_offsets(), test_quantities_available_in_session() (+6 more)

### Community 24 - "test_text_constraints_flow.py"
Cohesion: 0.25
Nodes (4): textual_requirements(), test_explanation_includes_known_context_and_actual_matrix_evidence(), test_explicit_goal_and_unknown_text_constraints(), test_negated_and_multiple_explicit_goals_are_not_guessed()

### Community 25 - "rank"
Cohesion: 0.32
Nodes (3): rank(), Rating, RankingTests

### Community 27 - "Rule"
Cohesion: 0.33
Nodes (4): Rule, RuleRepository, _rule(), test_identical_recommendations_merge_without_losing_rule_trace()

### Community 29 - "0007_server_goal.py"
Cohesion: 0.70
Nodes (4): _conditions(), downgrade(), _rewrite(), upgrade()

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 134 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **10 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MainWindow` connect `MainWindow` to `create_database_engine`, `domain_repository.py`, `analyze`, `pytest`, `reweight`, `measurements.py`?**
  _High betweenness centrality (0.093) - this node is a cross-community bridge._
- **Are the 21 inferred relationships involving `MainWindow` (e.g. with `test_physical_contradiction_is_shown_in_window()` and `test_gui_edit_affects_application_analysis()`) actually correct?**
  _`MainWindow` has 21 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `create_database_engine` be split into smaller, more focused modules?**
  _Cohesion score 0.11564625850340136 - nodes in this community are weakly interconnected._
- **Why does `analyze()` connect `analyze` to `MainWindow`, `domain_repository.py`, `evaluate`, `pytest`, `measurements.py`, `test_text_constraints_flow.py`?**
  _High betweenness centrality (0.086) - this node is a cross-community bridge._
- **Are the 30 inferred relationships involving `create_database_engine()` (e.g. with `test_gui_edit_affects_application_analysis()` and `test_seed_edit_and_classification_preserve_user_changes()`) actually correct?**
  _`create_database_engine()` has 30 INFERRED edges - model-reasoned connections that need verification._
- **Should `sqlalchemy` be split into smaller, more focused modules?**
  _Cohesion score 0.14761904761904762 - nodes in this community are weakly interconnected._