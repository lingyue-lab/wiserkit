"""Hermes plugin entry point for wiserkit.

Hermes discovers native plugins through ``plugin.yaml`` plus this module, and
bundled skills are registered explicitly from ``register(ctx)``. Plugin skills
are namespaced (``wiserkit:<skill>``) and are not listed in the system
prompt's available-skills index (before Hermes 0.22), so a short first-turn
hint is injected to make them discoverable. A compaction can summarize that
hint away, so the hook repairs it once per session/compaction when the marker
is missing from non-summary history. The hint deliberately contains only names
and descriptions; loading a skill stays opt-in.
"""

import hashlib
import os
import re
from pathlib import Path

PLUGIN_NAME = "wiserkit"
BOOTSTRAP_MARKER = "wiserkit:skill bootstrap for hermes"
HERMES_CONTEXT_SPILL_LIMIT = 10_000
COMPACTION_SUMMARY_PREFIXES = ("[CONTEXT COMPACTION", "[CONTEXT SUMMARY")
MAX_TRACKED_SESSIONS = 128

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


def _message_text(message):
    """Return the text the model saw for *message*, preferring the API copy.

    Hermes stores the exact bytes sent to the provider in ``api_content`` when
    they differ from the clean stored content (``compose_user_api_content``),
    so the bootstrap marker is only reliably visible there after the first
    turn. List-shaped content is joined the same way for the marker scan.
    """
    if not isinstance(message, dict):
        return ""
    text = message.get("api_content") or message.get("content") or ""
    if isinstance(text, list):
        text = "\n".join(
            str(part["text"])
            for part in text
            if isinstance(part, dict) and part.get("text")
        )
    return text if isinstance(text, str) else ""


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
            return None

        repaired[session_id] = fingerprint
        if len(repaired) > MAX_TRACKED_SESSIONS:
            repaired.pop(next(iter(repaired)))
        return {"context": bootstrap}

    ctx.register_hook("pre_llm_call", pre_llm_call)
