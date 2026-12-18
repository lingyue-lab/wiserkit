---
name: using-browser-desktop
description: All browser/web operations (visiting URLs, opening pages, clicking elements, logging in, and so on) must go through the shared browser desktop.
version: 2.0.0
author: LeapAide
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [browser, cdp, observer, shared-desktop, leap-aide]
---

<div align="center">

**English** | [中文](SKILL.zh-CN.md)

</div>

# using-browser-desktop Skill

The host runs ONE globally unique shared visual browser desktop (Xvfb + x11vnc + one Chrome with a shared, logged-in profile) — every session can use it at the same time to complete browser-related tasks, so the user can watch browser operations live on the visual desktop.

The Chrome in that browser desktop exposes `cdp_url` (a url derived from `base_url` plus `webSocketDebuggerUrl`) through an in-process **receptionist** in the host backend. The host backend starts Chrome over a parent-child control pipe, ensuring Chrome's built-in native `cdp_url` cannot be reached from outside. When the backend receptionist handles CDP messages it guarantees isolation between sessions — every CDP connection (the connection between a Client and a `webSocketDebuggerUrl`) must belong to a session; pages created on that connection belong only to that session, visible and operable only to that session and invisible to other sessions; when the CDP connection drops, the receptionist closes its pages automatically; a Client cannot create browser-level CDP connections.

## When to Use

Use this skill only when both conditions hold:

- The browser desktop is online: `$HERMES_WEBUI_STATE_DIR/browser_desktop.json` exists and its `status` field is `active`.
- Your task depends on results returned by browser operations (visiting http/https URLs, opening pages, logging in, reading page content, clicking elements, filling forms, submitting requests, and so on).

## How to Run

Use the browser desktop in either of these ways:

- The `browser_exec` tool: it picks up your current `session_id` automatically and starts or reuses a dedicated harness_daemon process as the Client to establish the CDP connection (Client <-> receptionist); the tool sends and receives CDP messages over that connection.
- Your own script: as the Client, the script must establish the CDP connection (Client <-> receptionist). First get the current `session_id` (the last segment of the `HERMES_SESSION_KEY` environment variable; in shell: `SID="${HERMES_SESSION_KEY##*:}"`), then request the `webSocketDebuggerUrl` (request path `/json/version?sid=<session_id>`), then open the connection between the Client and that `webSocketDebuggerUrl`. The script completes browser tasks by sending and receiving CDP messages over this connection.

> The `base_url` in the receptionist's `cdp_url` is the fixed value `http://127.0.0.1:6900`.
> **Never use the `agent-browser` tool** — the host has no node/npx installed, so invoking `agent-browser` fails.
> If a CDP call fails with a connection error, Chrome may have crashed; the host restarts it automatically — wait briefly and retry, at most 3 times.
> When the CDP connection drops (the Client exits, or the receptionist cleans up idle connections at the end of a turn), its tabs close automatically.
> Idle connections are cleaned up by the receptionist at the end of a turn, which can leave a zombie harness_daemon process (the Client errors passively); ignore it — the next `browser_exec` call reclaims it.

## Pitfalls

- **Launching Chrome yourself to perform browser operations**: Chrome's control channel belongs to the receptionist; a Chrome you launch is invisible to the user and cannot serve the purpose of monitoring browser operations on the visual desktop.
- **Writing your own non-CDP scripts to perform browser operations**: Selenium/Playwright/pyautogui scripts do not use CDP and bypass the user-visible shared Chrome.
- **Closing or covering the desktop**: the desktop is the user's window into every session's browser operations — do not touch it.
