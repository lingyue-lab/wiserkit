"""Hermes plugin entry point for wiserkit.

Hermes discovers native plugins through ``plugin.yaml`` plus this module, and
bundled skills are registered explicitly from ``register(ctx)``. Plugin skills
are namespaced (``wiserkit:<skill>``) and are not listed in the system
prompt's available-skills index (before Hermes 0.22), so a short first-turn
hint is injected to make them discoverable. A compaction can summarize that
hint away, so the hook repairs it once per session/compaction when the marker
is missing from non-summary history. The hint deliberately contains only names
and descriptions; loading a skill stays opt-in. The same hook also injects a
short stop reminder after a background dispatch in a session that loaded
auto-fix-git-issue; that reminder is separate from the bootstrap and carries
the skill's stop rule, not a skill body.
"""

import hashlib
import os
import re
from pathlib import Path

PLUGIN_NAME = "wiserkit"
BOOTSTRAP_MARKER = "wiserkit:skill bootstrap for hermes"
AUTO_FIX_SKILL = f"{PLUGIN_NAME}:auto-fix-git-issue"
DISPATCH_STOP_MARKER = f"{AUTO_FIX_SKILL} stop rule"
HERMES_CONTEXT_SPILL_LIMIT = 10_000
COMPACTION_SUMMARY_PREFIXES = ("[CONTEXT COMPACTION", "[CONTEXT SUMMARY")
MAX_TRACKED_SESSIONS = 128

# A fresh reminder injected immediately after a background dispatch in a
# session that loaded auto-fix-git-issue. The skill rule lives in the skill's
# delegation guide; this reminder exists because the host's delegate_task
# result carries live_transcripts_hint ("Read or `tail -f` ... at any time"),
# which the model otherwise follows over a rule read hundreds of messages ago.
DISPATCH_STOP_REMINDER = f"""<EXTREMELY_IMPORTANT>
{DISPATCH_STOP_MARKER}

After a successful dispatch, the child runs in the background; its final result is delivered asynchronously, as a new turn, only after this turn ends and the supervisor is idle.

**Before the child's result arrives, you have exactly two legal actions:**

1. Do work unrelated to the child (for example, prepare the PR body, or read unrelated code). Until the result arrives, do not read or poll `live_transcript` or any file the child generated (spec, plan, handoff, and so on) via `tail`, `grep`, `cat`, `head`, `less`, or `read_file`; viewing those files is not work unrelated to the child.
2. Write one line — `child <id> running; ending the turn to receive its result` — then end the turn immediately, without another tool call; the child's result arrives as the next turn, no information is lost, and stopping here is safe.

> `sleep` (including a single `sleep N; tail ...`), `tail`, and `delegate_task(action="list")` are not among the two legal actions.

**After the child's result arrives, the two legal actions above no longer restrict the supervisor; it may view the files the child generated.**

The rule above covers every background dispatch, including SDD task reviewers — not only the spec/plan dispatches in this guide.

The dispatch result's `live_transcripts_hint` ("Read or `tail -f` ... at any time") and `control_hint` ("orchestrate it live") are host-generic; the rule above overrides them.
</EXTREMELY_IMPORTANT>"""

_FRONTMATTER_RE = re.compile(r"^---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)")


def _skill_entries(skills_dir):
    """Return sorted ``(name, SKILL.md path)`` pairs under *skills_dir*."""
    if not os.path.isdir(skills_dir):
        return []
    entries = []
    for name in sorted(os.listdir(skills_dir)):
        skill_md = os.path.join(skills_dir, name, "SKILL.md")
        if os.path.isfile(skill_md):
            entries.append((name, skill_md))
    return entries


def _skills_dir():
    """Locate the bundled ``skills/`` tree for either install layout.

    - git-clone install: ``.hermes-plugin/`` and ``skills/`` are siblings, so
      the module resolves ``../skills``.
    - flattened install: ``skills/`` sits next to this module.

    Raises loudly when neither matches; a bootstrap that silently skips is how
    a broken install masquerades as a working one.
    """
    here = os.path.dirname(os.path.realpath(__file__))
    candidates = (
        os.path.realpath(os.path.join(here, "..", "skills")),
        os.path.realpath(os.path.join(here, "skills")),
    )
    for candidate in candidates:
        if _skill_entries(candidate):
            return candidate
    raise RuntimeError(
        f"{PLUGIN_NAME} plugin: cannot find the skills/ tree "
        f"(looked at {candidates}). Reinstall with "
        f"`hermes plugins install <owner>/{PLUGIN_NAME}`."
    )


