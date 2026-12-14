---
title: Podman engine with home-local install and storage
---

<div align="center">

**English** | [中文](0001-podman-engine-home-local.zh-CN.md)

</div>

# Podman engine with home-local install and storage

Multi-session project operations (tests, builds, package changes) can conflict on one host, and this framework's hosts are themselves containers where no docker daemon can run — so containerized execution uses podman: installed into `$HOME/.local` from a static release build when missing, with image storage (`graphroot`) under `$HOME` via a user `storage.conf`. Docker is rejected outright, and the skill fixes a missing podman itself rather than stopping for the human, favouring a self-sufficient agent over a stop-and-ask stance.

## Considered Options

- **docker** — rejected: the host is itself a container and cannot start a docker daemon.
- **Stop and ask the human when podman is missing** — rejected in favour of self-installation: the static release build lands entirely under `$HOME/.local` with no root and no system files.
- **Distro packages for podman** — rejected: they require root and install outside `$HOME`.
- **Hard-stop unless the binary sits at `$HOME/.local/bin/podman`** — rejected: what matters is that podman runs and storage is configured, not the exact binary path.

## Consequences

- The install source is a third-party static build (`mgoltzsche/podman-static`), not an official podman artifact; pin or verify it if supply-chain concerns arise.
- Rootful podman ignores the user-level `storage.conf`; commands must carry `CONTAINERS_STORAGE_CONF=$HOME/.config/containers/storage.conf` so checks and runs share the `$HOME` store.
- `graphroot` lives under `$HOME` while `runroot` lives under `/run/containers/storage`, so image storage meets the home-directory rule without putting volatile state there.
