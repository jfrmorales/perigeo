# Perigeo

*[Español](README.md) · **English***

A [Decky Loader](https://decky.xyz) plugin to **power your gaming PC on and off from the Steam Deck** and play what
it has with [Moonlight](https://moonlight-stream.org). Works with any GameStream host (Sunshine, Apollo,
Moonshine…); nothing to install on the PC.

> **Status: 0.1.0, tested on a single Steam Deck** (OLED, SteamOS 3.9.5) with Moonshine: power on, power off, launch and
> the prompt on exit. Gamepad navigation, settings and other servers are still untested (see [docs/HISTORY.md](docs/HISTORY.md), in Spanish).

*Screenshots pending.*

## What it does

In the Quick Access menu:

- PC **status**: off or unreachable, booting, ready, or running a game (and which one).
- **Power on** and **Power off**. Both always ask for confirmation, and powering off warns about a running game.
- The PC's **games** (as cached by Moonlight) and a button to open Moonlight.
- Launching anything while the PC is off **asks before powering it on**. "Cancel" is focused and is what happens if
  you don't answer within 20 seconds; the button press that opens the prompt is ignored.
- When Moonlight closes, it asks whether to power off (default: leave it on; can be disabled).
- Per-PC **settings**. Spanish and English UI, following Steam's language.

## Requirements

- Steam Deck (or SteamOS Game Mode) with Decky Loader.
- Moonlight (Flatpak or native) with the PC **already paired**. Its config is read, never written.
- To power on: Wake-on-LAN, or your own command. To power off: SSH, or your own command.

## Install

Build the zip (below), copy it to the Deck and use Decky → Settings → General → Developer mode → Developer →
*Install plugin from ZIP*.

## Configuration

| Action | Method | Example |
|---|---|---|
| Power on | Wake-on-LAN | MAC (defaults to Moonlight's), broadcast `255.255.255.255`, port 9 |
| Power on | Command | `~/bin/wake-pc.sh` (web panel, VPN, Home Assistant…) |
| Power off | SSH | user `player`, key `~/.ssh/perigeo_off`, command `sudo -n systemctl poweroff` |
| Power off | Command | `~/bin/shutdown-pc.sh` |

A command is a program plus arguments, run **without a shell**; its last output line is shown as progress and exit
code 0 means success. Details in [docs/CONFIGURACION.md](docs/CONFIGURACION.md) (Spanish).

## Troubleshooting

- No PCs listed: pair in Moonlight, then reopen the menu.
- Always "off or unreachable": the Deck must reach the GameStream port (47989); check firewall or VPN.
- Wake-on-LAN does nothing: enable it in BIOS and OS; use the wired NIC's MAC.
- Logs: `~/homebrew/logs/Perigeo/`.

## Compared to other plugins

[MoonDeck](https://github.com/FrogTheFrog/moondeck) is far more mature and launches any of your Steam games, but
needs MoonDeck Buddy on the PC. [Moonrise](https://github.com/hgaiser/moonrise) puts your PC in Steam's "Play from"
menu and fetches the live app list, but documents no power control. Perigeo focuses on powering the PC on and off,
deliberately.

## Build

Only `podman` or `docker` needed:

```sh
make setup
```

```sh
make check
```

```sh
make build
```

## License

[BSD-3-Clause](LICENSE).
