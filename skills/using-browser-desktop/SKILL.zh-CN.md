---
name: using-browser-desktop
description: 所有浏览器相关操作（访问网址、打开页面、点击元素、登录网站等）必须通过共享的浏览器桌面。
version: 2.0.0
author: LeapAide
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [browser, cdp, observer, shared-desktop, leap-aide]
---

<div align="center">

[English](SKILL.md) | **中文**

</div>

# using-browser-desktop 技能

宿主运行了**全局唯一的**共享可视化浏览器桌面（Xvfb + x11vnc + 一个共享登录态 Profile 的 Chrome）——所有会话可以同时使用它来完成浏览器相关的任务，从而让用户可以通过可视化桌面实时监控浏览器操作过程。

该浏览器桌面中的 Chrome 浏览器通过宿主后端进程内的**接收员（receptionist）**暴露出 `cdp_url`（基于 `base_url` 派生的 url + `webSocketDebuggerUrl`），宿主后端进程通过父子进程控制管道启动 Chrome，确保 Chrome 内置的原生 `cdp_url` 无法被外部直接访问。后端 receptionist 处理 CDP 消息时保证了 session 之间的隔离性——每个 CDP 连接（Client 和 `webSocketDebuggerUrl` 之间的连接）必须归属于某个 session，连接上创建的页面只归该 session 专属，只有该 session 能看到和操作它们，对其它 session 不可见；CDP 连接断开时 receptionist 自动关闭页面；Client 无法创建浏览器级别的 CDP 连接。

## 使用时机

下列条件都满足时使用本技能：

- 浏览器桌面在线。判断条件为 `$HERMES_WEBUI_STATE_DIR/browser_desktop.json` 存在且 `status` 字段为 `active`。
- 你的任务依赖浏览器操作（访问 http/https 网址、打开网页、登录网站、读取页面内容、点击页面元素、填写表单、提交请求等）返回的结果。

## 使用方法

你可以通过下列任一方式使用浏览器桌面：

- 使用 `browser_exec` 工具：它自动获取你当前的 `session_id`，并启动/复用一个独立的 harness_daemon 进程作为 Client 建立 CDP 连接（Client <-> receptionist）。工具执行会使用该连接发送/接收 CDP 消息。
- 自己写脚本：脚本作为 Client 需要建立 CDP 连接（Client <-> receptionist）。先获取当前 `session_id`（session_id 是 `HERMES_SESSION_KEY` 环境变量内容的最后一段，shell 下可通过 `SID="${HERMES_SESSION_KEY##*:}"` 获取），接着请求 `webSocketDebuggerUrl`（请求路径为 `/json/version?sid=<session_id>`），最后建立 Client 和 `webSocketDebuggerUrl` 之间的连接。脚本通过在该连接上发送/接收 CDP 消息来完成浏览器任务。

> receptionist `cdp_url` 中的 `base_url` 为 `http://127.0.0.1:6900`，是固定值。
> **不得使用 `agent-browser` 工具**，宿主未安装 node/npx，调用 `agent-browser` 会失败。
> 若 CDP 调用报连接错误，可能是 Chrome 崩了，宿主会自动重启它，稍等重试，最多重试 3 次。
> CDP 连接断开时（Client 退出、receptionist 在回合结束时主动清理 idle 连接），对应标签页会自动关闭。
> 回合结束时的 idle 连接会被 receptionist 主动清理，这有可能造成 harness_daemon 进程僵尸（Client 被动报错），不用管它，下次 `browser_exec` 工具调用会回收它。

## 常见陷阱

- **自己启动 Chrome 执行浏览器操作**：Chrome 的控制通道属于接收员，你拉起的 Chrome 对用户不可见，无法实现浏览器操作可视化监控的目的。
- **自己写不依赖 CDP 的脚本执行浏览器操作**：Selenium/Playwright/pyautogui 脚本不使用 CDP，会绕过用户可见的共享 Chrome。
- **关闭或遮挡桌面**：桌面是用户观察所有会话浏览器操作的窗口，不要碰它。
