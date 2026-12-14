---
name: using-container
description: 当多 session 的测试、构建等项目操作可能冲突时，在 podman 容器中执行它们。
---

# using-container

[English](SKILL.md)

如果多 session 的项目操作（测试、构建等）有可能引发潜在冲突，在 container 中执行它们。container 引擎使用 podman，不使用 docker（宿主环境本身就是 container，无法启动 docker daemon）。

## 何时使用

下列场景之一成立时使用：

1. 用户明确要求
2. 项目 `AGENTS.md` 明确要求
3. 项目操作有可能引发潜在冲突：升级/删除宿主机软件包版本（破坏别人的依赖）、同样的项目操作正在执行中（干扰别人的任务）

没有其他 session 在跑测试时，快速的单文件检查不需要容器——直接在宿主机上跑。

## 依赖检查

### podman 存在

如果 podman 缺失，执行下列安装命令：

```bash
curl -fsSL -o podman-linux-amd64.tar.gz https://github.com/mgoltzsche/podman-static/releases/latest/download/podman-linux-amd64.tar.gz
mkdir -p $HOME/.local/podman
tar -xzf podman-linux-amd64.tar.gz -C $HOME/.local/podman --strip-components=1
```

安装后在 `$HOME/.bashrc` 添加：

```bash
export PATH="$HOME/.local/podman/usr/local/bin:$PATH"
```

## 配置正确

确保 `$HOME/.config/containers/storage.conf`、`$HOME/.config/containers/containers.conf`、`$HOME/.config/containers/policy.json` 存在，并包含下列内容，否则创建/改写它们（`<home>` 换成你的HOME绝对路径）：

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

## 操作执行

避免容器残留泄漏，优先使用一次性容器（`podman run --rm`），如果使用长容器（`podman run -d`），记得清理它。
