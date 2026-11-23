import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import _support

SUMMARY_PREFIX = "[CONTEXT COMPACTION — REFERENCE ONLY] Earlier turns were compacted into the summary below."


def summary(extra=""):
    return {"role": "user", "content": f"{SUMMARY_PREFIX} {extra}".rstrip()}


def hint_message(marker):
    return {
        "role": "user",
        "content": "hello",
        "api_content": (
            "hello\n\n<EXTREMELY_IMPORTANT>\n"
            f"{marker}\n"
            "</EXTREMELY_IMPORTANT>"
        ),
    }


class CompactionRepairTests(unittest.TestCase):
    """Skill discovery survives compaction on hosts without a native index."""

    def setUp(self):
        self.plugin = _support.load_plugin_module()
        self.ctx = _support.FakeCtx()
        self.plugin.register(self.ctx)

    def fire(self, history, *, first=False, session="test-session", platform="cli"):
        return _support.fire_pre_llm(
            self.ctx,
            session_id=session,
            conversation_history=history,
            is_first_turn=first,
            platform=platform,
        )

    def test_first_turn_injects(self):
        result = self.fire([], first=True)
        self.assertIsInstance(result, dict)
        self.assertIn(self.plugin.BOOTSTRAP_MARKER, result["context"])

    def test_marker_in_api_content_suppresses_repair(self):
        history = [hint_message(self.plugin.BOOTSTRAP_MARKER)]
        self.assertIsNone(self.fire(history, session="marker-session"))

    def test_compaction_repairs_once(self):
        self.fire([], first=True)
        history = [summary()]
        repaired = self.fire(history)
        self.assertIsInstance(repaired, dict)
        self.assertIn(self.plugin.BOOTSTRAP_MARKER, repaired["context"])
        self.assertIsNone(self.fire(history))

    def test_new_compaction_repairs_again(self):
        self.fire([], first=True)
        self.assertIsInstance(self.fire([summary("first")]), dict)
        self.assertIsInstance(self.fire([summary("second")]), dict)

    def test_marker_only_in_summary_is_not_active(self):
        self.fire([], first=True)
        history = [summary(self.plugin.BOOTSTRAP_MARKER)]
        self.assertIsInstance(self.fire(history), dict)

    def test_subagent_never_receives_hint(self):
        self.assertIsNone(self.fire([], first=True, platform="subagent"))
        self.assertIsNone(self.fire([summary()], platform="subagent"))

    def test_subagent_does_not_record_session_state(self):
        self.assertIsNone(self.fire([], first=True, platform="subagent"))
        self.assertIsInstance(self.fire([summary()]), dict)

    def test_clear_starts_a_new_session(self):
        self.fire([], first=True, session="old-session")
        result = self.fire([], first=True, session="new-session")
        self.assertIsInstance(result, dict)

    def test_resume_without_summary_repairs_once(self):
        history = [{"role": "user", "content": "old turn"}]
        self.assertIsInstance(self.fire(history), dict)
        self.assertIsNone(self.fire(history))

    def test_marker_present_does_not_block_later_repair(self):
        marker_history = [hint_message(self.plugin.BOOTSTRAP_MARKER)]
        self.assertIsNone(self.fire(marker_history, session="s"))
        later = [{"role": "user", "content": "later turn"}]
        self.assertIsInstance(self.fire(later, session="s"), dict)

    def test_empty_and_malformed_history_is_tolerated(self):
        history = [
            None,
            "not a message",
            {"role": "user", "content": None},
            {"role": "user", "content": [{"text": "hello"}]},
        ]
        self.assertIsInstance(self.fire(history), dict)
        self.assertIsNone(self.fire(history))

    def test_list_content_is_scanned(self):
        history = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "<EXTREMELY_IMPORTANT>"},
                    {"type": "text", "text": self.plugin.BOOTSTRAP_MARKER},
                ],
            }
        ]
        self.assertIsNone(self.fire(history, session="list-session"))

    def test_repair_is_scoped_per_session(self):
        self.fire([], first=True, session="a")
        summary_history = [summary()]
        self.assertIsInstance(self.fire(summary_history, session="a"), dict)
        self.assertIsInstance(self.fire(summary_history, session="b"), dict)


class HelperTests(unittest.TestCase):
    def setUp(self):
        self.plugin = _support.load_plugin_module()

    def test_message_text_prefers_api_content(self):
        message = {"content": "clean", "api_content": "wire"}
        self.assertEqual(self.plugin._message_text(message), "wire")

    def test_message_text_joins_list_parts(self):
        message = {"content": [{"text": "a"}, {"text": "b"}, {"other": "c"}]}
        self.assertEqual(self.plugin._message_text(message), "a\nb")

    def test_compaction_fingerprint_is_stable_sha256(self):
        history = [summary("payload")]
        first = self.plugin._compaction_fingerprint(history)
        second = self.plugin._compaction_fingerprint(history)
        self.assertEqual(first, second)
        self.assertEqual(len(first), 64)

    def test_bootstrap_present_skips_summary_messages(self):
        history = [summary(self.plugin.BOOTSTRAP_MARKER)]
        self.assertFalse(self.plugin._bootstrap_present(history))

    def test_legacy_summary_prefix_is_detected(self):
        legacy = {
            "role": "user",
            "content": f"[CONTEXT SUMMARY]: {self.plugin.BOOTSTRAP_MARKER}",
        }
        self.assertIsNotNone(self.plugin._compaction_fingerprint([legacy]))
        self.assertFalse(self.plugin._bootstrap_present([legacy]))


if __name__ == "__main__":
    unittest.main()
