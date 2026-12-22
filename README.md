# NodeRings Game Server Eggs (Pterodactyl & Pelican)

A curated, standardized collection of **249 game and voice server eggs** in `PTDL_v2` format — ready to import into both **Pterodactyl** and **Pelican** panels.

Maintained by the **NodeRings team** ([NodeRings](https://noderings.com) — a marketplace for VPS providers, founded in 2025).

## What makes this repository different

- **One clean `PTDL_v2` format for both panels:** Upstream duplicates between `PLCN_*` and `PTDL_v2` are deduplicated, and 13 Pelican-only eggs have been converted cleanly to `PTDL_v2` so every JSON file imports into both Pterodactyl and Pelican without errors.
- **Broken upstream eggs fixed:** Automated validation caught and repaired dead container tags (such as retired `bitnami/dotnet-sdk:6-debian-11` and `ghcr.io/pelican-eggs/yolks:java_18`) and malformed `docker_images` fields.
- **Continuous registry & schema validation:** Every push and weekly scheduled GitHub Actions run checks all 249 eggs for strict `PTDL_v2` schema compliance and verifies every installation and runtime container tag against GHCR, Docker Hub, MCR, and Quay.
- **Live Docker verification harness included:** `scripts/verify-egg.py` runs each egg's real installation container and runtime container end-to-end in Docker and checks for its ready log marker.

## Categories (249 eggs)

| Category | Directory | Eggs |
| --- | --- | ---: |
| FPS & Tactical Shooters | [`eggs/fps/`](eggs/fps/) | 22 |
| GTA (FiveM, RedM, open.mp, SA-MP, MTA) | [`eggs/gta/`](eggs/gta/) | 9 |
| Minecraft (Bedrock Edition) | [`eggs/minecraft/bedrock/`](eggs/minecraft/bedrock/) | 7 |
| Minecraft (Java Edition) | [`eggs/minecraft/java/`](eggs/minecraft/java/) | 34 |
| Minecraft Proxies | [`eggs/minecraft/proxy/`](eggs/minecraft/proxy/) | 8 |
| Sandbox & Building | [`eggs/sandbox/`](eggs/sandbox/) | 43 |
| Source & GoldSrc (CS2, GMod, TF2, L4D2) | [`eggs/source/`](eggs/source/) | 12 |
| Other Standalone Games | [`eggs/standalone/`](eggs/standalone/) | 25 |
| Other SteamCMD Games | [`eggs/steamcmd/`](eggs/steamcmd/) | 42 |
| Survival & Open-World | [`eggs/survival/`](eggs/survival/) | 42 |
| Voice Servers | [`eggs/voice/`](eggs/voice/) | 5 |

Browse the full searchable table with recommended RAM/disk specs and verification status in **[`CATALOG.md`](CATALOG.md)** (or machine-readable [`catalog.json`](catalog.json)).

## Quick Import

### Pelican Panel
1. Open **Admin → Eggs → Import Egg**.
2. Upload any `egg-*.json` file from [`eggs/`](eggs/) (or paste its raw GitHub URL).
3. Create a server using the imported egg and configure its startup variables.

### Pterodactyl Panel
1. Open **Admin → Nests**, pick or create a Nest, and click **Import Egg**.
2. Upload any `egg-*.json` file from [`eggs/`](eggs/).
3. Create a server with the egg and allocate its game port.

## Automated Validation & Live Testing

### Validate schema & Docker image tags (no Docker daemon required)
```bash
python3 scripts/validate-eggs.py --check-images
```

### Live-test eggs end-to-end in Docker on an Ubuntu 24.04 VPS
```bash
# Test a single egg
python3 scripts/verify-egg.py --egg eggs/minecraft/java/egg-paper.json

# Test the top 24 priority game eggs (Paper, Purpur, Fabric, Bedrock, Velocity, FiveM, CS2, Rust, Valheim, Palworld, etc.)
python3 scripts/verify-egg.py --priority

# Or bootstrap a fresh Ubuntu 24.04 VPS and run the priority suite
bash scripts/setup-vps.sh
```

## Hosting Game Servers

Need a VPS to run Pterodactyl or Pelican Wings? Compare VPS plans across regions and providers on [NodeRings](https://noderings.com), or browse game server directories on [noderings.com/servers](https://noderings.com/servers).

## License & Attribution

Released under the [MIT License](LICENSE). All upstream eggs are sourced from MIT-licensed repositories in [pelican-eggs](https://github.com/pelican-eggs); see [LICENSES.md](LICENSES.md) for full attribution.

## Live verification

16 eggs are live-boot verified on a 4 GB NodeRings VPS (Paper, Purpur, Vanilla, Fabric, Bedrock, Velocity, Waterfall, Terraria, Factorio, open.mp, Mindustry, Mumble, TeamSpeak 3, Unturned, Valheim, Left 4 Dead 2). See [VERIFIED.md](VERIFIED.md) for times, images and fixes.