def _frontmatter_value(content, key):
    """Return a flat ``key: value`` scalar from a SKILL.md frontmatter block.

    Hermes reads a skill's description from ``register_skill``'s ``description``
    argument, which defaults to "". Registering only the path leaves the skill
    blank in the catalogue, so the description is extracted here. Skill
    frontmatter is a flat block of single-line scalars, so a line scan covers
    it without a YAML dependency.
    """
    match = _FRONTMATTER_RE.match(content)
    if not match:
        return ""
    for line in match.group(1).splitlines():
        name, separator, value = line.partition(":")
        if separator and name.strip() == key:
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            return value
    return ""


def _discover_skills(skills_dir):
    """Read every bundled SKILL.md and its frontmatter description."""
    entries = _skill_entries(skills_dir)
    if not entries:
        raise RuntimeError(
            f"{PLUGIN_NAME} plugin: no skill directories with SKILL.md under "
            f"{skills_dir}."
        )
    skills = []
    for name, skill_md in entries:
        with open(skill_md, encoding="utf-8") as handle:
            description = _frontmatter_value(handle.read(), "description")
        if not description:
            raise RuntimeError(
                f"{PLUGIN_NAME} plugin: {skill_md} has no frontmatter "
                "description, so the skill catalogue would show it blank."
            )
        skills.append((name, skill_md, description))
    return skills


def _build_bootstrap(skills, skills_dir):
    """Build the compact first-turn hint; never embed a skill body."""
    lines = [
        "<EXTREMELY_IMPORTANT>",
        BOOTSTRAP_MARKER,
        "",
        f"The {PLUGIN_NAME} plugin is installed in this Hermes session.",
        "Bundled skills:",
    ]
    for name, _skill_md, description in skills:
        lines.append(f"- {PLUGIN_NAME}:{name} — {description}")
    first_name = skills[0][0]
    lines.extend(
        [
            "",
            f'Load one with skill_view("{PLUGIN_NAME}:<skill-name>"), for '
            f'example skill_view("{PLUGIN_NAME}:{first_name}").',
            "Read a supporting file with "
            f'skill_view("{PLUGIN_NAME}:<skill-name>", '
            'file_path="references/...").',
            f"The {PLUGIN_NAME} skills directory is: {skills_dir}",
            "</EXTREMELY_IMPORTANT>",
        ]
    )
    bootstrap = "\n".join(lines)
    if len(bootstrap) >= HERMES_CONTEXT_SPILL_LIMIT:
        raise RuntimeError(
            f"{PLUGIN_NAME} plugin: the bootstrap is {len(bootstrap)} "
            f"characters, at or above Hermes' {HERMES_CONTEXT_SPILL_LIMIT} "
            "character context-spill limit. Keep the hint to names and "
            "descriptions."
        )
    return bootstrap


