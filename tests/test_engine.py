import unittest

from triz_dss.domain.models import Rule, Truth
from triz_dss.engine.questions import missing_questions
from triz_dss.engine.ranking import rank
from triz_dss.engine.rules import evaluate, infer
from triz_dss.engine.selection import assess_principles
from triz_dss.engine.text import analyze, split_sentences, tokenize


class RuleTests(unittest.TestCase):
    def test_three_valued_logic(self):
        unknown = {"fact": "x", "operator": "equals", "value": 1}
        false = {"fact": "y", "operator": "equals", "value": 2}
        self.assertEqual(evaluate({"not": unknown}, {}), Truth.UNKNOWN)
        self.assertEqual(evaluate({"all": [unknown, false]}, {"y": 1}), Truth.FALSE)
        self.assertEqual(evaluate({"any": [unknown, false]}, {"y": 1}), Truth.UNKNOWN)

    def test_forward_chaining_cycles_and_conflicts(self):
        rules = [Rule("a", {"fact": "start", "operator": "equals", "value": True}, {"b": 1}),
                 Rule("b", {"fact": "b", "operator": "equals", "value": 1}, {"start": False})]
        result = infer(rules, {"start": True})
        self.assertEqual(result.fired_rule_ids, ("a", "b"))
        self.assertTrue(result.facts["start"])
        self.assertEqual(result.conflicts, ("b:start",))

    def test_unknown_operator_rejected(self):
        with self.assertRaises(ValueError):
            evaluate({"fact": "x", "operator": "execute", "value": "code"}, {})

    def test_controlled_facts_ignore_case_but_text_stays_exact(self):
        self.assertEqual(
            evaluate({"fact": "object", "operator": "equals", "value": "сервер"},
                     {"object": "Сервер"}),
            Truth.TRUE,
        )
        self.assertEqual(
            evaluate({"fact": "goal", "operator": "in",
                      "value": ["повысить производительность"]},
                     {"goal": "Повысить производительность"}),
            Truth.TRUE,
        )
        self.assertEqual(
            evaluate({"fact": "custom_rule_X", "operator": "contains", "value": "Щель"},
                     {"custom_rule_X": "Есть щель"}),
            Truth.FALSE,
        )


class RankingTests(unittest.TestCase):
    def test_missing_and_minimized_scores(self):
        rating = rank({"goal": 0.8, "risks": 0.2}, {"goal": 2, "risks": 1, "other": 1})
        self.assertAlmostEqual(rating.score, 80)
        self.assertAlmostEqual(rating.completeness, 2 / 3)
        self.assertAlmostEqual(rating.coverage, 0.75)
        self.assertIsNone(rating.normalized["other"])

    def test_zero_weights_rejected(self):
        with self.assertRaises(ValueError):
            rank({}, {"goal": 0})


