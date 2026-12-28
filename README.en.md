<p align="center"><img src="assets/logo.png" width="128" alt="Perigeo icon: a power symbol with the Moon on its orbit"></p>

# Perigeo

*[Español](README.md) · **English***

A [Decky Loader](https://decky.xyz) plugin to **power your gaming PC on and off from the Steam Deck** and play what
it has with [Moonlight](https://moonlight-stream.org). It works with any GameStream host (Sunshine, Apollo,
Moonshine…) and there is nothing to install on the PC.

*Perigeo* is Spanish for perigee, the point of its orbit where the Moon is closest to Earth. Here, it is your PC that
gets closer.

> **Status: 0.3.1. 0.3.0 was tested on a single Steam Deck** (OLED, SteamOS 3.9.5) with Moonshine and WireGuard, also away from
> home. **Tailscale**, other hosts, several PCs at once and direct Wake-on-LAN are still untested (see
> [docs/HISTORY.md](docs/HISTORY.md), in Spanish).

<p align="center">
  <img src="assets/capturas/panel-en.png" height="300" alt="Perigeo panel in the Quick Access menu: status, power on, power off, open Moonlight and games">
  <img src="assets/capturas/encender-en.png" height="300" alt="Prompt before powering on the PC, with a countdown">
</p>

<p align="center"><img src="assets/capturas/ajustes-en.png" width="720" alt="Settings: power-on and power-off methods"></p>

*The panel, the prompt before powering on, and the settings. “Moonshine” is the name of the PC; the game list is shortened and the paths are examples.*

## What it does

In the Quick Access menu («···»):

- PC **status**: off or unreachable, booting, ready, or running a game (and which one).
- **Power on** and **Power off**. Both always ask for confirmation, and powering off warns about a running game.
- The PC's **games** (the ones Moonlight has saved) and a button to open Moonlight.
- Launching something while the PC is off **asks before powering it on**. "Cancel" is focused and is what happens if
  you don't answer within 20 seconds; the button press that opens the prompt is ignored.
- **Away from home without scripts**: connects and closes WireGuard or Tailscale, and powers the PC on through
  another machine on your network.
- When Moonlight closes, it asks whether to power off (default: leave it on; can be disabled).
- Optional: runs a command of yours **when you finish playing** (to close a VPN, for instance).
- **Announces new versions**, with a button to update (can be disabled).
- **Settings** for each paired PC. Spanish and English interface, following Steam's language.

## What it is for

You have a powerful PC in another room and play on the Deck with Moonlight. Without Perigeo you get up to turn it on,
wait blindly, and have to remember to turn it off. With Perigeo:

1. Press «···», open Perigeo and pick a game.
2. If the PC is off, it asks whether to power it on. Say yes and keep using the Deck while it boots.
3. When the PC answers, the game opens by itself. If you have opened something else meanwhile, you only get a notice.
4. When you quit, it asks whether to power the PC off.

Nothing is powered on or off by an accidental press: there is always a prompt, and not answering never powers
anything on or off.

## How it works

- **Status**: asks the PC's GameStream host (`/serverinfo`) every 3 seconds, only while the panel is open.
- **Power on**: sends a Wake-on-LAN packet, asks another machine to over SSH, or runs a command of yours.
- **Power off**: connects over SSH and runs the shutdown command, or runs one of yours.
- **Play**: opens Moonlight through a hidden shortcut in your library, named after the last game launched.
  Resolution, bitrate and HDR are whatever you set in Moonlight.

It runs without root and opens no ports. Beyond your network and your own commands it only talks to GitHub, for the
[new version notice](#updating), which can be turned off. More in
[docs/ARQUITECTURA.md](docs/ARQUITECTURA.md) and [SECURITY.md](SECURITY.md) (both in Spanish).

## Requirements

- Steam Deck (or SteamOS in Game Mode) with [Decky Loader](https://decky.xyz).
- Moonlight (Flatpak or native) with the PC **already paired**. Perigeo reads the PCs from its configuration and never
  changes it.
- To power on: Wake-on-LAN enabled on the PC (and, away from home, an always-on machine), or your own command.
- To power off: SSH on the PC, or your own command.

## Install

1. On the Deck, in Desktop Mode, download `perigeo-0.3.1.zip` from the
   [latest release](https://github.com/jfrmorales/perigeo/releases/latest).
2. Go back to Game Mode.
3. In Decky: Settings → General → turn on Developer mode → Developer → *Install Plugin from ZIP File*.

### Updating

Decky only announces new versions of plugins from its store, and Perigeo is not there, so it does it itself: when the
panel is opened, at most **once every 24 hours**, it asks for the latest release at
`api.github.com/repos/jfrmorales/perigeo/releases/latest`. The request carries no data of yours (GitHub sees your IP
address, as with any visit). A new version shows at the top of the panel with **Update** and **What's new**.

- **Update** opens Decky's own confirmation: nothing is installed unless you accept it. When installing from an
  address, Decky sends the plugin's name and version to its store (an install counter).
- The button is disabled while there is an operation, a launch or an open session.
- To **turn it off**: Settings → General → *Announce new versions*. Turned off, no request is made.
- From 0.1.0, or if the button fails, download the new zip and install it as above. Settings are kept.

## First use

1. In Moonlight, pair the PC and open it once, so its game list is saved.
2. Open «···» → Decky → Perigeo. The PC should show as "Ready".
3. In **Settings**, choose how to power on and off. Wake-on-LAN usually works as is; powering off needs an SSH key set
   up once ([step by step](docs/CONFIGURATION.en.md#power-off-over-ssh)).
4. Try "Power off", wait for "Off or unreachable", then try "Power on".

## Configuration

PCs show up on their own. In **Settings** you choose, for each one, how to power it on and off:

| Action | Method | When |
|---|---|---|
| Power on | Wake-on-LAN | Deck and PC on the same network |
| Power on | Through another machine (SSH) | Away from home, or another network |
| Power on | Command | Web panel, VPN first, Home Assistant… |
| Power off | SSH | The usual choice |
| Power off | Command | Anything else |

A step-by-step example of each method in [docs/CONFIGURATION.en.md](docs/CONFIGURATION.en.md).

## Troubleshooting

| Symptom | What to check |
|---|---|
| No PC shows up | Pair the PC in Moonlight and open the menu again |
| The game list is empty or old | Open the PC in Moonlight: that updates it |
| Always "off or unreachable" | The Deck must reach the PC's GameStream port (47989); check the firewall, or the VPN when away |
| Wake-on-LAN does nothing | Enable it in the BIOS and in the OS; the MAC in settings must be the **wired** card's; it does not cross networks without help |
| It does not power off over SSH | Try the same command from a terminal on the Deck; the key cannot have a passphrase |
| It says "ready" while a game is running | Some hosts may not report the game to unpaired clients (see [HALLAZGOS](docs/HALLAZGOS.md), in Spanish) |
| Anything else | Logs are in `~/homebrew/logs/Perigeo/` |

## FAQ

**Does it work away from home?** Yes, without scripts: pick your [VPN](docs/CONFIGURATION.en.md#vpn) (WireGuard or
Tailscale) and, since Wake-on-LAN does not cross a VPN,
[a machine at home that wakes the PC](docs/CONFIGURATION.en.md#power-on-through-another-machine). Nothing connects
unless you confirm it.

**What is the shortcut with a game's name and "(Moonlight)"?** The one Perigeo launches with. It is hidden; if you
delete it, a new one is created.

**What if I suspend the Deck mid-game?** That is up to the host. Moonshine, for instance, closes the game after 60
seconds without a connection: save first.

**Why are some of my games missing?** The list has what the PC's host offers, as saved by Moonlight.

**Can it handle several PCs?** Yes: with more than one paired you get a selector, and each has its own settings.

## Compared to other plugins

- **[MoonDeck](https://github.com/FrogTheFrog/moondeck)** launches your Steam games on the PC even if the host does not
  list them, and is far more mature. In exchange, it needs MoonDeck Buddy installed on the PC.
- **[Moonrise](https://github.com/hgaiser/moonrise)** adds the PC to each game's "Play from" menu, matches names with
  your library and asks the host for its live game list. Perigeo does none of that. It documents no power control.
- **Perigeo** is about the PC: powering it on, powering it off and never doing so by accident, with configurable
  methods. Its game list is the one Moonlight saved.

## Build

You only need `podman` or `docker`; Node and Python run in containers.

```sh
make setup
```

```sh
make check
```

```sh
make build
```

The zip ends up in `dist/`. More in [CONTRIBUTING.md](CONTRIBUTING.md) (Spanish).

## License

[BSD-3-Clause](LICENSE), the Decky template's license.
