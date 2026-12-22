# Third-Party Licenses & Attribution

This repository curates, normalizes, fixes, and validates game-server eggs in `PTDL_v2` format (compatible with both Pterodactyl and Pelican panels).

All upstream eggs included in `eggs/` are sourced from MIT-licensed repositories in the [pelican-eggs](https://github.com/pelican-eggs) organization:

- `pelican-eggs/minecraft` — MIT License
- `pelican-eggs/games-steamcmd` — MIT License
- `pelican-eggs/games-standalone` — MIT License
- `pelican-eggs/voice` — MIT License
- `pterodactyl/panel` (built-in Paper, Vanilla Minecraft, Team Fortress 2 eggs) — MIT License

Each egg retains its original `author` field in its JSON metadata. Modifications made in this repository (converting Pelican-only `PLCN_v1/v2/v3` eggs to `PTDL_v2`, normalizing malformed `docker_images` fields, and replacing dead container image tags) are likewise released under the MIT License.