class TextTests(unittest.TestCase):
    def test_server_example_is_marked_potential(self):
        session = analyze("Необходимо увеличить производительность сервера без увеличения энергопотребления")
        self.assertEqual(session.facts["object"], "сервер")
        self.assertEqual(session.contradictions[0].kind, "потенциальное техническое")
        self.assertIn("энергопотребления", session.constraints[0].description)

    def test_goal_requires_positive_direction(self):
        for problem in ("Не увеличивать производительность сервера",
                        "Нельзя повысить производительность сервера",
                        "Нужно работать без увеличения производительности сервера",
                        "Необходимо измерить производительность сервера",
                        "Повышать производительность сервера не нужно",
                        "Повышать производительность сервера не требуется",
                        "Нет необходимости повышать производительность сервера"):
            with self.subTest(problem=problem):
                self.assertNotIn("goal", analyze(problem).facts)
        self.assertIn("goal", analyze("Необходимо повысить производительность сервера").facts)

    def test_negated_object_is_not_assumed(self):
        for problem in ("Повысить производительность без сервера",
                        "Не использовать сервер, повысить производительность",
                        "Сервер не нужен, повысить производительность",
                        "Повысить производительность без процессора",
                        "Не процессор, а контроллер должен быть быстрее",
                        "Без сервера и процессора",
                        "Не использовать сервер и процессор"):
            with self.subTest(problem=problem):
                self.assertNotIn("object", analyze(problem).facts)
        self.assertEqual(analyze("Не только сервер, но и процессор").facts.get("object"), "процессор")
        self.assertEqual(analyze("Не повышать температуру процессора").facts.get("object"), "процессор")
        self.assertEqual(analyze("Не допускать перегрев процессора").facts.get("object"), "процессор")
        self.assertEqual(analyze("Сервер не нужен, процессор нужен").facts.get("object"), "процессор")

    def test_multiple_bez_constraints_are_split(self):
        session = analyze("Повысить производительность сервера без увеличения шума "
                          "и без роста затрат.")
        self.assertEqual([item.description for item in session.constraints],
                         ["увеличения шума", "роста затрат"])
        technical = [item for item in session.contradictions if "техническое" in item.kind]
        self.assertEqual(len(technical), 2)
        combined = analyze("Повысить производительность сервера без шума и вибрации.")
        self.assertEqual([item.description for item in combined.constraints], ["шума и вибрации"])

    def test_short_input(self):
        with self.assertRaises(ValueError):
            analyze("тест")

    def test_sentence_split_keeps_negations_and_unions(self):
        parts = split_sentences("Сервер не нужен. Но процессор нужен! Проверить? Да.")
        self.assertEqual(parts, ["Сервер не нужен.", "Но процессор нужен!", "Проверить?", "Да."])

    def test_extracted_facts_have_source_method_and_confidence(self):
        session = analyze("Сервер состоит из процессора и памяти. "
                          "Основная проблема заключается в перегреве. "
                          "Доступные ресурсы: два инженера и неделя времени.")
        object_meta = session.fact_meta["object"]
        self.assertEqual(object_meta.value, "сервер")
        self.assertEqual(object_meta.method, "конструкция")
        self.assertIn("Сервер состоит", object_meta.source)
        self.assertTrue(0 < object_meta.confidence <= 1)
        self.assertFalse(object_meta.confirmed)
        self.assertEqual(session.facts["components"], ("процессора", "памяти"))
        self.assertIn("перегреве", session.facts["problem"])
        self.assertIn("два инженера", session.facts["resources"])

    def test_goal_synonyms_and_required_change(self):
        session = analyze("Нужно поднять быстродействие узла.")
        self.assertEqual(session.facts["goal"], "повысить производительность")
        self.assertEqual(session.facts["change"], "увеличить производительность")
        self.assertIn("быстродействие", session.fact_meta["goal"].source)

    def test_fuzzy_threshold_is_validated(self):
        with self.assertRaises(ValueError):
            analyze("Нужно улучшить работу сервера", fuzzy_threshold=1.5)

    def test_morphology_preserves_negation(self):
        tokens = tokenize("Серверы не потребляют 10 кВт")
        self.assertEqual(tokens[0].lemma, "сервер")
        self.assertIn("не", [token.original for token in tokens])
        self.assertIn("10", [token.original for token in tokens])


class SelectionTests(unittest.TestCase):
    def test_all_principles_and_unknown_matrix(self):
        results = assess_principles({1: {"rules": 1.0, "domain": 0.0, "facts": 1.0}})
        self.assertEqual(len(results), 40)
        self.assertAlmostEqual(results[0].score, 0.55 / 0.70)
        self.assertIn("matrix", results[0].missing)
        self.assertTrue(results[0].accepted)
        self.assertIsNone(results[1].score)
        self.assertFalse(results[1].accepted)

    def test_missing_questions_do_not_repeat(self):
        questions = missing_questions({"object": "сервер"}, {"resources"})
        self.assertEqual([question.id for question in questions], ["domain", "goal", "limits"])


if __name__ == "__main__":
    unittest.main()
