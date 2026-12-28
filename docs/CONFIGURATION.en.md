# Configuration

*[Español](CONFIGURACION.md) · **English***

All data here is made up: a PC called `pc-juegos` at `192.0.2.10`.

Settings live in `~/homebrew/settings/Perigeo/settings.json`. They hold no secrets: the SSH key is referenced by its
path. If the file gets corrupted it is set aside as `settings.json.roto` and Perigeo starts from scratch.

## The PCs

They come from Moonlight (`Moonlight.conf`, Flatpak or native): name, addresses, port, MAC and game list. To add one,
pair it in Moonlight. All addresses are tried at once, and the first one (manual, local, remote) that answers with
the PC's identifier is used.

The name is the one the host announces (Moonshine, for instance, announces itself as such). You can set another one in
the settings, handy when several PCs share a name. It only changes how it looks in Perigeo: Moonlight is not touched.

## Power on with Wake-on-LAN

| Setting | Example | Default |
|---|---|---|
| MAC | `02:00:00:00:00:01` | empty: Moonlight's |
| Broadcast address | `192.0.2.255` | `255.255.255.255` |
| UDP port | `9` | `9` |

The packet is sent again every 15 s until the PC answers or 3 minutes go by. Wake-on-LAN must be enabled on the PC,
both in the BIOS and in the operating system.

## Power on with a command

The command is a program plus its arguments, written on one line (`~/bin/wake-pc.sh --fast`):

- It runs **without a shell**: no variables, pipes or `&&`. Use a script for those.
- Quotes group words; `~/` at the start of an argument is the Deck user's home.
- Exit code 0 means success. The last line it prints is shown as progress.
- It has 5 minutes. After that, Perigeo waits up to 90 s for GameStream to answer.
- It runs as the Deck user, without `sudo` and without Steam's environment (`LD_PRELOAD`, `LD_LIBRARY_PATH`).
- The script must be executable (`chmod +x`).

