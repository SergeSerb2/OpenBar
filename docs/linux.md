---
summary: "Linux desktop setup and the optional compact Quick View."
read_when:
  - Installing or testing the Linux desktop
  - Changing Linux window routing or Quick View
---

# Linux desktop

The Linux desktop is a lightweight Qt shell over the shared OpenBar CLI. See the
[Linux guide](https://github.com/SergeSerb2/OpenBar/blob/main/Integrations/Linux/README.md) for installation, settings, the local
socket interface, and isolated runtime tests.

On CachyOS, follow the Arch package instructions in the Linux guide. Pass
`--providers antigravity grok codex claude` to the desktop installer to show all
four providers in that order. The list uses each provider's default account.
Use `--provider` for a single selection or omit both options to keep existing settings.

Installation uses absolute `XDG_CONFIG_HOME` and `XDG_DATA_HOME` overrides, falling
back to `~/.config` and `~/.local/share` for unset, empty, or relative values.
The executable remains in `~/.local/bin`, regardless of `XDG_BIN_HOME`.
Launcher actions and login startup support spaces and special characters in the
home path, including quotes, dollar signs, backticks, backslashes, and percent
signs. Rerun the installer to repair existing entries affected by path escaping.

Ordinary launch and `openbar-linux --usage` open Usage & Spend. Open the compact
window explicitly with `openbar-linux --quick-view` or the tray's Quick View
item. **Use compact Quick View from the tray** is off by default; enabling it
changes the tray's primary activation only.

Quick View reuses the existing usage and spending models. It adds no provider
polling or cost scans on open. Optional spending is cached, labeled across
accounts, and accompanied by refresh errors and history-coverage caveats. Open
Spending to load local history or refresh its totals. Provider fetching and
authentication stay in the CLI.
