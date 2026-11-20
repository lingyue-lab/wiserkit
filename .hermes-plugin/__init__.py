"""Hermes plugin entry point for wiserkit.

Hermes discovers native plugins through ``plugin.yaml`` plus this module, and
bundled skills are registered explicitly from ``register(ctx)``. Plugin skills
are namespaced (``wiserkit:<skill>``) and are not listed in the system
prompt's available-skills index, so a short first-turn hint is injected to make
them discoverable. The hint deliberately contains only names and
descriptions; loading a skill stays opt-in.
"""

import os
import re
from pathlib import Path

PLUGIN_NAME = "wiserkit"
BOOTSTRAP_MARKER = "wiserkit:skill bootstrap for hermes"
HERMES_CONTEXT_SPILL_LIMIT = 10_000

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


def register(ctx):
    skills_dir = _skills_dir()
    skills = _discover_skills(skills_dir)

    # register_skill requires a pathlib.Path; a str raises AttributeError
    # inside Hermes and silently disables the whole plugin.
    for name, skill_md, description in skills:
        ctx.register_skill(name, Path(skill_md), description=description)

    bootstrap = _build_bootstrap(skills, skills_dir)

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
        if is_first_turn and platform != "subagent":
            return {"context": bootstrap}
        return None

    ctx.register_hook("pre_llm_call", pre_llm_call)
