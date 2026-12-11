---
name: using-podman
description: 在一次性 podman 容器中运行项目的测试命令，让并发 session 互不干扰——podman-only 引擎契约，二进制与镜像存储均位于 $HOME 下。用于回归套件隔离、类 CI 干净环境、零依赖验证。
---

# using-podman

[English](SKILL.md)

在一次性 podman 容器中运行项目的测试命令，让并发 session 互不干扰。引擎契约是固定的：只用 podman，二进制位于 `$HOME/.local/bin`，镜像存储位于 `$HOME` 下。本技能从不安装任何东西；门禁失败时停下并陈述目标布局，机器变更留给人类。

**宿主机就够用的时候：** 没有其他 session 在跑测试时，快速的单文件检查不需要容器——直接在宿主机上跑。套件、共享状态、以及对环境的声明才需要隔离。

## 何时使用

恰好这三种场景才值得用容器：

1. **回归套件隔离**——项目的完整测试套件在另一个 session 可能同时跑测试时运行；这是首要场景。
2. **类 CI 干净环境**——复现全新依赖集，不让宿主机状态泄漏进结果。
3. **零依赖验证**——证明全新安装或零依赖声明，宿主机已装的包不能掩盖缺失的依赖。

除此之外，不要自作主张伸手拿容器；用户要求时，或三种情形之一成立时才用。

## 预检门

会话中第一个容器之前先跑两道门。任一失败就停下——不要换引擎、不要换二进制位置、不要用系统级存储覆盖继续。

**门 1 —— 引擎与二进制位置。** `podman` 必须存在且解析到 `$HOME/.local/bin` 之下：

```bash
command -v podman
podman --version
```

只有 `command -v podman` 输出 `$HOME/.local/bin/podman` 时门才通过。如果解析到别处（例如 `/usr/bin/podman`），或只有 `docker` 存在，停下。陈述目标布局并停止：二进制应位于 `$HOME/.local/bin/podman`，该目录必须在 `PATH` 上，全部引擎状态应位于 `$HOME` 下，安装方法由人类选择。绝不要自己安装、下载或编译引擎。绝不要回退到 `docker`。

**门 2 —— 镜像存储在 `$HOME` 下。** 用与容器命令相同的环境检查引擎状态存放位置：

```bash
podman info --format '{{.Store.GraphRoot}}'
```

如果 graph root 已解析到 `$HOME` 之下，无需覆盖；下面每条命令都用普通 `podman`。如果解析到 `$HOME` 之外，不要改系统配置。改为把引擎指向用户存储配置——家目录下的一个 `storage.conf`（默认 `$HOME/.config/containers/storage.conf`），其 `graphroot` 与 `runroot` 都在 `$HOME` 下——然后复验：

```bash
CONTAINERS_STORAGE_CONF=$HOME/.config/containers/storage.conf podman info --format '{{.Store.GraphRoot}}'
```

该检查通过后，为整次运行选定一种机制：**每一条** podman 命令都加前缀 `CONTAINERS_STORAGE_CONF=$HOME/.config/containers/storage.conf`，或在每条命令上携带指向 `$HOME` 下的 podman `--root` 与 `--runroot` 参数。无论哪种，所有状态都落进同一个已核验的存储。如果没有任何非侵入配置能让检查通过，停下把决定交给人类；系统级存储配置（`/etc` 下的任何东西）只能由他们批准，绝不是你。

## 运行测试

**选镜像。**

- 仓库带有 `Containerfile` 或 `Dockerfile`，先构建项目镜像再运行该标签。
- 否则选一个提供测试运行时的通用公开镜像（例如 Python 套件用 `docker.io/library/python:3.12-slim`），挂载仓库，若套件需要依赖则在容器内运行时安装。

**默认生命周期 —— 每次测试运行一个一次性容器：**

```bash
podman run --rm -v "$PWD":/work -w /work docker.io/library/python:3.12-slim bash -c "pip install -e . && pytest"
```

把镜像和末尾命令换成项目自己的测试命令；`pytest` 是示例不是要求——对本仓库该命令是 `tests/run-all.sh`。仅当测试需要写入时才读写挂载仓库；不需要时优先只读（`-v "$PWD":/work:ro`）。

**逃逸舱 —— 命名的长驻容器。** 当重复运行每次都付镜像启动成本时，每个会话建一个命名容器并向其 exec：

```bash
podman run -d --name test-runner-session -v "$PWD":/work -w /work docker.io/library/python:3.12-slim sleep infinity
podman exec test-runner-session bash -c "pytest"
```

逃逸舱绝不豁免清理：会话结束时 `podman rm -f test-runner-session`，并修剪本次运行所用存储中的悬空镜像（`podman image prune -f`；使用覆盖机制时同样带上 `CONTAINERS_STORAGE_CONF` 前缀）。后一次运行必须发现前一次没有残留容器或悬空镜像。

## 硬性规则

1. **只用 podman。** 不用 `docker`，不用其他引擎。只有 `docker` 存在就停下并说明。
2. **二进制硬门禁。** `podman` 必须解析到 `$HOME/.local/bin` 之下；在别处就带着目标布局停下——绝不自动安装，绝不静默继续用系统副本。
3. **存储不变式。** 所有引擎状态必须解析到 `$HOME` 下，在与运行相同的环境下用 `podman info` 核验；失败先用非侵入手段修复（经 `CONTAINERS_STORAGE_CONF` 的用户 `storage.conf`），只有系统级改动才行时为人类停下。
4. **默认一次性。** 除非命名逃逸舱有正当理由，否则 `podman run --rm`；无论哪种，清理是强制的，不是尽力而为。
