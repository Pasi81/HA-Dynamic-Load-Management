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


def node(id="root", parent=None, limit=32, measured=0, max_power_w=None, measured_power_w=None):
    return core.Node(
        id, parent, dict.fromkeys(PHASES, limit), dict.fromkeys(PHASES, measured),
        max_power_w, measured_power_w,
    )


def charger(
    id="one",
    node_id="root",
    phases=PHASES,
    request=16,
    actual=0,
    priority=1,
    actual_power_w=0,
    battery=False,
):
    return core.Charger(
        id, node_id, phases, request, dict.fromkeys(phases, actual),
        priority=priority, actual_power_w=actual_power_w, battery=battery,
    )


class AllocationTests(unittest.TestCase):
    def test_infers_phase_and_conservative_whole_amp_currents_from_power(self):
        phases, currents = core.infer_phase_currents(3999)
        self.assertEqual(phases, ("l1",))
        self.assertEqual(currents, {"l1": 18})

        phases, currents = core.infer_phase_currents(4000)
        self.assertEqual(phases, PHASES)
        self.assertEqual(currents, {"l1": 6, "l2": 6, "l3": 6})

        phases, currents = core.infer_phase_currents(3500, 3000)
        self.assertEqual(phases, PHASES)
        self.assertEqual(currents, {"l1": 6, "l2": 6, "l3": 6})

        self.assertEqual(core.infer_phase_currents(0), (("l1",), {"l1": 0}))

    def test_inferred_phase_current_rejects_invalid_power_or_threshold(self):
        for power, threshold in ((-1, 4000), (float("nan"), 4000), (100, 0)):
            with self.subTest(power=power, threshold=threshold), self.assertRaises(ValueError):
                core.infer_phase_currents(power, threshold)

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
        self.assertEqual(core.allocate([node(limit=20)], chargers, margin=1), {"later": 6, "first": 13})

    def test_requesting_chargers_get_minimum_before_priority_extras(self):
        chargers = [
            charger("first", phases=("l1",), priority=1),
            charger("second", phases=("l1",), priority=2),
            charger("third", phases=("l1",), priority=3),
        ]

        result = core.allocate([node(limit=32, measured=8)], chargers, margin=1)

        self.assertEqual(result, {"first": 11, "second": 6, "third": 6})

    def test_charger_without_a_request_does_not_reserve_minimum_current(self):
        chargers = [
            charger("first", phases=("l1",), priority=1),
            charger("second", phases=("l1",), priority=2),
            charger("idle", phases=("l1",), request=0, priority=3),
        ]

        result = core.allocate([node(limit=32, measured=8)], chargers, margin=1)

        self.assertEqual(result, {"first": 16, "second": 7, "idle": 0})

    def test_insufficient_capacity_grants_complete_minimums_by_priority(self):
        chargers = [
            charger("first", phases=("l1",), priority=1),
            charger("second", phases=("l1",), priority=2),
        ]

        result = core.allocate([node(limit=10)], chargers, margin=1)

        self.assertEqual(result, {"first": 9, "second": 0})

    def test_fractional_request_is_never_rounded_up(self):
        self.assertEqual(core.allocate([node()], [charger(request=6.9)], margin=0), {"one": 6})

    def test_maximum_allocation_ignores_request_but_preserves_shared_capacity(self):
        limited = node(limit=10)
        first = charger("first", request=6, priority=1)
        second = charger("second", request=6, priority=2)

        self.assertEqual(core.allocate([limited], [first, second], margin=1), {"first": 6, "second": 0})
        self.assertEqual(core.allocate_maximum([limited], [first, second], margin=1), {
            "first": 9,
            "second": 0,
        })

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

    def test_signed_battery_flow_is_removed_from_net_distribution_load(self):
        result = core.allocate(
            [node(limit=10, measured=-5)],
            [charger(phases=("l1",), actual=-5, actual_power_w=-1150, battery=True)],
            margin=1,
        )

        self.assertEqual(result, {"one": 9})

    def test_power_limit_caps_current_using_phase_count(self):
        result = core.allocate(
            [node(limit=32, max_power_w=4000, measured_power_w=1000)],
            [charger(phases=("l1",), request=16)],
            margin=0,
        )
        self.assertEqual(result, {"one": 13})

    def test_three_phase_sixteen_amp_nominal_power_is_11040_watts(self):
        result = core.allocate(
            [node(limit=32, max_power_w=11040, measured_power_w=0)],
            [charger(request=16)],
            margin=0,
        )
        self.assertEqual(result, {"one": 16})

    def test_measured_charger_power_is_removed_from_distribution_load(self):
        result = core.allocate(
            [node(limit=32, max_power_w=4000, measured_power_w=3500)],
            [charger(phases=("l1",), request=16, actual_power_w=3000)],
            margin=0,
        )
        self.assertEqual(result, {"one": 15})

    def test_ancestor_power_limit_caps_descendant_chargers(self):
        root = node(max_power_w=5000, measured_power_w=3000)
        branch = node("branch", "root")
        result = core.allocate(
            [root, branch],
            [charger(node_id="branch", phases=("l1",), request=16)],
            margin=0,
        )
        self.assertEqual(result, {"one": 8})

    def test_invalid_power_measurements_and_limits_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "power"):
            core.allocate(
                [node(max_power_w=4000, measured_power_w=None)],
                [charger()],
            )
        with self.assertRaisesRegex(ValueError, "power"):
            core.allocate(
                [node(max_power_w=float("nan"), measured_power_w=0)],
                [charger()],
            )
        with self.assertRaisesRegex(ValueError, "power"):
            core.allocate(
                [node()],
                [charger(actual_power_w=-1)],
            )


if __name__ == "__main__":
    unittest.main()
