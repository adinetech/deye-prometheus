"""Regression tests for parameter register definitions and decoding.

Run with: python -m unittest discover -s tests
(No third-party dependencies: parameters.py and decoders.py are stdlib-only.)
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from decoders import decode  # noqa: E402
from parameters import PARAMETERS  # noqa: E402


def _param(name):
    return next(p for p in PARAMETERS if p["name"] == name)


class TestTotalEnergyBought(unittest.TestCase):
    def test_uses_32bit_registers_from_reference_map(self):
        # HA/deye_hybrid.yaml lists registers [0x004E, 0x0050] for this
        # lifetime counter; rule 3 is unsigned 32-bit (lo, hi) in decoders.py.
        param = _param("Total Energy Bought")
        self.assertEqual(param["rule"], 3)
        self.assertEqual(param["registers"], [0x004E, 0x0050])

    def test_decodes_past_16bit_boundary(self):
        # Just past 6553.5 kWh the low register wraps to 0 and the high
        # register increments; the value must not drop back to 0.
        param = _param("Total Energy Bought")
        self.assertAlmostEqual(decode(param, {0x004E: 0xFFFF, 0x0050: 0}), 6553.5)
        self.assertAlmostEqual(decode(param, {0x004E: 0, 0x0050: 1}), 6553.6)
        self.assertAlmostEqual(
            decode(param, {0x004E: 0xFFFF, 0x0050: 1}), 13107.1
        )

    def test_all_lifetime_energy_totals_are_32bit(self):
        # Every "Total ..." kWh counter is a lifetime total, so none of them
        # may use a single 16-bit register (which would wrap at 6553.5 kWh
        # at scale 0.1).
        for param in PARAMETERS:
            if param["name"].startswith("Total ") and param.get("uom") == "kWh":
                with self.subTest(param=param["name"]):
                    self.assertIn(param["rule"], (3, 4))
                    self.assertEqual(len(param["registers"]), 2)


if __name__ == "__main__":
    unittest.main()
