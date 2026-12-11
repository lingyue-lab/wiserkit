---
name: using-podman
description: Run a project's test command inside a throwaway podman container so concurrent sessions never interfere — podman-only engine contract with the binary and image storage under $HOME. Use for regression-suite isolation, clean CI-like environments, or zero-dependency checks.
---

# using-podman

[中文](SKILL.zh-CN.md)

Run the project's test command inside a throwaway podman container so concurrent sessions never interfere with each other. The engine contract is fixed: podman only, the binary under `$HOME/.local/bin`, and image storage under `$HOME`. The skill never installs anything; when a gate fails it stops and states the target layout, leaving the machine change to the human.

**When the host is enough:** a quick single-file check with no other session running tests needs no container — run it on the host directly. Isolation matters for suites, shared state, and claims about the environment.

## When to use

Exactly these three scenarios justify a container:

1. **Regression-suite isolation** — running a project's full test suite while another session may be running tests concurrently; this is the primary case.
2. **Clean CI-like environment** — reproducing a fresh dependency set with no host state leaking into the result.
3. **Zero-dependency verification** — proving a clean-install or zero-dependency claim, where the host's installed packages must not mask a missing dependency.

Outside these, do not reach for a container on your own initiative; use it when the user asks or when one of the three applies.

## Pre-flight gates

Run both gates before the first container of a session. If either fails, stop — do not continue with a different engine, a different binary location, or a system-wide storage override.

**Gate 1 — engine and binary location.** `podman` must exist and resolve under `$HOME/.local/bin`:

```bash
command -v podman
podman --version
```

The gate passes only when `command -v podman` prints `$HOME/.local/bin/podman`. If it resolves anywhere else (for example `/usr/bin/podman`), or only `docker` exists, stop. State the target layout and stop: the binary belongs at `$HOME/.local/bin/podman`, that directory must be on `PATH`, all engine state belongs under `$HOME`, and the install method is the human's choice. Never install, download, or compile an engine yourself. Never fall back to `docker`.

**Gate 2 — image storage under `$HOME`.** Check where the engine keeps its state, using the same environment your container commands will use:

```bash
podman info --format '{{.Store.GraphRoot}}'
```

If the graph root already resolves under `$HOME`, no override is needed; use plain `podman` for every command below. If it resolves outside `$HOME`, do not edit system configuration. Point the engine at a user storage configuration instead — a `storage.conf` under your home (default `$HOME/.config/containers/storage.conf`) whose `graphroot` and `runroot` both live under `$HOME` — and re-verify:

```bash
CONTAINERS_STORAGE_CONF=$HOME/.config/containers/storage.conf podman info --format '{{.Store.GraphRoot}}'
```

When that check passes, commit to one mechanism for the whole run: prefix **every** podman command with `CONTAINERS_STORAGE_CONF=$HOME/.config/containers/storage.conf`, or pass podman's `--root` and `--runroot` flags pointing under `$HOME` on every command. Either way, all state lands in the same verified store. If no non-invasive configuration makes the check pass, stop and hand the decision to the human; changing system-level storage configuration (anything under `/etc`) is theirs to approve, never yours.

## Running tests

**Choose the image.**

- If the repository ships a `Containerfile` or `Dockerfile`, build the project image first and run that tag.
- Otherwise pick a generic public image that provides the test runtime (for example `docker.io/library/python:3.12-slim` for a Python suite), mount the repository, and install dependencies at runtime inside the container if the suite needs them.

**Default lifecycle — one throwaway container per test run:**

```bash
podman run --rm -v "$PWD":/work -w /work docker.io/library/python:3.12-slim bash -c "pip install -e . && pytest"
```

Replace the image and the trailing command with the project's own test command; `pytest` is an example, not a requirement — for this repository the command is `tests/run-all.sh`. Mount the repository read-write only when tests need to write; prefer read-only (`-v "$PWD":/work:ro`) when they do not.

**Escape hatch — named long-lived container.** When repeated runs would pay image startup cost every time, create one named container per session and exec into it:

```bash
podman run -d --name test-runner-session -v "$PWD":/work -w /work docker.io/library/python:3.12-slim sleep infinity
podman exec test-runner-session bash -c "pytest"
```

The escape hatch never exempts cleanup: when the session ends, `podman rm -f test-runner-session`, and prune dangling images from the store the run used (`podman image prune -f`, carrying the same `CONTAINERS_STORAGE_CONF` prefix when the override is in use). A later run must find no leftover container or dangling image from a previous one.

## Hard rules

1. **podman only.** No `docker`, no other engine. If only `docker` exists, stop and say so.
2. **Binary hard gate.** `podman` must resolve under `$HOME/.local/bin`; anywhere else means stop with the target layout — never auto-install, never silently continue with the system copy.
3. **Storage invariant.** All engine state must resolve under `$HOME`, verified with `podman info` under the same environment the run will use; fix failures non-invasively first (user `storage.conf` via `CONTAINERS_STORAGE_CONF`), and stop for the human when only system-level changes would work.
4. **Throwaway by default.** `podman run --rm` unless the named escape hatch is justified; either way, cleanup is mandatory, not best-effort.