You do not need a script for the VPN: see [VPN](#vpn). Example: bring up a VPN and ask a web panel to wake the PC. The password lives in a separate file with `600`
permissions, never in the settings or in the command.

```bash
#!/bin/sh
# ~/bin/wake-pc.sh
set -eu
echo "Bringing up the VPN"
systemd-run --user --wait --pipe --quiet --collect nmcli connection up my-vpn >/dev/null
echo "Requesting power on"
curl -fsS -m 15 --netrc-file "$HOME/.config/perigeo/panel.netrc" -X POST http://192.0.2.5/wake
echo "Request sent"
```

With **Home Assistant**, do the same with its API and a token read from a file:
`curl -fsS -H @"$HOME/.config/perigeo/ha-header" -d '{"entity_id":"button.pc_juegos"}' http://192.0.2.5:8123/api/services/button/press`.

**Beware of `nmcli`**: run from Perigeo, a plain `nmcli connection up` fails with "Not authorized to control
networking", because the plugin runs outside your session. Prefix it with `systemd-run --user --wait --pipe --quiet
--collect`, as in the example.

## Power on through another machine

A Wake-on-LAN packet does not leave your network, nor cross WireGuard or Tailscale. If you have a machine that is
always on at home (a Raspberry Pi, a NAS, a server), Perigeo can log into it over SSH so it sends the packet.

| Setting | Example | Default |
|---|---|---|
| User | `player` | required |
| Relay machine address | `192.0.2.5` | required |
| SSH port | `22` | `22` |
| Private key path | `~/.ssh/perigeo_wake` | SSH's |
| Remote command | `wakeonlan {mac}` | `wakeonlan {mac}` |

`{mac}` is replaced by the PC's MAC (the one in settings, or Moonlight's). The command is repeated every 30 s until
the PC answers or 3 minutes go by. If it fails the first time, you are told right away.

Better use a key that can only do that, with [the example script](ejemplos/perigeo-wol) (comments in Spanish), which
has the MAC written in and reads no arguments (it only needs Python 3 on the relay):

1. On the Deck: `ssh-keygen -t ed25519 -f ~/.ssh/perigeo_wake -N ''`
2. On the relay: copy `perigeo-wol` to `~/bin/`, set your MAC and your network's broadcast, and `chmod +x`.
3. In its `~/.ssh/authorized_keys`:

   ```
   command="/home/player/bin/perigeo-wol",restrict ssh-ed25519 AAAA... perigeo
   ```

With such a key, the remote command in settings is ignored.

## VPN

To play away from home. In the PC's settings, **VPN** section: type, connection and home address. **Test** only looks
(does it exist, is it allowed, is it connected, does home answer); it connects nothing.

How it behaves:

- If the **home address** answers, you are at home and the VPN is not opened.
- If the PC does not answer, the VPN is off and home does not answer, the panel says "Away from home: VPN off" and
  offers **Connect VPN**. Picking a game asks before connecting. Nothing connects without confirmation.
- Perigeo **only closes the VPN it opened**: when the session ends (after the shutdown and the command run when you
  finish), when you power off from the menu, or if you cancel or the launch fails. If you connected it with the
  button, it stays until then or until **Disconnect VPN**. If it was already connected, it is left alone.
- If you bring it down and up again outside Perigeo while Perigeo has it noted as its own, it cannot tell and will
  close it.
- Updating or reloading the plugin does not close it.

### Home address

`host:port` (for IPv6, `[address]:port`) of something that accepts TCP connections **only when you are home**: the
router's web page, the relay machine… Empty, the relay machine is used if configured; otherwise there is no way to
know where you are and the panel just says "VPN off".

**Known limit**: on someone else's network with the same addresses as yours, another device may answer at that address
and Perigeo will think you are home. Pick an unusual port.

### WireGuard

1. In Desktop Mode, import your VPN file into NetworkManager and keep it from connecting by itself:

   ```bash
   sudo nmcli connection import type wireguard file my-vpn.conf
   ```

   ```bash
   sudo nmcli connection modify my-vpn connection.autoconnect no
   ```

2. In Perigeo: type "WireGuard or other", pick the connection and set the home address. No password is needed: your
   user brings it up. **Test** should say "allowed".

Other NetworkManager VPNs (OpenVPN…) work too if they ask for no password when connecting.

### Tailscale

**Not yet checked on a Deck.**

1. Install Tailscale (it does not ship with SteamOS) and log in from Desktop Mode.
2. Let your user control it, once:

   ```bash
   sudo tailscale set --operator=deck
   ```

3. To reach the PC: install Tailscale on it too and **add its Tailscale address in Moonlight** (Perigeo tries the
   addresses Moonlight has), or set up a *subnet router* at home.
4. In Perigeo: type "Tailscale" and the home address.

Perigeo only runs `tailscale up` and `tailscale down`; it does not log in or change settings.

## Power off over SSH

1. In a terminal on the Deck, create a key with no passphrase, only for this:

   ```bash
   ssh-keygen -t ed25519 -f ~/.ssh/perigeo_off -N ''
   ```

2. On the PC (Linux), let the user power off without a password. In `/etc/sudoers.d/perigeo`, using `visudo`:

   ```
   player ALL=(root) NOPASSWD: /usr/bin/systemctl poweroff
   ```

3. In the PC's `~/.ssh/authorized_keys`, restrict the key to that single command:

   ```
   command="sudo -n /usr/bin/systemctl poweroff",restrict ssh-ed25519 AAAA... perigeo
   ```

4. In Perigeo: user `player`, key `~/.ssh/perigeo_off`. Leave the address empty (whichever responds) and port 22.

The first connection accepts the PC's host key; if it changes later, SSH refuses and powering off fails. The default
remote command is `sudo -n systemctl poweroff`; with the restricted key from step 3 it is ignored and the PC's own
one is used. On a Windows PC with OpenSSH it could be `shutdown /s /t 0` (untested).

Perigeo considers the PC off once it stops answering (it waits 60 s), even if SSH drops before finishing.

## Power off with a command

Same rules as the power-on command. It runs even if the PC does not answer, in case it has to bring up a VPN first.
It succeeds if it exits with 0 and the PC stops answering.

```bash
#!/bin/sh
# ~/bin/shutdown-pc.sh
set -eu
systemd-run --user --wait --pipe --quiet --collect nmcli connection up my-vpn >/dev/null
ssh -i "$HOME/.ssh/perigeo_off" -o BatchMode=yes player@192.0.2.10 || true
echo "Power-off request sent"
```

Do not close the VPN in this script: Perigeo would find the PC unreachable before it has shut down and take it as
off. That is what the command run when you finish is for.

## Ask to power off after playing

On by default. It only asks when the session that Perigeo opened ends and the PC answers. With no answer, the PC
stays on.

## Command run when you finish

Optional, per PC (**When you finish** in its settings); empty does nothing. It runs when the session Perigeo opened
ends, after the prompt and, if you power off, after the shutdown. Also with the prompt disabled or when the PC does
not answer. Same rules as the other commands, with a **60 second** limit. If it fails, a notice shows its last line.

It does not run if you have opened another session with Perigeo meanwhile, a launch is waiting or the PC is being
powered on. Nor does it cover what does not go through that session: powering off from the menu without having
played, or a session that ends with the Deck off or Decky restarted.

Example, closing the VPN that the power-on command opened: `~/bin/close-vpn.sh`, or just
`systemd-run --user --wait --pipe --quiet --collect nmcli connection down my-vpn`.

```bash
#!/bin/sh
# ~/bin/close-vpn.sh
systemd-run --user --wait --pipe --quiet --collect nmcli connection down my-vpn >/dev/null 2>&1 || true
echo "VPN closed"
```
