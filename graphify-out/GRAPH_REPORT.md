# Graph Report - triz  (2026-12-12)

## Corpus Check
- 87 files · ~78,529 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 15 file(s) not represented in the graph (top: .sqlite 12, (none) 1, .cmd 1)

## Summary
- 581 nodes · 1706 edges · 30 communities (20 shown, 10 thin omitted)
- Extraction: 82% EXTRACTED · 18% INFERRED · 0% AMBIGUOUS · INFERRED: 310 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `5f9632da`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_engine.py
- matrix_review.py
- RuleDialog
- create_database_engine
- MainWindow
- main.py
- test_solution_measurements.py
- sqlalchemy
- workflow.py
- database.py
- analyze
- rank
- triz-dss
- text.py
- PrincipleDialog
- solve
- DictionaryButton
- domains.py
- Rule
- contradictions.py
- load_workbook_lexicon
- workflow.py
- check_constraints
- sqlalchemy

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 53 edges
2. `create_database_engine()` - 46 edges
3. `migrate()` - 45 edges
4. `solve()` - 36 edges
5. `seed_principles()` - 36 edges
6. `analyze()` - 34 edges
7. `seed_expert_knowledge()` - 25 edges
8. `Principle` - 23 edges
9. `ProductionRule` - 21 edges
10. `Domain` - 20 edges

## Surprising Connections (you probably didn't know these)
- `test_physical_contradiction_is_shown_in_window()` --calls--> `MainWindow`  [INFERRED]
  tests/test_contradictions.py → src/triz_dss/main.py
- `test_gui_all_zero_weights_and_restore()` --uses--> `MainWindow`  [INFERRED]
  tests/test_reweight.py → src/triz_dss/main.py
- `test_weight_changes_do_not_reanalyze()` --uses--> `MainWindow`  [INFERRED]
  tests/test_reweight.py → src/triz_dss/main.py
- `test_upgrade_updates_only_unchanged_default_rules()` --calls--> `create_database_engine()`  [INFERRED]
  tests/test_goal_migration.py → src/triz_dss/infrastructure/database.py
- `test_upgrade_updates_only_unchanged_default_rules()` --calls--> `migrate()`  [INFERRED]
  tests/test_goal_migration.py → src/triz_dss/infrastructure/database.py

## Import Cycles
- None detected.

## Communities (30 total, 10 thin omitted)

### Community 0 - "test_engine.py"
Cohesion: 0.18
Nodes (3): missing_questions(), Question, SelectionTests

### Community 1 - "matrix_review.py"
Cohesion: 0.14
Nodes (23): import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), _Review, _Revision, seed_classical_matrix(), KnowledgeSource (+15 more)

### Community 3 - "create_database_engine"
Cohesion: 0.11
Nodes (32): create_database_engine(), migrate(), seed_domains(), load_expert_knowledge(), seed_expert_knowledge(), applicable_questions(), workbook_scenario_questions(), seed_principles() (+24 more)

### Community 4 - "MainWindow"
Cohesion: 0.10
Nodes (15): MainWindow, test_solution_window_explains_unchecked_limits(), test_ambiguous_domain_is_shown_for_user_selection(), test_analysis_window(), test_assessments_tab_tracks_current_task(), test_changing_task_clears_previous_answers(), test_conditional_recommendation_requires_answer(), test_domain_choice_updates_questions_and_clears_hidden_answers() (+7 more)

### Community 5 - "main.py"
Cohesion: 0.11
Nodes (11): apply_overrides(), Rating, ApplicationSetting, load_weights(), save_weights(), validate_weights(), test_unknown_override_rejected(), test_user_overrides_are_isolated_and_take_priority() (+3 more)

### Community 6 - "test_solution_measurements.py"
Cohesion: 0.15
Nodes (12): Measure, quantitative_requirements(), Bound, extract_quantities(), Quantity, test_comparison_negation_and_unit_prefixes(), test_extract_numbers_units_boundaries_and_original_offsets(), test_quantities_available_in_session() (+4 more)

### Community 7 - "sqlalchemy"
Cohesion: 0.06
Nodes (38): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), update_domain(), Base (+30 more)

### Community 8 - "workflow.py"
Cohesion: 0.23
Nodes (6): ConstraintStatus, Truth, evaluate(), infer(), InferenceResult, invert()

