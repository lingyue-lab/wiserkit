import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import _support


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        self.plugin = _support.load_plugin_module()
        self.ctx = _support.FakeCtx()
        self.plugin.register(self.ctx)
        result = _support.fire_pre_llm(self.ctx, is_first_turn=True)
        self.assertIsInstance(result, dict)
        self.bootstrap = result["context"]

    def test_wrapper_and_marker(self):
        self.assertTrue(self.bootstrap.startswith("<EXTREMELY_IMPORTANT>"))
        self.assertTrue(self.bootstrap.rstrip().endswith("</EXTREMELY_IMPORTANT>"))
        self.assertIn(self.plugin.BOOTSTRAP_MARKER, self.bootstrap)

    def test_lists_plugin_skill_and_description(self):
        self.assertIn("wiserkit:auto-fix-git-issue", self.bootstrap)
        self.assertIn(self.ctx.descriptions["auto-fix-git-issue"], self.bootstrap)

    def test_shows_skill_view_usage(self):
        self.assertIn('skill_view("wiserkit:auto-fix-git-issue")', self.bootstrap)
        self.assertIn(
            'skill_view("wiserkit:<skill-name>", file_path="references/...")',
            self.bootstrap,
        )

    def test_does_not_embed_the_skill_body(self):
        self.assertNotIn("You are the supervisor.", self.bootstrap)
        self.assertNotIn("\n# auto-fix-git-issue\n", self.bootstrap)
        self.assertFalse(self.bootstrap.lstrip().startswith("---"))

    def test_stays_under_limits(self):
        self.assertLess(len(self.bootstrap), 4000)
        self.assertLess(len(self.bootstrap), self.plugin.HERMES_CONTEXT_SPILL_LIMIT)

    def test_first_turn_on_normal_platforms(self):
        for platform in ("cli", "desktop", "cron", "telegram"):
            result = _support.fire_pre_llm(
                self.ctx, is_first_turn=True, platform=platform
            )
            self.assertIsInstance(result, dict)
            self.assertIn(self.plugin.BOOTSTRAP_MARKER, result["context"])

    def test_later_turns_without_new_compaction_return_none(self):
        self.assertIsNone(_support.fire_pre_llm(self.ctx, is_first_turn=False))
        self.assertIsNone(_support.fire_pre_llm(self.ctx, is_first_turn=None))

    def test_later_turns_with_hint_present_return_none(self):
        history = [
            {
                "role": "user",
                "content": "hello",
                "api_content": self.bootstrap,
            }
        ]
        self.assertIsNone(
            _support.fire_pre_llm(
                self.ctx,
                session_id="marker-session",
                conversation_history=history,
                is_first_turn=False,
            )
        )

    def test_subagent_returns_none(self):
        self.assertIsNone(
            _support.fire_pre_llm(
                self.ctx, is_first_turn=True, platform="subagent"
            )
        )

    def test_tolerates_future_kwargs(self):
        result = _support.fire_pre_llm(
            self.ctx, is_first_turn=True, telemetry_schema_version=3
        )
        self.assertIsInstance(result, dict)
        self.assertIn(self.plugin.BOOTSTRAP_MARKER, result["context"])


if __name__ == "__main__":
    unittest.main()
