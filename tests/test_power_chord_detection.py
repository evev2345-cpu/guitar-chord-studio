import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine'))

from chord_display_cleanup import stabilize
from chord_web_analysis import predictions
from harmonic_context import enrich


class PowerChordDetectionTest(unittest.TestCase):
    def setUp(self):
        self.grid = np.arange(201) / 100
        self.frames = np.zeros((len(self.grid), 88))

    def set_note(self, midi, start, end):
        self.frames[(self.grid >= start) & (self.grid < end), midi - 21] = .9

    def candidates_at_center(self, width):
        times = np.array([1.0])
        raw = predictions(self.grid, self.frames, times, width)
        display = stabilize(times, raw)
        context = enrich(self.grid, self.frames, times, width, raw, display)
        return raw[0]['top3'], context[0]['top3']

    def test_sustained_e_and_b_rank_as_e5(self):
        self.set_note(40, .2, 1.8)
        self.set_note(47, .2, 1.8)
        self.set_note(52, .4, 1.6)
        for width in (.2, .4):
            with self.subTest(width=width):
                for candidates in self.candidates_at_center(width):
                    self.assertEqual([c['symbol'] for c in candidates], ['E5'])

    def test_brief_e_and_b_in_major_or_minor_arpeggio_do_not_rank_as_e5(self):
        for third, symbol in ((44, 'E'), (43, 'Em')):
            with self.subTest(symbol=symbol):
                self.frames.fill(0)
                self.set_note(40, .75, 1.16)
                self.set_note(47, .85, 1.16)
                self.set_note(third, 1.23, 1.35)
                for width in (.2, .4):
                    with self.subTest(width=width):
                        raw, context = self.candidates_at_center(width)
                        self.assertNotIn('E5', [c['symbol'] for c in raw + context])
                        self.assertEqual(context[0]['symbol'], symbol)

    def test_short_isolated_dyad_does_not_rank_as_e5(self):
        self.set_note(40, .96, 1.04)
        self.set_note(47, .96, 1.04)
        raw, context = self.candidates_at_center(.2)
        self.assertNotIn('E5', [c['symbol'] for c in raw + context])

    def test_complete_major_and_minor_triads_keep_their_ranking(self):
        for third, symbol in ((44, 'E'), (43, 'Em')):
            with self.subTest(symbol=symbol):
                self.frames.fill(0)
                for midi in (40, 47, third):
                    self.set_note(midi, .2, 1.8)
                for candidates in self.candidates_at_center(.2):
                    self.assertEqual(candidates[0]['symbol'], symbol)
