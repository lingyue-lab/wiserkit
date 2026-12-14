---
name: using-container
description: Run project operations (tests, builds, and so on) that could conflict across sessions inside a podman container.
---

# using-container

[中文](SKILL.zh-CN.md)

When project operations by multiple sessions (tests, builds, and so on) could potentially conflict, run them inside a container. The container engine is podman, not docker (the host environment is itself a container, so a docker daemon cannot start there).

## When to use

Use it when any one of these holds:

1. The user explicitly asks for it.
2. The project's `AGENTS.md` explicitly requires it.
3. Project operations could potentially conflict: upgrading or removing host package versions (breaking someone else's dependencies), or the same kind of operation already running (interfering with someone else's task).

A quick single-file check with no other session running needs no container — run it on the host directly.

## Dependency checks

### podman exists

If podman is missing, run these install commands:

```bash
curl -fsSL -o podman-linux-amd64.tar.gz https://github.com/mgoltzsche/podman-static/releases/latest/download/podman-linux-amd64.tar.gz
mkdir -p $HOME/.local/podman
tar -xzf podman-linux-amd64.tar.gz -C $HOME/.local/podman --strip-components=1
```

After installing, add this to `$HOME/.bashrc`:

```bash
export PATH="$HOME/.local/podman/usr/local/bin:$PATH"
```

## Configuration correct

Ensure `$HOME/.config/containers/storage.conf`, `$HOME/.config/containers/containers.conf`, and `$HOME/.config/containers/policy.json` exist with the contents below; create or rewrite them otherwise (replace `<home>` with your HOME absolute path):

```<home>/.config/containers/storage.conf
[storage]
driver = "overlay"
graphroot = "<home>/.containers/graph-root"
runroot = "<home>/.containers/run-root"
```

```<home>/.config/containers/containers.conf
[engine]
conmon_path = ["<home>/.local/podman/usr/local/lib/podman/conmon"]
helper_binaries_dir = ["<home>/.local/podman/usr/local/lib/podman"]
```

```<home>/.config/containers/policy.json
{
  "default": [{"type": "insecureAcceptAnything"}]
}
```

## Operations

To avoid leftover-container leaks, prefer one-shot containers (`podman run --rm`); if you use a long-running container (`podman run -d`), remember to clean it up.
