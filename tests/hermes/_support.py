"""Shared helpers for the wiserkit Hermes plugin tests.

Everything here uses the Python standard library only. The fake context
mirrors Hermes' real ``register_skill`` requirement that the path be a
``pathlib.Path``; a regression to a ``str`` would silently disable the plugin
inside Hermes, so the tests fail on it instead.
"""

import importlib.util
import shutil
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PLUGIN_DIR = REPO_ROOT / ".hermes-plugin"
PLUGIN_INIT = PLUGIN_DIR / "__init__.py"
SKILLS_DIR = REPO_ROOT / "skills"
MANIFEST = PLUGIN_DIR / "plugin.yaml"
VERSION_CONFIG = REPO_ROOT / ".version-bump.json"

_LOAD_COUNTER = 0


def load_plugin_module(path=None):
    """Import a plugin ``__init__.py`` by path with a unique module name."""
    global _LOAD_COUNTER
    _LOAD_COUNTER += 1
    module_path = Path(path or PLUGIN_INIT).resolve()
    spec = importlib.util.spec_from_file_location(
        f"wiserkit_plugin_test_{_LOAD_COUNTER}", module_path
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FakeCtx:
    """Faithful subset of the Hermes PluginContext used by this plugin."""

    def __init__(self):
        self.hooks = {}
        self.skills = {}
        self.descriptions = {}

    def register_skill(self, name, path, description="", frontmatter=None):
        if not isinstance(path, Path):
            raise AttributeError(
                "register_skill requires a pathlib.Path, got "
                f"{type(path).__name__}"
            )
        if not path.exists():
            raise FileNotFoundError(path)
        self.skills[name] = path
        self.descriptions[name] = description

    def register_hook(self, event, callback):
        self.hooks[event] = callback


def fire_pre_llm(ctx, **overrides):
    hook = ctx.hooks["pre_llm_call"]
    payload = {
        "session_id": "test-session",
        "user_message": "hello",
        "conversation_history": [],
        "is_first_turn": False,
        "model": "test-model",
        "platform": "cli",
    }
    payload.update(overrides)
    return hook(**payload)


def manifest_fields(path=None):
    """Line-parse the flat top-level fields of plugin.yaml."""
    path = Path(path or MANIFEST)
    fields = {}
    current_list = None
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("- ") and current_list is not None:
            fields[current_list].append(line[2:].strip().strip("\"'"))
            continue
        if raw[:1].isspace():
            continue
        key, separator, value = line.partition(":")
        if not separator:
            continue
        key = key.strip()
        value = value.strip()
        if value:
            fields[key] = value.strip("\"'")
            current_list = None
        else:
            fields[key] = []
            current_list = key
    return fields


def stage_layout(root, layout, skill_names=("auto-fix-git-issue",)):
    """Stage a plugin module plus a skills tree in the given install layout."""
    root = Path(root)
    if layout == "clone":
        module_dir = root / ".hermes-plugin"
        skills_root = root / "skills"
    elif layout == "flat":
        module_dir = root
        skills_root = root / "skills"
    else:
        raise ValueError(f"unknown layout: {layout}")

    module_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy(PLUGIN_INIT, module_dir / "__init__.py")
    for name in skill_names:
        skill_dir = skills_root / name
        skill_dir.mkdir(parents=True, exist_ok=True)
        (skill_dir / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: Staged {name}\n---\n\nBody\n",
            encoding="utf-8",
        )
    return module_dir / "__init__.py"
