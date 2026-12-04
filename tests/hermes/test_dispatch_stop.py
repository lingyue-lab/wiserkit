import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import _support

SUMMARY_PREFIX = "[CONTEXT COMPACTION — REFERENCE ONLY] Earlier turns were compacted into the summary below."

SKILL_VIEW = {
    "role": "tool",
    "tool_name": "skill_view",
    "content": json.dumps(
        {
            "success": True,
            "name": "wiserkit:auto-fix-git-issue",
            "content": "---\nname: auto-fix-git-issue\n---\n\nBody",
        }
    ),
}

DISPATCH = {
    "role": "tool",
    "tool_name": "delegate_task",
    "content": json.dumps(
        {
            "status": "dispatched",
            "mode": "background",
            "count": 1,
            "delegation_id": "deleg_test",
            "live_transcripts": ["/tmp/task-0.log"],
            "live_transcripts_hint": "Read or `tail -f` these paths at any time.",
        }
    ),
}

LIST_RESULT = {
    "role": "tool",
    "tool_name": "delegate_task",
    "content": json.dumps(
        {
            "action": "list",
            "count": 1,
            "subagents": [{"subagent_id": "sa-0", "status": "running"}],
        }
    ),
}


def summary(extra=""):
    return {"role": "user", "content": f"{SUMMARY_PREFIX} {extra}".rstrip()}


class DispatchStopTests(unittest.TestCase):
    def setUp(self):
        self.plugin = _support.load_plugin_module()
        self.ctx = _support.FakeCtx()
        self.plugin.register(self.ctx)
        self.bootstrap = _support.fire_pre_llm(
            self.ctx, is_first_turn=True, session_id="stop-session"
        )["context"]
        self.bootstrap_message = {
            "role": "user",
            "content": "hello",
            "api_content": self.bootstrap,
        }

    def fire(self, history, *, first=False, session="stop-session", platform="cli"):
        return _support.fire_pre_llm(
            self.ctx,
            session_id=session,
            conversation_history=history,
            is_first_turn=first,
            platform=platform,
        )

    def base_history(self, *extra):
        return [self.bootstrap_message, SKILL_VIEW, *extra]

    def test_injects_stop_reminder_after_dispatch(self):
        result = self.fire(self.base_history(DISPATCH))
        self.assertIsInstance(result, dict)
        text = result["context"]
        self.assertIn(self.plugin.DISPATCH_STOP_MARKER, text)
        self.assertIn("long-blocking tasks", text)
        self.assertIn("`delegate_task` child", text)
        self.assertIn("`sleep N`", text)
        self.assertIn("`cd ... && sleep N ...`", text)

    def test_injects_for_list_shaped_tool_result(self):
        history = [
            self.bootstrap_message,
            {
                "role": "user",
                "content": [
                    {"type": "tool_result", "content": SKILL_VIEW["content"]}
                ],
            },
            {
                "role": "user",
                "content": [
                    {"type": "tool_result", "content": DISPATCH["content"]}
                ],
            },
        ]
        result = self.fire(history)
        self.assertIsInstance(result, dict)
        self.assertIn(self.plugin.DISPATCH_STOP_MARKER, result["context"])

    def test_does_not_inject_without_skill_load(self):
        history = [self.bootstrap_message, DISPATCH]
        self.assertIsNone(self.fire(history))

    def test_does_not_inject_for_list_action(self):
        history = self.base_history(LIST_RESULT)
        self.assertIsNone(self.fire(history))

    def test_does_not_inject_after_an_assistant_message(self):
        history = self.base_history(
            DISPATCH, {"role": "assistant", "content": "I will wait."}
        )
        self.assertIsNone(self.fire(history))

    def test_does_not_inject_after_the_next_tool_result(self):
        history = self.base_history(
            DISPATCH,
            {"role": "tool", "tool_name": "terminal", "content": "tail output"},
        )
        self.assertIsNone(self.fire(history))

    def test_does_not_inject_for_a_summary_quoting_a_dispatch(self):
        history = self.base_history(summary(DISPATCH["content"]))
        self.assertIsNone(self.fire(history))

    def test_subagent_never_receives_the_stop_reminder(self):
        self.assertIsNone(
            self.fire(self.base_history(DISPATCH), platform="subagent")
        )

    def test_dispatch_reminder_does_not_mark_a_compaction_repair(self):
        self.assertIsInstance(self.fire(self.base_history(DISPATCH)), dict)
        repaired = self.fire([summary("new compaction")])
        self.assertIsInstance(repaired, dict)
        self.assertIn(self.plugin.BOOTSTRAP_MARKER, repaired["context"])

    def test_dispatch_reminder_survives_skill_load_compaction(self):
        self.assertIsNone(self.fire([self.bootstrap_message, SKILL_VIEW]))
        history = [
            self.bootstrap_message,
            summary("the skill_view result was compacted away"),
            DISPATCH,
        ]
        result = self.fire(history)
        self.assertIsInstance(result, dict)
        self.assertIn(self.plugin.DISPATCH_STOP_MARKER, result["context"])

    def test_dispatch_reminder_does_not_leak_across_sessions(self):
        self.assertIsNone(self.fire([self.bootstrap_message, SKILL_VIEW]))
        result = self.fire(
            [self.bootstrap_message, DISPATCH], session="other-session"
        )
        self.assertIsNone(result)

    def test_bootstrap_hint_alone_is_not_a_skill_load(self):
        self.assertFalse(self.plugin._auto_fix_loaded([self.bootstrap_message]))

    def test_reminder_stays_under_limits_and_has_no_skill_body(self):
        text = self.plugin.DISPATCH_STOP_REMINDER
        self.assertLess(len(text), 4000)
        self.assertLess(len(text), self.plugin.HERMES_CONTEXT_SPILL_LIMIT)
        self.assertNotIn("You are the supervisor.", text)
        self.assertNotIn("\n# auto-fix-git-issue\n", text)

    def test_message_text_reads_tool_result_content(self):
        message = {
            "role": "user",
            "content": [
                {"type": "tool_result", "content": "tool output"},
                {"type": "text", "text": "assistant text"},
            ],
        }
        self.assertEqual(
            self.plugin._message_text(message), "tool output\nassistant text"
        )

    def test_dispatch_detection_accepts_user_tool_result_shape(self):
        message = {
            "role": "user",
            "content": [
                {"type": "tool_result", "content": DISPATCH["content"]}
            ],
        }
        self.assertTrue(self.plugin._is_dispatch_result(message))

    def test_dispatch_detection_rejects_unrelated_tool_results(self):
        message = {
            "role": "tool",
            "tool_name": "terminal",
            "content": DISPATCH["content"],
        }
        self.assertFalse(self.plugin._is_dispatch_result(message))


if __name__ == "__main__":
    unittest.main()
