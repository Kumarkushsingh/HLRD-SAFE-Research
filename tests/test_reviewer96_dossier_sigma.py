"""Regression coverage for Unicode Sigma in read-only review presentations."""
import unittest
from reviewer96 import dossier54295 as dossier


class DossierSigmaTests(unittest.TestCase):
    def test_sigma_is_a_letter_not_a_summation_operator(self):
        self.assertEqual(dossier._plain('Σ'), r'\ensuremath{\Sigma}')
        self.assertEqual(dossier._plain('∑'), r'\ensuremath{\sum}')

    def test_sigma_in_dossier_text_table_and_literal_appendix(self):
        markdown = (
            '# Review Σ\n\n'
            '| Item | Value |\n| --- | --- |\n| Symbol | Σ |\n\n'
            '```json\n{"note": "Σ remains a letter", "tex": "\\\\input{untrusted}"}\n```\n\n'
            '\\[\n\\sum_{k\\in N}x_{ik}=1\n\\]\n'
        )
        before = markdown.encode('utf-8')
        body, counts = dossier.dossier_to_tex(markdown)
        self.assertEqual(markdown.encode('utf-8'), before)
        self.assertIn(r'\ensuremath{\Sigma}', body)
        self.assertNotIn('Σ', body)
        self.assertEqual(counts, {'math_displays': 1, 'literal_appendices': 1})
        self.assertIn(r'\sum_{k\in N}x_{ik}=1', body)
        self.assertNotIn(r'\input{untrusted}', body)

    def test_unsupported_characters_and_unsafe_math_still_block(self):
        with self.assertRaisesRegex(ValueError, 'Unsupported text character'):
            dossier._plain('😀')
        with self.assertRaisesRegex(ValueError, 'Unsupported command'):
            dossier._safe_math(r'\input{untrusted}')


if __name__ == '__main__':
    unittest.main()
