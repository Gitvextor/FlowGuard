import unittest
from scripts.evaluate import metrics


class MetricsTests(unittest.TestCase):
    def test_errors_count_against_recall_and_accuracy(self):
        result = metrics(
            ["MAIN_TASK", "NECESSARY_DETOUR", "DISTRACTION"],
            ["MAIN_TASK", None, "MAIN_TASK"],
        )
        self.assertAlmostEqual(result["accuracy"], 1 / 3)
        self.assertEqual(result["unavailable"], 1)
        self.assertEqual(result["necessary_detour_recall"], 0)
        self.assertAlmostEqual(result["per_class"]["MAIN_TASK"]["precision"], 0.5)

    def test_perfect_three_class_metrics(self):
        labels = ["MAIN_TASK", "NECESSARY_DETOUR", "DISTRACTION"]
        result = metrics(labels, labels)
        self.assertEqual(result["macro_f1"], 1)
        self.assertEqual(result["necessary_detour_recall"], 1)

    def test_misaligned_or_unknown_labels_rejected(self):
        for expected, predicted in [
            ([], []),
            (["MAIN_TASK"], []),
            (["MAIN_TASK"], ["WRONG"]),
        ]:
            with self.assertRaises(ValueError):
                metrics(expected, predicted)
