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

Example: bring up a VPN and ask a web panel to wake the PC. The password lives in a separate file with `600`
permissions, never in the settings or in the command.

```bash
#!/bin/sh
# ~/bin/wake-pc.sh
set -eu
echo "Bringing up the VPN"
nmcli connection up my-vpn >/dev/null
echo "Requesting power on"
curl -fsS -m 15 --netrc-file "$HOME/.config/perigeo/panel.netrc" -X POST http://192.0.2.5/wake
echo "Request sent"
```

With **Home Assistant**, do the same with its API and a token read from a file:
`curl -fsS -H @"$HOME/.config/perigeo/ha-header" -d '{"entity_id":"button.pc_juegos"}' http://192.0.2.5:8123/api/services/button/press`.

If you only need the VPN to play, close it with the [command run when you finish](#command-run-when-you-finish).
While the VPN is down the PC shows as "off or unreachable", and launching a game asks you before running anything.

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
nmcli connection up my-vpn >/dev/null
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
`nmcli connection down my-vpn`.

```bash
#!/bin/sh
# ~/bin/close-vpn.sh
nmcli connection down my-vpn >/dev/null 2>&1 || true
echo "VPN closed"
```
