# Graph Report - triz  (2026-12-12)

## Corpus Check
- 91 files · ~82,056 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 15 file(s) not represented in the graph (top: .sqlite 12, (none) 1, .cmd 1)

## Summary
- 622 nodes · 1880 edges · 28 communities (20 shown, 8 thin omitted)
- Extraction: 82% EXTRACTED · 18% INFERRED · 0% AMBIGUOUS · INFERRED: 345 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `d0665784`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_engine.py
- seed_parameters
- infrastructure/models.py
- create_database_engine
- MainWindow
- main.py
- test_solution_measurements.py
- xlsx_dictionary.py
- domain/models.py
- Domain
- analyze
- rank
- triz-dss
- main.py
- PrincipleDialog
- solve
- database.py
- matrix_review.py
- template_dialog.py
- 0007_server_goal.py
- check_constraints
- sqlalchemy

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 65 edges
2. `solve()` - 47 edges
3. `create_database_engine()` - 47 edges
4. `migrate()` - 46 edges
5. `seed_principles()` - 37 edges
6. `analyze()` - 36 edges
7. `seed_expert_knowledge()` - 26 edges
8. `Principle` - 26 edges
9. `SolutionTemplate` - 23 edges
10. `ProductionRule` - 22 edges

## Surprising Connections (you probably didn't know these)
- `test_physical_contradiction_is_shown_in_window()` --calls--> `MainWindow`  [INFERRED]
  tests/test_contradictions.py → src/triz_dss/main.py
- `test_gui_all_zero_weights_and_restore()` --uses--> `MainWindow`  [INFERRED]
  tests/test_reweight.py → src/triz_dss/main.py
- `test_weight_changes_do_not_reanalyze()` --uses--> `MainWindow`  [INFERRED]
  tests/test_reweight.py → src/triz_dss/main.py
- `test_constraint_truth_and_unknown()` --calls--> `check_constraints()`  [INFERRED]
  tests/test_constraints.py → src/triz_dss/engine/constraints.py
- `test_non_performance_goal_does_not_invent_performance_contradiction()` --calls--> `analyze()`  [INFERRED]
  tests/test_solution_measurements.py → src/triz_dss/engine/text.py

## Import Cycles
- None detected.

## Communities (28 total, 8 thin omitted)

### Community 0 - "test_engine.py"
Cohesion: 0.18
Nodes (3): missing_questions(), Question, SelectionTests

### Community 1 - "seed_parameters"
Cohesion: 0.28
Nodes (11): import_matrix(), lookup_matrix(), MatrixEntry, seed_agreed_matrix_cells(), seed_parameters(), test_migration_and_matrix_import(), test_corroborated_previous_values_are_available_and_edits_survive(), test_matrix_seed_preserves_edits_and_leaves_uncorroborated_unknown() (+3 more)

### Community 2 - "infrastructure/models.py"
Cohesion: 0.17
Nodes (9): Base, KnowledgeSource, MatrixCell, MatrixPrinciple, Parameter, Principle, PrincipleReference, seed_verified_matrix_cells() (+1 more)

### Community 3 - "create_database_engine"
Cohesion: 0.07
Nodes (42): create_database_engine(), migrate(), seed_domains(), load_expert_knowledge(), seed_expert_knowledge(), seed_principle_references(), applicable_questions(), create_rule() (+34 more)

### Community 4 - "MainWindow"
Cohesion: 0.06
Nodes (15): EvaluationDialog, MainWindow, TemplateDialog, test_dialog_filters_then_restores_and_resets(), edit(), test_user_measurement_filters_only_selected_solution_and_can_be_cleared(), test_ambiguous_domain_is_shown_for_user_selection(), test_analysis_window() (+7 more)

### Community 5 - "main.py"
Cohesion: 0.16
Nodes (10): apply_overrides(), ApplicationSetting, load_weights(), save_weights(), validate_weights(), test_unknown_override_rejected(), test_user_overrides_are_isolated_and_take_priority(), test_corrupt_saved_weights_fall_back_without_overwrite() (+2 more)

### Community 6 - "test_solution_measurements.py"
Cohesion: 0.16
Nodes (11): Measure, quantitative_requirements(), Bound, extract_quantities(), Quantity, test_comparison_negation_and_unit_prefixes(), test_extract_numbers_units_boundaries_and_original_offsets(), test_quantities_available_in_session() (+3 more)