### Community 9 - "database.py"
Cohesion: 0.10
Nodes (11): conditions(), write_case(), main(), normalize(), main(), read_academy(), read_foundation(), read_kaplan() (+3 more)

### Community 10 - "analyze"
Cohesion: 0.16
Nodes (12): AnalysisSession, Constraint, analyze(), test_general_contradiction_does_not_force_engineering_matrix(), test_multiple_physical_conflicts_in_separate_sentences(), test_negated_general_goal_is_not_treated_as_goal(), test_negated_or_alternative_physical_conditions_do_not_assert_conflict(), test_physical_contradiction_is_potential_and_keeps_evidence() (+4 more)

### Community 11 - "rank"
Cohesion: 0.19
Nodes (11): rank(), Recommendation, reweight(), Template, WorkflowResult, RankingTests, test_all_zero_weights_rejected_even_without_recommendations(), test_gui_all_zero_weights_and_restore() (+3 more)

### Community 19 - "text.py"
Cohesion: 0.22
Nodes (5): _morphology(), Token, tokenize(), _lemmas(), match_workbook_lexicon()

### Community 20 - "PrincipleDialog"
Cohesion: 0.20
Nodes (5): PrincipleReference, seed_principle_references(), PrincipleDialog, test_principle_dialog_saves_user_description(), test_sourced_descriptions_preserve_user_data()

### Community 21 - "solve"
Cohesion: 0.12
Nodes (16): Requirement, textual_requirements(), solve(), test_constraint_truth_and_unknown(), test_mandatory_constraint_filters_only_confirmed_violation(), test_optional_constraint_changes_rating_without_filtering(), test_unknown_optional_constraint_does_not_claim_complete_score(), test_explanation_includes_known_context_and_actual_matrix_evidence() (+8 more)

### Community 23 - "domains.py"
Cohesion: 0.24
Nodes (5): classify_domains(), DomainCandidate, test_ambiguous_domains_are_not_resolved_by_sort_order(), test_domain_from_morphological_forms(), test_repetition_does_not_inflate_evidence()

### Community 24 - "Rule"
Cohesion: 0.20
Nodes (5): Rule, RuleRepository, _rule(), RuleTests, test_identical_recommendations_merge_without_losing_rule_trace()

### Community 25 - "contradictions.py"
Cohesion: 0.32
Nodes (3): Contradiction, detect_general(), detect_physical()

### Community 26 - "load_workbook_lexicon"
Cohesion: 0.38
Nodes (4): load_workbook_lexicon(), test_ambiguous_objects_are_not_guessed(), test_negated_goal_is_not_assumed(), test_workbook_matches_extract_object_and_goal_without_confirming_rule()

### Community 28 - "check_constraints"
Cohesion: 0.33
Nodes (4): check_constraints(), ConstraintCheck, test_length_and_volume_use_distinct_units(), test_named_bounds_convert_units_and_preserve_unknown()

### Community 29 - "sqlalchemy"
Cohesion: 0.05
Nodes (16): data_directory(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), _conditions() (+8 more)

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 152 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **10 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MainWindow` connect `MainWindow` to `create_database_engine`, `main.py`, `test_solution_measurements.py`, `analyze`, `rank`, `DictionaryButton`?**
  _High betweenness centrality (0.094) - this node is a cross-community bridge._
- **Are the 25 inferred relationships involving `MainWindow` (e.g. with `DictionaryButton` and `test_physical_contradiction_is_shown_in_window()`) actually correct?**
  _`MainWindow` has 25 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `matrix_review.py` be split into smaller, more focused modules?**
  _Cohesion score 0.13588850174216027 - nodes in this community are weakly interconnected._
- **Why does `analyze()` connect `analyze` to `MainWindow`, `main.py`, `test_solution_measurements.py`, `sqlalchemy`, `text.py`, `solve`, `domains.py`, `contradictions.py`, `load_workbook_lexicon`?**
  _High betweenness centrality (0.072) - this node is a cross-community bridge._
- **Are the 33 inferred relationships involving `create_database_engine()` (e.g. with `test_gui_edit_affects_application_analysis()` and `test_seed_edit_and_classification_preserve_user_changes()`) actually correct?**
  _`create_database_engine()` has 33 INFERRED edges - model-reasoned connections that need verification._
- **Should `create_database_engine` be split into smaller, more focused modules?**
  _Cohesion score 0.10823529411764705 - nodes in this community are weakly interconnected._