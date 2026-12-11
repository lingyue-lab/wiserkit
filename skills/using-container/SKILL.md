---
name: using-container
description: Run project operations (tests, builds, package changes) inside a podman container when concurrent sessions could conflict — podman installed under $HOME when missing, image storage under $HOME.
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

### storage.conf is correct

Ensure `$HOME/.config/containers/storage.conf` exists with the following content; create or rewrite it otherwise (replace `<home>` with your home directory's absolute path):

```toml
[storage]
driver = "overlay"
graphroot = "<home>/.graph-root"
runroot = "/run/containers/storage"
```

When the engine runs as root it ignores the user-level `storage.conf`: prefix every podman command with `CONTAINERS_STORAGE_CONF=$HOME/.config/containers/storage.conf` so checks and runs share the `$HOME` store.

## Operations

To avoid leftover-container leaks, prefer one-shot containers (`podman run --rm`); if you use a long-running container (`podman run -d`), remember to clean it up.
