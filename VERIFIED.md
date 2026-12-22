# Live verification

16 eggs passed a full live boot (install script + runtime container reaching its ready log) on a NodeRings test VPS (Debian 12, 2 vCPU, 4 GB RAM) on 2026-12-22, using `scripts/verify-egg.py`. Eggs were tested one at a time.

| Egg | Path | Install | Boot | Runtime image | Ready log |
|---|---|---|---|---|---|
| Paper | `eggs/minecraft/java/egg-paper.json` | 2.5s | 18.4s | `ghcr.io/pterodactyl/yolks:java_25` | `)! For help, type` |
| Purpur | `eggs/minecraft/java/egg-purpur.json` | 4.7s | 23.6s | `ghcr.io/pelican-eggs/yolks:java_25` | `)! For help, type` |
| Vanilla Minecraft | `eggs/minecraft/java/egg-vanilla-minecraft.json` | 1.1s | 12.3s | `ghcr.io/pterodactyl/yolks:java_25` | `)! For help, type` |
| Fabric | `eggs/minecraft/java/egg-fabric.json` | 9.1s | 12.4s | `ghcr.io/pelican-eggs/yolks:java_25` | `)! For help, type` |
| Vanilla Bedrock | `eggs/minecraft/bedrock/egg-vanilla-bedrock.json` | 14.5s | 11.7s | `ghcr.io/pelican-eggs/yolks:debian` | `Server started` |
| Velocity | `eggs/minecraft/proxy/egg-velocity.json` | 2.4s | 3.2s | `ghcr.io/pelican-eggs/yolks:java_25` | `Done (` |
| Waterfall | `eggs/minecraft/proxy/egg-waterfall.json` | 2.5s | 14.4s | `ghcr.io/pelican-eggs/yolks:java_17` | `Listening on` |
| Terraria Vanilla | `eggs/sandbox/egg-terraria-vanilla.json` | 8s | 22.9s | `ghcr.io/parkervcp/yolks:debian` | `Type 'help' for a list of commands` |
| Factorio | `eggs/sandbox/egg-factorio.json` | 13.4s | 3.2s | `ghcr.io/parkervcp/yolks:debian` | `Hosting game at` |
| OpenMP | `eggs/gta/egg-open-m-p.json` | 3.5s | 8.3s | `ghcr.io/parkervcp/games:samp` | `started on port` |
| Mindustry | `eggs/sandbox/egg-mindustry.json` | 1.2s | 9.1s | `ghcr.io/parkervcp/yolks:java_17` | `Server loaded.` |
| Mumble Server | `eggs/voice/egg-mumble-server.json` | 0.5s | 6.7s | `ghcr.io/pelican-eggs/yolks:voice_mumble` | `Server listening on` |
| TeamSpeak 3 | `eggs/voice/egg-teamspeak3.json` | 1.8s | 3.2s | `ghcr.io/pelican-eggs/yolks:debian` | `listening on 0.0.0.0:` |
| Unturned | `eggs/survival/egg-unturned.json` | 121.3s | 27.5s | `ghcr.io/parkervcp/steamcmd:debian` | `Loading level: 100%` |
| Valheim | `eggs/survival/egg-valheim.json` | 85.9s | 43.1s | `ghcr.io/parkervcp/games:valheim` | `DungeonDB Start` |
| Left 4 Dead 2 | `eggs/steamcmd/egg-left4-dead2.json` | 20.1s | 198.1s | `ghcr.io/parkervcp/games:source` | `Connection to Steam servers successful.` |

## Bugs found and fixed during live testing

- **Velocity, Waterfall, Travertine, Folia**: install scripts called the PaperMC v2 API, which now returns 410 (sunset). Moved to `fill.papermc.io/v3`. Velocity and Waterfall re-tested live and pass.
- **Purpur, Fabric, Velocity, Waterfall, Travertine**: the first (default) runtime image was Java 8, but current builds need Java 21/25. Images are now listed newest first.
- **Mindustry**: current server jar needs Java 17 (class file 61); the Java 11 image was replaced with Java 17/21.
- **Harness**: `verify-egg.py` now opens world-writable server files like Wings does after install, attaches a TTY, fills required empty password variables, and records install and boot time separately.

## Tested, not passing on a 4 GB VPS

- `eggs/survival/egg-project-zomboid.json`: Install OK; runtime OOM-killed at 2.5 GB on a 4 GB VPS (needs 4 GB+ server RAM and ADMIN_PASSWORD).
- `eggs/source/egg-garry-s-mod--reworked.json`: Install OK; no 'gameserver Steam ID' ready log without a Steam GSLT (STEAM_ACC).
- `eggs/source/egg-team-fortress2.json`: Install OK; SteamAPI_Init did not finish without a Steam GSLT.
- `eggs/sandbox/egg-core-keeper.json`: Install OK; Unity runtime segfaulted under xvfb on test VPS.
- `eggs/voice/egg-teamspeak6.json`: Install OK; needs TSSERVER_LICENSE_ACCEPTED=accept (default 'deny') to start.
- `eggs/minecraft/java/egg-spigot.json`: BuildTools install needs Java 25 for latest MC; install image is Java 21.
- `eggs/gta/egg-five-m.json`: FXServer boots up to sv_licenseKey check; needs a Cfx.re license key.

## Not tested (need more than 4 GB RAM)

Rust, Palworld, Enshrouded, Satisfactory, 7 Days To Die, V Rising, Counter-Strike 2.

Every other egg is marked `Schema & image validated`.