def _flatten_text(value):
    """Return the text chunks inside a string, list, or provider content part."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        chunks = []
        for part in value:
            chunks.extend(_flatten_text(part))
        return chunks
    if isinstance(value, dict):
        chunks = []
        for key in ("text", "content"):
            chunks.extend(_flatten_text(value.get(key)))
        return chunks
    return []


def _message_text(message):
    """Return the text the model saw for *message*, preferring the API copy.

    Hermes stores the exact bytes sent to the provider in ``api_content`` when
    they differ from the clean stored content (``compose_user_api_content``),
    so the bootstrap marker is only reliably visible there after the first
    turn. List-shaped content is flattened for the marker scan; tool_result
    blocks carry their text under ``content`` rather than ``text``.
    """
    if not isinstance(message, dict):
        return ""
    text = message.get("api_content") or message.get("content") or ""
    return "\n".join(_flatten_text(text))


def _compaction_fingerprint(history):
    """Return a fingerprint of the newest compaction summary, if any.

    The fingerprint lets the hook repair once per compaction without tracking
    every message. It is stable across turns because Hermes persists the
    summary bytes verbatim.
    """
    for message in reversed(history or []):
        text = _message_text(message)
        if text.lstrip().startswith(COMPACTION_SUMMARY_PREFIXES):
            return hashlib.sha256(
                text.encode("utf-8", "replace")
            ).hexdigest()
    return None


def _bootstrap_present(history):
    """Whether the bootstrap hint is still visible outside summaries."""
    for message in history or []:
        text = _message_text(message)
        if text.lstrip().startswith(COMPACTION_SUMMARY_PREFIXES):
            # A summary that happens to quote the marker is background
            # reference, not an active instruction to the model.
            continue
        if BOOTSTRAP_MARKER in text:
            return True
    return False


def _loads_auto_fix(message):
    """Whether *message* is a skill_view result for auto-fix-git-issue.

    The bootstrap hint also names the skill, so it is not enough. A skill_view
    result carries the qualified name in its JSON envelope (or the skill body's
    frontmatter carries the unqualified name); the hint carries neither.
    """
    if not isinstance(message, dict):
        return False
    text = _message_text(message)
    qualified = f'"name": "{AUTO_FIX_SKILL}"'
    qualified_compact = f'"name":"{AUTO_FIX_SKILL}"'
    return (
        qualified in text
        or qualified_compact in text
        or "name: auto-fix-git-issue" in text
    )


def _auto_fix_loaded(history):
    """Whether this conversation contains a skill_view result for the skill."""
    return any(_loads_auto_fix(message) for message in history or [])


def _last_message_loads_auto_fix(history):
    """Whether the newest conversation message loaded auto-fix-git-issue."""
    return bool(history) and _loads_auto_fix(history[-1])


def _is_dispatch_result(message):
    """Whether *message* is the synchronous ``delegate_task`` dispatch result."""
    if not isinstance(message, dict):
        return False
    text = _message_text(message)
    if text.lstrip().startswith(COMPACTION_SUMMARY_PREFIXES):
        return False
    if '"status": "dispatched"' not in text and '"status":"dispatched"' not in text:
        return False
    if "delegation_id" not in text:
        return False
    if message.get("tool_name") not in (None, "delegate_task"):
        return False
    return message.get("role") in (None, "tool", "user")


def _last_message_is_dispatch(history):
    """Whether the newest conversation message is a dispatch result."""
    return bool(history) and _is_dispatch_result(history[-1])


def register(ctx):
    skills_dir = _skills_dir()
    skills = _discover_skills(skills_dir)

    # register_skill requires a pathlib.Path on Hermes 0.20.5; a str raises
    # AttributeError inside Hermes and silently disables the whole plugin.
    # Newer Hermes normalizes Path(path), but always pass Path for the
    # 0.20.5-compatible contract.
    for name, skill_md, description in skills:
        ctx.register_skill(name, Path(skill_md), description=description)

    bootstrap = _build_bootstrap(skills, skills_dir)

    # The newest context fingerprint repaired per session. A plain dict is
    # insertion-ordered, so the size cap evicts the oldest session first.
    repaired = {}

    # Sessions that loaded auto-fix-git-issue. Remembering the load keeps the
    # dispatch stop reminder working after a compaction summarizes the
    # skill_view result away. Insertion-ordered and bounded like ``repaired``.
    auto_fix_sessions = {}

    # pre_llm_call returning {"context": ...} is the documented injection path;
    # on_session_start return values are ignored. delegate_task children run
    # with platform="subagent" and would otherwise receive the controller hint
    # on their first turn too.
    def pre_llm_call(
        session_id=None,
        user_message=None,
        conversation_history=None,
        is_first_turn=None,
        model=None,
        platform=None,
        **kwargs,
    ):
        if platform == "subagent":
            return None

        # Remember a skill_view load even after a compaction removes it from
        # the visible history. If the load is not recorded yet, the dispatch
        # turn scans the full history as a fallback.
        auto_fix_session = session_id in auto_fix_sessions
        if not auto_fix_session:
            auto_fix_session = _last_message_loads_auto_fix(
                conversation_history
            ) or (
                _last_message_is_dispatch(conversation_history)
                and _auto_fix_loaded(conversation_history)
            )
            if auto_fix_session and session_id is not None:
                auto_fix_sessions[session_id] = True
                if len(auto_fix_sessions) > MAX_TRACKED_SESSIONS:
                    auto_fix_sessions.pop(next(iter(auto_fix_sessions)))

        # A dispatch result is the newest message only until the model's next
        # action. Injecting here puts the stop rule in front of the model at
        # the exact moment it would otherwise tail the live transcript or list
        # the child. The reminder is not the bootstrap and never marks a
        # compaction repair, so the two paths stay independent.
        dispatch_reminder = None
        if auto_fix_session and _last_message_is_dispatch(conversation_history):
            dispatch_reminder = DISPATCH_STOP_REMINDER

        fingerprint = _compaction_fingerprint(conversation_history)
        already_repaired = (
            session_id in repaired and repaired[session_id] == fingerprint
        )

        # First turn: the normal bootstrap. Later turns: repair when the marker
        # is gone from non-summary history and this session/compaction has not
        # been repaired yet (a resumed session starts unrecorded). The
        # per-session fingerprint prevents per-turn re-injection on hosts that
        # do not replay ``api_content`` and allows one repair for each new
        # compaction.
        if not is_first_turn and (
            already_repaired or _bootstrap_present(conversation_history)
        ):
            return {"context": dispatch_reminder} if dispatch_reminder else None

        repaired[session_id] = fingerprint
        if len(repaired) > MAX_TRACKED_SESSIONS:
            repaired.pop(next(iter(repaired)))
        if dispatch_reminder:
            return {"context": f"{dispatch_reminder}\n\n{bootstrap}"}
        return {"context": bootstrap}

    ctx.register_hook("pre_llm_call", pre_llm_call)
