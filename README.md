# nvtop2i

A terminal GPU monitor in the style of [nvtop](https://github.com/Syllo/nvtop), for NVIDIA and AMD GPUs. It shows the GPUs of your own machine and of any hosts you can reach over SSH, all on one screen.

Use it to watch GPU load, memory, temperature and power on a workstation and on remote servers from one terminal, for example a desktop with a GeForce and a Radeon card plus a GPU server reached over SSH. Nothing is installed on the remote hosts: it only needs `nvidia-smi` for NVIDIA cards or the `amdgpu` driver for AMD ones.

![nvtop2i showing an NVIDIA and an AMD GPU on one host and an NVIDIA GPU on another, each host with a CPU line](docs/screenshot.png)

Each GPU has the usual nvtop header: clocks, temperature, fan, power, PCIe link and throughput, plus utilization and memory bars. Under it sits a chart of the last 60 seconds of GPU use, memory use and temperature. Each host also gets one line with its CPU temperature, load, CPU use and memory. A second view lists the GPU processes of every host.

## Supported GPUs

| GPU | Read with | Shown |
|---|---|---|
| NVIDIA | `nvidia-smi` | usage, memory, temperature, fan, power, clocks, PCIe link and throughput |
| AMD (`amdgpu` driver) | `/sys/class/drm`, name from `lspci` | usage, memory, temperature, fan, power, clocks, PCIe link |
| MetaX | `mx-smi` | one-line layout, without clocks, fan or PCIe |
| Google Cloud TPU | the `/dev/accel*` devices of the host | one-line layout, without clocks, fan or PCIe |

NVIDIA works with any card that `nvidia-smi` lists. AMD works with any card the `amdgpu` driver exposes under `/sys/class/drm`; the older `radeon` driver is not read. Intel and Apple GPUs are not supported.

I have tried it on an RTX 3080 Ti and an RTX 5090 (NVIDIA) and on an RX 580 (AMD), all on Linux. Other cards should work but have not been tested here. MetaX and TPU hosts come from the code nvtop2i started from and were not retested.

- A host can mix vendors. Each card gets its own block, numbered as Device 0, 1 and so on.
- Per-process usage is read for NVIDIA, MetaX and TPU hosts, but not for AMD yet, so the process view lists nothing for an AMD card. PCIe throughput (RX and TX) is read for NVIDIA only.
- The AMD name comes from `lspci`, which only knows the chip family. An RX 580 shows as `RX 470/480/570/570X/580/580X/590`.
- A GPU the driver stops reading is shown as a fault, not as an idle card (see Notes).

## Install

You need Python 3 (developed on 3.13) and [uv](https://docs.astral.sh/uv/) or pip.

```
uv tool install git+https://github.com/brenoperucchi/nvtop2i
```

With pip:

```
pip install git+https://github.com/brenoperucchi/nvtop2i
```

To update with uv, run `uv tool upgrade nvtop2i`.

### Windows

`windows-curses` is installed automatically. If the `nvtop2i` command is not found, the Scripts folder is not on your `PATH`; run `py -m nvtop2i` instead. The local GPUs are read with `nvidia-smi`. With the Windows (WDDM) driver the process list is empty and PCIe throughput shows `--`.

## Quick start

1. Run the setup once. It asks about each host and saves the answers:

   ```
   nvtop2i --setup
   ```

2. From then on, start the monitor with:

   ```
   nvtop2i
   ```

The local GPUs are always shown, so the monitor works without any config if you only have one machine. If you start it with no config in a terminal, it offers to run the setup.

### What the setup asks

For every host it asks for a name, an address, a user, an SSH port, a private key and an optional jump host. It then connects and tells you how many GPUs it found. You can also import hosts from your `~/.ssh/config` and pick the ones you want.

If the host rejects your key, the setup can copy your public key to it using your password once. The password is never written to disk. If you have no key yet, the setup can create an ed25519 one.

### Requirements on each host

- SSH login without a password prompt (a key or an agent).
- `nvidia-smi` in the `PATH` of a non-interactive `bash` for NVIDIA GPUs. AMD GPUs need nothing extra, only the `amdgpu` driver (see Supported GPUs).

## Config file

The setup writes `~/.config/nvtop2i/config.ini`, readable only by you. It holds no passwords, only the path to your key. You can edit it by hand:

```ini
[general]
refresh = 2
show_cpu = yes
chart_temp = yes
temp_scale = fixed

[host lab]
hostname = 10.0.0.5
user = me
port = 22
identity_file = ~/.ssh/id_ed25519
proxy_jump = bastion
```

| Setting | Meaning |
|---|---|
| `refresh` | Seconds between updates, at least 1 (default 2) |
| `show_cpu` | `yes` or `no`: the CPU and memory line under each host (default yes) |
| `chart_temp` | `yes` or `no`: the temperature line in the charts (default yes) |
| `temp_scale` | `fixed` or `auto`: the temperature axis of the charts. `fixed` is 30 to 90 °C (default); `auto` fits the last minute, so small swings stay visible. The `a` key switches it while running |
| `hostname` | Address of the host (default: the section name) |
| `user` | SSH user (default: your current user) |
| `port` | SSH port (default 22) |
| `identity_file` | Private key to use (optional) |
| `proxy_jump` | Another configured host to connect through (optional) |

The file lives in `$XDG_CONFIG_HOME/nvtop2i/` when that variable is set. Set `NVTOP2I_CONFIG` to use a file somewhere else.

## Command line

```
nvtop2i                          # local GPUs plus the hosts in the config file
nvtop2i --setup                  # run the setup again to add or change hosts
nvtop2i -r 5                     # refresh every 5 seconds, overriding the config
nvtop2i --ssh-config ./gpu_hosts # read hosts from an SSH config file instead
nvtop2i --version
```

With `--ssh-config`, every `Host` entry of that file is polled, so a file that lists only the machines with GPUs works best. `ProxyJump` and `ProxyCommand` are supported there.

Each host has its own thread and keeps one SSH connection open, so a slow or dead host only affects its own rows. After a failure the connection is retried with a growing delay. A host that has not answered for three refresh intervals (at least 10 seconds) is marked with the time since its last update.

## Keys

Every action has a letter, because desktops often keep the function keys for themselves. The function keys work too when your terminal receives them.

| Key | Action |
|---|---|
| `←` `→` | select a host |
| `↑` `↓` | select a process (process view) |
| `v`, `Tab` or `F9` | switch between the charts (default) and the process table |
| `h` or `F2` | fold or unfold the selected host |
| `t` | show or hide the temperature line in the charts |
| `a` | switch the temperature axis between fixed (30 to 90 °C) and auto (fitted to the last minute) |
| `c` or `F8` | compact view, one line per GPU |
| `i` or `F6` | next refresh interval: 1, 2, 5, 10 or 30 seconds |
| `s` or `F3` | cycle the process sort: memory, GPU %, PID, user, host (process view) |
| `f`, `/` or `F4` | filter processes by host, user or command; Enter applies, Esc clears (process view) |
| `r` | refresh now |
| `q`, `Esc` or `F10` | quit |

The view switches to compact on its own when the terminal is narrower than 100 columns or too short for the full layout. `F5 Kill` is shown greyed out; killing processes is not implemented.

Bars are green below 50 %, yellow up to 80 % and red above. Temperature is green below 60 °C, yellow up to 80 °C and red above.

## Notes

- Under each host, one line shows CPU use, CPU temperature, load and memory. It is read from `/proc` and the hwmon sensors, so it needs a Linux host; it is left out on Windows and in the compact view. CPU use is measured between two refreshes, so it shows `--` right after start.
- The local machine is listed under its own hostname.
- Connection drops, failed attempts, reconnections and GPU faults are written to `~/.local/state/nvtop2i/nvtop2i.log` (set `NVTOP2I_LOG` to move it). A host row shows the attempt number and the time left until the next try.
- When the driver loses a card, the block shows `! GPU requires reset` (red) or `! no reading from driver` (yellow) instead of a row of `--`, and the load bar shows `--` instead of `0%`. The log gets one line when the fault starts and one when it clears. A plain `[N/A]` (WSL) is not a fault.
- PCIe throughput comes from `nvidia-smi dmon` and is reported in MB/s.
- On Windows hosts that run `nvidia-smi` inside WSL, the process list is usually empty and fan, power or PCIe values may show as `--`.
- Windows hosts whose OpenSSH default shell is `cmd.exe` work because the probe script is sent base64-encoded instead of single-quoted.
- Hosts under `*.nci.org.au` are treated as Gadi login nodes, and the GPU compute nodes allocated to your jobs are discovered every minute.

## Development

```
uv run python -m pytest
```

The layout code builds plain lines of text, so most of the interface is tested without a terminal.

## Credits and license

nvtop2i started from [gnvitop](https://github.com/Linwei94/gnvitop) by Linwei94 (MIT). The SSH config parsing, the MetaX and TPU probes and the Gadi node discovery still come from that code. The terminal interface, the monitor, the setup and the tests are new. The first commit imports gnvitop 0.5.0 as it was; its earlier history is in that repository.

The layout follows nvtop's look. No code was taken from nvtop, which is GPL-3.0.

MIT, see [LICENSE](LICENSE).
- Next to each NVIDIA card's name the block shows who made the board, read from the PCI subsystem id, for example `ASUS ROG Astral OC` or `Gigabyte 4081`. A model name is shown only for ids confirmed to belong to it, and any other id of a known maker shows as the maker plus the id (`ASUS 89ee`), so two different boards never look the same.
- The first time a run sees a card, the log gets a line with its name, board and PCI slot, and the card is added to `~/.local/state/nvtop2i/gpu-inventory.json` (set `NVTOP2I_INVENTORY` to move it). Each entry has the host, name, board, slot, UUID, VBIOS, driver and VRAM, when the card was first and last seen, and a list of what changed, such as a new driver or another slot. The file is readable only by you.
