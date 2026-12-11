---
title: podman-only 引擎契约与 $HOME 硬门禁
---

<div align="center">

[English](0001-podman-only-home-local-engine.md) | **中文**

</div>

# podman-only 引擎契约与 $HOME 硬门禁

using-podman 技能把测试运行隔离进容器，其引擎契约刻意拒绝用户本地之外的一切 podman：二进制必须位于 `$HOME/.local/bin/podman`，全部镜像存储必须解析到 `$HOME` 下（用 `podman info` 核验），违规时技能带着目标布局停下而不是变通。行为一致性压过了便利性——连能用的系统 `/usr/bin/podman` 也被拒绝，所以在未迁移的机器上，技能在人类搬走二进制之前就是明知不可用的。

## 考虑过的备选

- **podman 缺失时回退 docker CLI** —— 拒绝：双语正文维护量翻倍，且存储/`$HOME` 契约依赖 podman 的 rootless 语义，docker 并不具备。
- **接受任意可用容器引擎** —— 拒绝：`$HOME` 存储保证将无法核验。
- **放行 `$HOME/.local` 之外的系统 podman** —— 拒绝：逐机漂移；硬门禁是明确压过可用性的选择，代价是机器必须先迁移。
- **自动把 podman 装进 `$HOME/.local`** —— 拒绝：机器状态变更需要人类批准；技能改为带着目标布局停下。

## 后果

- 在 podman 位于 `$HOME/.local` 之外的机器上，session 在人类迁移前无法使用本技能；停止提示是预期行为，不是缺陷。
- 当默认存储在 `$HOME` 之外时，一次运行的每条 podman 命令都携带相同的 `CONTAINERS_STORAGE_CONF` 前缀，让全部状态落进同一个已核验的存储。
- 日后逆转该契约意味着重新触及每一台已配置的机器并重新校准依赖该契约的每个 session；写一条新 ADR，并把本条列入其考虑过的备选。
