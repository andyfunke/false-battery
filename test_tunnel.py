"""Extra checks on the shipped Parallax observation classes.

They add to the observation tests taken from the Parallax repository: a gate
whose value does not change must wake nobody, and every refused event must
poison the epoch and leave its recorded events unchanged. The worker supplies
the pinned, shipped parallax module as `parallax`.
"""
import unittest
from parallax import Circuit, Epoch


class Strict(unittest.TestCase):
    def test_unchanged_gate_wakes_no_reader(self):
        # A gate whose output does not change must not wake its readers.
        c = Circuit({"y": ("and", "A", ("or", "B", "C"))}, dict(A=True, B=True, C=False))
        self.assertEqual(c.size, 2)
        out, fired = c.update({"C": True})
        self.assertEqual((out, fired), (dict(y=True), (0,)))
        out, fired = c.update({"B": False, "C": False})
        self.assertEqual((out, fired), (dict(y=False), (0, 1)))

    def test_every_refused_event_poisons_and_leaves_events_unchanged(self):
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
