"""Panoptic controller and epoch checks.

Run against the Horus-pinned panoptic.py that the battery installs. This file is
carried here so the battery needs no other source repository. Falsifier map:
F01/F15 test_controller, F02-F06 test_all_transitions, F07/F11 test_missing,
F08/F12 test_conflicts, F08/F10/F14 test_overlap, plus test_invalid, test_remote_veto.
"""
from itertools import product
import unittest
from panoptic import Circuit, CONTROLLER, Epoch


class Logic(unittest.TestCase):
    def test_controller(self):
        for bits in product((False, True), repeat=6):
            facts = dict(zip(("Z", "K", "O", "V", "S", "actual"), bits))
            out, fired = Circuit(CONTROLLER, facts).update({})
            self.assertEqual(fired, ())
            self.assertEqual(out, dict(converged=all(bits[:3]), ascend=all(bits[:5]),
                                       premature=bits[-1] and not all(bits[:5])))

    def test_all_transitions(self):
        self._cut()
        shared = ("and", "A", ("or", "B", "C"))
        rules = {"x": shared, "y": ("or", ("and", ("or", "C", "B"), "A"), "D"),
                 "z": ("not", "A"), "w": ("and", "D", "D")}
        rows = [dict(zip("ABCD", row)) for row in product((False, True), repeat=4)]
        for x, y in product(rows, repeat=2):
            c = Circuit(rules, x)
            self.assertEqual(c.size, 4)
            out, fired = c.update({k: v for k, v in y.items() if v != x[k]})
            a, b, d_c, d = y.values()
            truth = (a and b) or (a and d_c)
            self.assertEqual(out, dict(x=truth, y=truth or d, z=not a, w=d))
            self.assertEqual(out, Circuit(rules, y).update({})[0])
            self.assertEqual(tuple(sorted(set(fired))), fired)
            if all(x[k] == y[k] for k in "ABC"):
                self.assertEqual(fired, () if x == y else (2,))

    def _cut(self):
        # A gate whose output does not change must not wake its readers.
        c = Circuit({"y": ("and", "A", ("or", "B", "C"))}, dict(A=True, B=True, C=False))
        self.assertEqual(c.size, 2)
        out, fired = c.update({"C": True})
        self.assertEqual((out, fired), (dict(y=True), (0,)))
        out, fired = c.update({"B": False, "C": False})
        self.assertEqual((out, fired), (dict(y=False), (0, 1)))

    def test_invalid(self):
        c = Circuit({"f": "a"}, {"a": False})
        for delta in ({"a": True, "b": False}, {"a": 1}):
            with self.assertRaises(ValueError):
                c.update(delta)
            self.assertFalse(c.update({})[0]["f"])
        with self.assertRaises(ValueError):
            Circuit({"f": ["and", "a"]}, {"a": True})


class Tunnel(unittest.TestCase):
    def setUp(self):
        self.e = Epoch("e", "r", {"a": (None, "A"), "b": ("a", "B"), "c": ("a", "C")})
        self.begin("a")
        self.e.seal()

    def step(self, key, action, **kw):
        self.e.observe("e", "r", key, key.upper(), action, **kw)

    def begin(self, key):
        self.step(key, "send")
        self.step(key, "start")

    def finish(self, key, passed=True):
        self.step(key, "finish", passed=passed, evidence="read-" + key)
        self.assertFalse(self.e.report()["ascend"])
        self.step(key, "ack")

    def test_overlap(self):
        self.step("b", "send")
        self.begin("c")
        self.finish("c")
        self.assertEqual(self.e.report()["states"]["b"], "in_flight")
        self.assertTrue(self.e.report(actual=True)["premature"])
        self.step("b", "start")
        self.finish("b")
        self.finish("a")
        self.assertTrue(self.e.report()["ascend"])
        self.assertEqual(len(self.e.events), 12)
        self.e.invalidate()
        self.assertFalse(self.e.report()["ascend"])

    def test_remote_veto(self):
        for k in "bc":
            self.begin(k)
            self.finish(k, k == "c")
        self.finish("a")
        self.assertTrue(self.e.report()["converged"])
        self.assertFalse(self.e.report()["ascend"])

    def test_missing(self):
        with self.assertRaises(ValueError):
            self.finish("a")
        self.assertFalse(self.e.report()["ascend"])

    def test_conflicts(self):
        def fresh(state="send"):
            e = Epoch("e", "r", {"b": (None, "B")})
            steps = ("send", "start", "finish")
            for action in steps[:steps.index(state) + 1]:
                kw = dict(passed=True, evidence="read") if action == "finish" else {}
                e.observe("e", "r", "b", "B", action, **kw)
            return e
        # Each event is legal except for the one named flaw. A flawed event must
        # be refused, poison the epoch and leave the recorded events unchanged.
        good = dict(passed=True, evidence="read")
        cases = [
            ("old revision", "send", ("e", "old", "b", "B", "start"), {}),
            ("other epoch", "send", ("x", "r", "b", "B", "start"), {}),
            ("unknown ticket", "send", ("e", "r", "z", "B", "start"), {}),
            ("wrong node", "send", ("e", "r", "b", "C", "start"), {}),
            ("ack before finish", "start", ("e", "r", "b", "B", "ack"), {}),
            ("duplicate send", "send", ("e", "r", "b", "B", "send"), {}),
            ("finish before start", "send", ("e", "r", "b", "B", "finish"), good),
            ("finish by wrong node", "start", ("e", "r", "b", "C", "finish"), good),
            ("finish without evidence", "start", ("e", "r", "b", "B", "finish"), dict(passed=True)),
            ("finish with empty evidence", "start", ("e", "r", "b", "B", "finish"), dict(passed=True, evidence="")),
            ("finish with non-Boolean verdict", "start", ("e", "r", "b", "B", "finish"), dict(passed=1, evidence="read")),
            ("verdict on a start", "send", ("e", "r", "b", "B", "start"), dict(passed=True)),
            ("unknown action", "send", ("e", "r", "b", "B", "skip"), {}),
            ("second finish", "finish", ("e", "r", "b", "B", "finish"), good),
        ]
        for name, state, event, kw in cases:
            e = fresh(state)
            seen = len(e.events)
            with self.assertRaises(ValueError, msg=name):
                e.observe(*event, **kw)
            self.assertEqual(len(e.events), seen, name)
            self.assertFalse(e.report()["ascend"], name)
            with self.assertRaises(ValueError, msg="poisoned " + name):
                e.observe("e", "r", "b", "B", "ack")
        # A root cannot be sent after the plan is sealed.
        e = Epoch("e", "r", {"b": (None, "B")})
        e.seal()
        with self.assertRaises(ValueError):
            e.observe("e", "r", "b", "B", "send")
        # A child cannot be sent before its parent is active.
        e = Epoch("e", "r", {"a": (None, "A"), "b": ("a", "B")})
        e.observe("e", "r", "a", "A", "send")
        with self.assertRaises(ValueError):
            e.observe("e", "r", "b", "B", "send")
        for plan in ({}, {"a": ("a", "A")}, {"a": ("b", "A")}, {"a": (None, "")}):
            with self.assertRaises(ValueError):
                Epoch("e", "r", plan)
