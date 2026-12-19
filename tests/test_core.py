"""Tests for the independent allocation engine."""

import importlib.util
from pathlib import Path
import sys
import unittest

PATH = Path(__file__).resolve().parents[1] / "custom_components" / "dynamic_load_management" / "core.py"
spec = importlib.util.spec_from_file_location("dlm_core", PATH)
core = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = core
spec.loader.exec_module(core)

PHASES = ("l1", "l2", "l3")


def node(id="root", parent=None, limit=32, measured=0):
    return core.Node(id, parent, dict.fromkeys(PHASES, limit), dict.fromkeys(PHASES, measured))


def charger(id="one", node_id="root", phases=PHASES, request=16, actual=0, priority=1):
    return core.Charger(id, node_id, phases, request, dict.fromkeys(phases, actual), priority=priority)


class AllocationTests(unittest.TestCase):
    def test_existing_ev_is_not_counted_twice(self):
        result = core.allocate([node(limit=20, measured=16)], [charger(request=16, actual=10)], margin=1)
        self.assertEqual(result, {"one": 13})

    def test_ancestor_and_single_phase_limits(self):
        root = node(limit=20, measured=10)
        branch = node("branch", "root", limit=32, measured=0)
        result = core.allocate([root, branch], [charger(node_id="branch", phases=("l2",))], margin=1)
        self.assertEqual(result, {"one": 9})

    def test_priority_and_minimum(self):
        chargers = [charger("later", priority=2), charger("first", priority=1)]
        self.assertEqual(core.allocate([node(limit=20)], chargers, margin=1), {"later": 0, "first": 16})

    def test_fractional_request_is_never_rounded_up(self):
        self.assertEqual(core.allocate([node()], [charger(request=6.9)], margin=0), {"one": 6})

    def test_inconsistent_ev_measurement_is_rejected(self):
        with self.assertRaises(ValueError):
            core.allocate([node(limit=10)], [charger(actual=9)], margin=1)

    def test_cycles_and_unknown_parent_rejected(self):
        for nodes in ([node(parent="missing")], [node(parent="root")]):
            with self.subTest(nodes=nodes), self.assertRaises(ValueError):
                core.allocate(nodes, [charger()])

    def test_bad_values_rejected(self):
        for invalid in (float("nan"), float("inf"), -1, True):
            with self.subTest(request=invalid), self.assertRaises(ValueError):
                core.allocate([node()], [charger(request=invalid)])

    def test_negative_distribution_current_accounts_for_export(self):
        result = core.allocate(
            [node(limit=20, measured=-5)],
            [charger(request=16, actual=8)],
            margin=1,
        )
        self.assertEqual(result, {"one": 16})

    def test_negative_charger_current_is_rejected(self):
        with self.assertRaises(ValueError):
            core.allocate([node()], [charger(actual=-1)])


if __name__ == "__main__":
    unittest.main()
