---
title: Podman-only engine contract with hard gates under $HOME
---

<div align="center">

**English** | [中文](0001-podman-only-home-local-engine.zh-CN.md)

</div>

# Podman-only engine contract with hard gates under $HOME

The using-podman skill isolates test runs in containers, and its engine contract deliberately refuses anything but a user-local podman: the binary must live at `$HOME/.local/bin/podman`, all image storage must resolve under `$HOME` (verified with `podman info`), and a violation stops the skill with the target layout instead of adapting. Consistency of behavior won over convenience — even a working system `/usr/bin/podman` is refused, so on an unmigrated machine the skill is knowingly unusable until the human moves the binary.

## Considered Options

- **docker CLI fallback when podman is absent** — rejected: it doubles the bilingual prose to maintain, and the storage/`$HOME` contract depends on podman's rootless semantics, which docker does not share.
- **Accept any working container engine** — rejected: the `$HOME` storage guarantee becomes unverifiable.
- **Let a system podman outside `$HOME/.local` pass** — rejected: per-machine drift; the hard gate was chosen explicitly over usability, accepting that machines must be migrated first.
- **Auto-install podman into `$HOME/.local`** — rejected: machine state changes require human approval; the skill stops with the target layout instead.

## Consequences

- On a machine whose podman sits outside `$HOME/.local`, sessions cannot use the skill until the human migrates it; the stop message is intended behavior, not a bug.
- When the default store is outside `$HOME`, every podman command of a run carries the same `CONTAINERS_STORAGE_CONF` prefix so all state lands in one verified store.
- Reversing the contract later means re-touching every configured machine and re-briefing every session that relies on the contract; write a new ADR and list this one among its Considered Options.
