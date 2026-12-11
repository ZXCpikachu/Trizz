# Graph Report - triz  (2026-12-11)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 452 nodes · 1287 edges · 18 communities (11 shown, 7 thin omitted)
- Extraction: 84% EXTRACTED · 16% INFERRED · 0% AMBIGUOUS · INFERRED: 211 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `b569c055`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- create_database_engine
- create_database_engine
- domain/models.py
- matrix_review.py
- MainWindow
- Principle
- workflow.py
- domain_repository.py
- database.py
- main.py
- pytest
- triz-dss

## God Nodes (most connected - your core abstractions)
1. `create_database_engine()` - 41 edges
2. `MainWindow` - 40 edges
3. `migrate()` - 40 edges
4. `seed_principles()` - 32 edges
5. `solve()` - 28 edges
6. `analyze()` - 26 edges
7. `seed_expert_knowledge()` - 22 edges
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
- `test_create_and_delete_rule_through_dialog()` --uses--> `RuleDialog`  [INFERRED]
  tests/test_rule_editor.py → src/triz_dss/rule_dialog.py
- `test_custom_rule_created_using_form()` --uses--> `RuleDialog`  [INFERRED]
  tests/test_rule_editor.py → src/triz_dss/rule_dialog.py

## Import Cycles
- None detected.

## Communities (18 total, 7 thin omitted)

### Community 0 - "create_database_engine"
Cohesion: 0.13
Nodes (22): create_database_engine(), migrate(), load_expert_knowledge(), seed_expert_knowledge(), seed_principles(), main(), test_disabled_principle_removes_linked_recommendation(), test_empty_database_does_not_fall_back_to_builtin_rules() (+14 more)

### Community 1 - "create_database_engine"
Cohesion: 0.09
Nodes (14): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), _conditions(), downgrade() (+6 more)

### Community 2 - "domain/models.py"
Cohesion: 0.06
Nodes (29): AnalysisSession, Constraint, Contradiction, detect_general(), detect_physical(), classify_domains(), DomainCandidate, Bound (+21 more)

### Community 3 - "matrix_review.py"
Cohesion: 0.14
Nodes (23): import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), _Review, _Revision, seed_classical_matrix(), KnowledgeSource (+15 more)

### Community 4 - "MainWindow"
Cohesion: 0.10
Nodes (9): MainWindow, PrincipleDialog, test_ambiguous_domain_is_shown_for_user_selection(), test_analysis_window(), test_changing_task_clears_previous_answers(), test_conditional_recommendation_requires_answer(), test_manual_correction_changes_recommendations_and_missing_questions(), test_new_task_clears_previous_answers() (+1 more)

### Community 5 - "Principle"
Cohesion: 0.19
Nodes (13): Base, Principle, ProductionRule, SolutionTemplate, create_template(), delete_template(), list_templates(), update_template() (+5 more)

### Community 6 - "workflow.py"
Cohesion: 0.06
Nodes (37): ConstraintStatus, Rule, RuleRepository, Truth, check_constraints(), ConstraintCheck, Requirement, rank() (+29 more)

### Community 7 - "domain_repository.py"
Cohesion: 0.19
Nodes (13): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), seed_domains(), update_domain() (+5 more)

### Community 9 - "database.py"
Cohesion: 0.10
Nodes (11): data_directory(), old_conditions(), test_upgrade_updates_only_unchanged_default_rules(), test_full_startup_initializes_isolated_database(), main(), read_academy(), read_foundation(), read_kaplan() (+3 more)

### Community 10 - "main.py"
Cohesion: 0.10
Nodes (9): missing_questions(), Question, applicable_questions(), create_rule(), delete_rule(), set_rule_enabled(), workbook_scenario_questions(), RuleDialog (+1 more)

### Community 11 - "pytest"
Cohesion: 0.14
Nodes (10): apply_overrides(), ApplicationSetting, load_weights(), save_weights(), validate_weights(), test_unknown_override_rejected(), test_user_overrides_are_isolated_and_take_priority(), test_corrupt_saved_weights_fall_back_without_overwrite() (+2 more)

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 113 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **7 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MainWindow` connect `MainWindow` to `create_database_engine`, `domain/models.py`, `workflow.py`, `domain_repository.py`, `main.py`, `pytest`?**
  _High betweenness centrality (0.090) - this node is a cross-community bridge._
- **Are the 28 inferred relationships involving `create_database_engine()` (e.g. with `test_gui_edit_affects_application_analysis()` and `test_seed_edit_and_classification_preserve_user_changes()`) actually correct?**
  _`create_database_engine()` has 28 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `create_database_engine` be split into smaller, more focused modules?**
  _Cohesion score 0.13333333333333333 - nodes in this community are weakly interconnected._
- **Why does `analyze()` connect `domain/models.py` to `main.py`, `domain_repository.py`?**
  _High betweenness centrality (0.080) - this node is a cross-community bridge._
- **Are the 18 inferred relationships involving `MainWindow` (e.g. with `test_physical_contradiction_is_shown_in_window()` and `test_gui_edit_affects_application_analysis()`) actually correct?**
  _`MainWindow` has 18 INFERRED edges - model-reasoned connections that need verification._
- **Should `create_database_engine` be split into smaller, more focused modules?**
  _Cohesion score 0.08846153846153847 - nodes in this community are weakly interconnected._