### Community 7 - "xlsx_dictionary.py"
Cohesion: 0.06
Nodes (31): DictionaryButton, DictionaryJob, LexicalAlias, ProductionRule, SolutionTemplate, apply_dictionary(), DictionaryPlan, _flag() (+23 more)

### Community 8 - "domain/models.py"
Cohesion: 0.14
Nodes (12): Rule, RuleRepository, Truth, scores_for(), validate_scores(), evaluate(), infer(), InferenceResult (+4 more)

### Community 9 - "Domain"
Cohesion: 0.21
Nodes (11): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), update_domain(), Domain (+3 more)

### Community 10 - "analyze"
Cohesion: 0.05
Nodes (30): Constraint, Contradiction, detect_general(), detect_physical(), classify_domains(), DomainCandidate, analyze(), _morphology() (+22 more)

### Community 11 - "rank"
Cohesion: 0.15
Nodes (14): rank(), Rating, assess_principles(), PrincipleAssessment, Recommendation, reweight(), Template, WorkflowResult (+6 more)

### Community 19 - "main.py"
Cohesion: 0.13
Nodes (6): AnalysisSession, task_requirements(), test_bad_inputs_and_unscored_options(), test_hard_soft_and_numeric_requirements(), test_measured_effect_has_priority(), test_trace_only_contains_producers_and_used_facts()

### Community 21 - "solve"
Cohesion: 0.11
Nodes (19): Requirement, textual_requirements(), solve(), test_constraint_truth_and_unknown(), test_mandatory_constraint_filters_only_confirmed_violation(), test_optional_constraint_changes_rating_without_filtering(), test_unknown_optional_constraint_does_not_claim_complete_score(), test_eight_scores_are_local_and_reweightable() (+11 more)

### Community 22 - "database.py"
Cohesion: 0.15
Nodes (4): data_directory(), old_conditions(), test_upgrade_updates_only_unchanged_default_rules(), test_full_startup_initializes_isolated_database()

### Community 23 - "matrix_review.py"
Cohesion: 0.19
Nodes (6): _coordinate(), _Review, _Revision, seed_classical_matrix(), seed_corroborated_matrix_cells(), _seed_matrix_resource()

### Community 24 - "template_dialog.py"
Cohesion: 0.39
Nodes (3): delete_template(), list_templates(), update_template()

### Community 25 - "0007_server_goal.py"
Cohesion: 0.70
Nodes (4): _conditions(), downgrade(), _rewrite(), upgrade()

### Community 28 - "check_constraints"
Cohesion: 0.27
Nodes (7): ConstraintStatus, _limit(), verified_checks(), check_constraints(), ConstraintCheck, test_length_and_volume_use_distinct_units(), test_named_bounds_convert_units_and_preserve_unknown()

### Community 29 - "sqlalchemy"
Cohesion: 0.11
Nodes (9): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade() (+1 more)

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 167 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **8 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MainWindow` connect `MainWindow` to `infrastructure/models.py`, `create_database_engine`, `main.py`, `xlsx_dictionary.py`, `analyze`, `rank`, `main.py`, `solve`, `check_constraints`?**
  _High betweenness centrality (0.116) - this node is a cross-community bridge._
- **Are the 33 inferred relationships involving `MainWindow` (e.g. with `DictionaryButton` and `AnalysisSession`) actually correct?**
  _`MainWindow` has 33 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `create_database_engine` be split into smaller, more focused modules?**
  _Cohesion score 0.06978253813696851 - nodes in this community are weakly interconnected._
- **Why does `solve()` connect `solve` to `create_database_engine`, `test_solution_measurements.py`, `domain/models.py`, `rank`, `main.py`, `check_constraints`?**
  _High betweenness centrality (0.071) - this node is a cross-community bridge._
- **Are the 13 inferred relationships involving `solve()` (e.g. with `ConstraintStatus` and `Rule`) actually correct?**
  _`solve()` has 13 INFERRED edges - model-reasoned connections that need verification._
- **Should `MainWindow` be split into smaller, more focused modules?**
  _Cohesion score 0.05803571428571429 - nodes in this community are weakly interconnected._