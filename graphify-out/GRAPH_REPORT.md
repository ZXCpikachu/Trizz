# Graph Report - triz  (2026-12-12)

## Corpus Check
- 84 files · ~76,739 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 15 file(s) not represented in the graph (top: .sqlite 12, (none) 1, .cmd 1)

## Summary
- 561 nodes · 1623 edges · 22 communities (14 shown, 8 thin omitted)
- Extraction: 82% EXTRACTED · 18% INFERRED · 0% AMBIGUOUS · INFERRED: 299 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `72918664`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_engine.py
- sqlalchemy
- RuleDialog
- matrix_review.py
- MainWindow
- test_xlsx_dictionary.py
- main.py
- xlsx_dictionary.py
- workflow.py
- database.py
- analyze
- rank
- triz-dss
- solve
- workflow.py
- sqlalchemy

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 53 edges
2. `create_database_engine()` - 45 edges
3. `migrate()` - 44 edges
4. `solve()` - 35 edges
5. `seed_principles()` - 35 edges
6. `analyze()` - 34 edges
7. `seed_expert_knowledge()` - 25 edges
8. `Principle` - 20 edges
9. `KnowledgeSource` - 18 edges
10. `Domain` - 18 edges

## Surprising Connections (you probably didn't know these)
- `test_non_performance_goal_does_not_invent_performance_contradiction()` --calls--> `analyze()`  [INFERRED]
  tests/test_solution_measurements.py → src/triz_dss/engine/text.py
- `test_physical_contradiction_is_shown_in_window()` --calls--> `MainWindow`  [INFERRED]
  tests/test_contradictions.py → src/triz_dss/main.py
- `test_gui_all_zero_weights_and_restore()` --uses--> `MainWindow`  [INFERRED]
  tests/test_reweight.py → src/triz_dss/main.py
- `test_weight_changes_do_not_reanalyze()` --uses--> `MainWindow`  [INFERRED]
  tests/test_reweight.py → src/triz_dss/main.py
- `test_negated_and_multiple_explicit_goals_are_not_guessed()` --calls--> `analyze()`  [EXTRACTED]
  tests/test_text_constraints_flow.py → src/triz_dss/engine/text.py

## Import Cycles
- None detected.

## Communities (22 total, 8 thin omitted)

### Community 0 - "test_engine.py"
Cohesion: 0.18
Nodes (3): missing_questions(), Question, SelectionTests

### Community 1 - "sqlalchemy"
Cohesion: 0.06
Nodes (35): _coordinate(), _Review, _Revision, seed_classical_matrix(), ApplicationSetting, Base, KnowledgeSource, MatrixCell (+27 more)

### Community 3 - "matrix_review.py"
Cohesion: 0.09
Nodes (42): create_database_engine(), migrate(), load_expert_knowledge(), seed_expert_knowledge(), import_matrix(), lookup_matrix(), MatrixEntry, applicable_questions() (+34 more)

### Community 4 - "MainWindow"
Cohesion: 0.08
Nodes (12): workbook_scenario_questions(), MainWindow, test_user_measurement_filters_only_selected_solution_and_can_be_cleared(), test_ambiguous_domain_is_shown_for_user_selection(), test_analysis_window(), test_assessments_tab_tracks_current_task(), test_changing_task_clears_previous_answers(), test_conditional_recommendation_requires_answer() (+4 more)

### Community 5 - "test_xlsx_dictionary.py"
Cohesion: 0.16
Nodes (7): apply_overrides(), test_unknown_override_rejected(), test_user_overrides_are_isolated_and_take_priority(), test_invalid_weights_are_rejected(), make_book(), test_bad_row_rejected_before_writes(), test_gui_import_and_analysis()

### Community 6 - "main.py"
Cohesion: 0.15
Nodes (7): Measure, quantitative_requirements(), test_ambiguous_quantities_do_not_turn_into_solution_measurements(), test_explicit_preference_affects_rating_without_excluding_solution(), test_length_and_volume_use_distinct_units(), test_named_bounds_convert_units_and_preserve_unknown(), test_non_performance_goal_does_not_invent_performance_contradiction()

### Community 7 - "xlsx_dictionary.py"
Cohesion: 0.08
Nodes (23): DictionaryButton, DictionaryJob, DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords() (+15 more)

### Community 8 - "workflow.py"
Cohesion: 0.14
Nodes (11): ConstraintStatus, Rule, RuleRepository, Truth, evaluate(), infer(), InferenceResult, invert() (+3 more)

### Community 9 - "database.py"
Cohesion: 0.09
Nodes (13): data_directory(), old_conditions(), test_upgrade_updates_only_unchanged_default_rules(), test_full_startup_initializes_isolated_database(), main(), normalize(), main(), read_academy() (+5 more)

### Community 10 - "analyze"
Cohesion: 0.05
Nodes (35): AnalysisSession, Constraint, Contradiction, detect_general(), detect_physical(), classify_domains(), DomainCandidate, Bound (+27 more)

### Community 11 - "rank"
Cohesion: 0.20
Nodes (10): rank(), reweight(), Template, WorkflowResult, RankingTests, test_all_zero_weights_rejected_even_without_recommendations(), test_gui_all_zero_weights_and_restore(), test_reweight_changes_order_without_losing_unknowns() (+2 more)

### Community 21 - "solve"
Cohesion: 0.12
Nodes (16): Requirement, textual_requirements(), solve(), test_constraint_truth_and_unknown(), test_mandatory_constraint_filters_only_confirmed_violation(), test_optional_constraint_changes_rating_without_filtering(), test_unknown_optional_constraint_does_not_claim_complete_score(), test_explanation_includes_known_context_and_actual_matrix_evidence() (+8 more)

### Community 27 - "workflow.py"
Cohesion: 0.19
Nodes (6): check_constraints(), ConstraintCheck, Rating, assess_principles(), PrincipleAssessment, Recommendation

### Community 29 - "sqlalchemy"
Cohesion: 0.08
Nodes (11): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), _conditions(), downgrade() (+3 more)

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 148 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **8 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MainWindow` connect `MainWindow` to `matrix_review.py`, `test_xlsx_dictionary.py`, `main.py`, `xlsx_dictionary.py`, `analyze`, `rank`, `solve`?**
  _High betweenness centrality (0.098) - this node is a cross-community bridge._
- **Are the 25 inferred relationships involving `MainWindow` (e.g. with `DictionaryButton` and `test_physical_contradiction_is_shown_in_window()`) actually correct?**
  _`MainWindow` has 25 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `sqlalchemy` be split into smaller, more focused modules?**
  _Cohesion score 0.056886898096304594 - nodes in this community are weakly interconnected._
- **Why does `analyze()` connect `analyze` to `solve`, `main.py`, `xlsx_dictionary.py`?**
  _High betweenness centrality (0.076) - this node is a cross-community bridge._
- **Are the 32 inferred relationships involving `create_database_engine()` (e.g. with `test_gui_edit_affects_application_analysis()` and `test_seed_edit_and_classification_preserve_user_changes()`) actually correct?**
  _`create_database_engine()` has 32 INFERRED edges - model-reasoned connections that need verification._
- **Should `matrix_review.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0913081650570676 - nodes in this community are weakly interconnected._