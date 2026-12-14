---
title: podman 引擎与家目录本地安装及存储
---

<div align="center">

[English](0001-podman-engine-home-local.md) | **中文**

</div>

# podman 引擎与家目录本地安装及存储

多 session 的项目操作（测试、构建、软件包变更）会在同一台宿主机上互相冲突，而本框架的宿主机本身就是 container、无法启动 docker daemon——因此容器化执行使用 podman：缺失时从静态发布包安装进 `$HOME/.local`，镜像存储（`graphroot`）经用户级 `storage.conf` 放在 `$HOME` 下。docker 被断然拒绝，且技能会自行修复缺失的 podman 而不是为人类停下，偏向自足的 agent 而非停问立场。

## 考虑过的备选

- **docker** —— 拒绝：宿主机本身就是 container，无法启动 docker daemon。
- **podman 缺失时停下问人类** —— 拒绝，改为自安装：静态发布包完整落在 `$HOME/.local` 下，不需要 root、不写系统文件。
- **发行版软件包安装 podman** —— 拒绝：需要 root，且安装在 `$HOME` 之外。
- **二进制不在 `$HOME/.local/bin/podman` 就硬停止** —— 拒绝：要紧的是 podman 能跑、存储已配置，不是二进制的精确路径。

## 后果

- 安装来源是第三方静态构建（`mgoltzsche/podman-static`），不是官方 podman 产物；有供应链顾虑时应固定版本或校验。
- rootful podman 会忽略用户级 `storage.conf`；命令必须携带 `CONTAINERS_STORAGE_CONF=$HOME/.config/containers/storage.conf`，让检查与运行共用 `$HOME` 下的存储。
- `graphroot` 在 `$HOME` 下而 `runroot` 在 `/run/containers/storage`，镜像存储满足家目录规则的同时不把易失状态放进去。
