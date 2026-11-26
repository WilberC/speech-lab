"""Checks the text normalization and error rates used by the benchmark."""

import unittest

from benchmark_metrics import cer, normalize, wer


class NormalizeTests(unittest.TestCase):
    def test_lowercases_and_drops_punctuation_but_keeps_accents(self):
        self.assertEqual(normalize("¿Típico, Día?  Escolar."), "típico día escolar")

    def test_keeps_apostrophes_inside_words(self):
        self.assertEqual(normalize("It's the dog's toy!"), "it's the dog's toy")


class ErrorRateTests(unittest.TestCase):
    def test_identical_text_after_normalization_has_zero_error(self):
        self.assertEqual(wer("Hola, mundo.", "hola mundo"), 0.0)
        self.assertEqual(cer("Hola, mundo.", "hola mundo"), 0.0)

    def test_wer_counts_substitutions_deletions_and_insertions(self):
        # one deletion ("la") over five reference words
        self.assertAlmostEqual(wer("que inspira a la colaboración", "que inspira a colaboración"), 0.2)
        # one substitution and one insertion over three reference words
        self.assertAlmostEqual(wer("el gato negro", "el perro negro ya"), 2 / 3)

    def test_cer_is_measured_on_characters(self):
        self.assertAlmostEqual(cer("casa", "cosa"), 0.25)

    def test_empty_reference_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "reference"):
            wer("", "algo")


if __name__ == "__main__":
    unittest.main()
