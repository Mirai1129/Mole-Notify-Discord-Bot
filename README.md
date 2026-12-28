# Mole-Notify-Discord-bot

A nextcord bot using the cog + extension pattern, loosely modeled on the
[python-discord/bot](https://github.com/python-discord/bot) project structure.

## Environment settings

```bash
uv sync
cp .env.example .env   # then fill in DISCORD_BOT_TOKEN
cp config-example.yaml config.yaml   # then fill in config
```

## Environments: prod and beta

Set the mode in `.env`:

```bash
ENV_MODE=prod   # or ENV_MODE=beta
```

`config.yaml` has a section per mode:

```yaml
prod:
  guild_ids:
    - 111111
  admin_ids:
    - 111111
  channels:
    voice_event_channel_id: 111111
beta:
  guild_ids:
    - 222222
  admin_ids:
    - 222222
  channels:
    voice_event_channel_id: 222222
```

The token is per mode too: `DISCORD_BOT_TOKEN_PROD` for prod, falling
back to `DISCORD_BOT_TOKEN` when unset, and `DISCORD_BOT_TOKEN_BETA`
for beta. Beta has no fallback, so it can never start the production
bot by mistake. A flat `config.yaml` without
`prod:` / `beta:` sections still works and is treated as prod.

Run beta with:

```bash
ENV_MODE=beta ./run.sh
```

## Running project

```bash
./run.sh
```

## Permissions: admin vs user

Permissions are split in exactly one place, `src/core/permissions.py`:

- **Admin** — a user whose Discord ID is listed in `admin_ids` in
  `config.yaml`. Lookups use a `frozenset` (O(1)) loaded from the
  frozen `Settings` object in `src/core/config.py`.
- **User** — everyone else, by default. User commands (`ping`, `sorry`,
  `mole_talk`) need no permission check at all.

Admin commands live under `src/commands/admin/` (currently
`/extensions load|unload|reload|list`) and are decorated with
`@require_admin`, which centralises the check and sends a generic
ephemeral denial to non-admins. Do not add per-command owner checks.

> `default_member_permissions=administrator` on an admin slash command
> is only a Discord-side hint for the client UI. It is **not** the
> security boundary — the runtime `ADMIN_IDS` check is. Server admins
> can change that Discord permission, so the bot must never trust it.

Extension names passed to `/extensions` must match
`^[A-Za-z_][A-Za-z0-9_.]*$` and be in the discoverable allowlist
(`src/utils/extensions.py`); anything else is rejected with a generic
error, and failures are logged server-side only — exception details
are never sent to Discord.

## Intents

The bot uses least-privilege intents (`src/main.py`): `guilds` and
`voice_states` only — what slash commands and voice-state notices
actually need. It does not request `Intents.all()`.

## Linting and formatting

```bash
uv run ruff check .    # or: ruff check .
uv run ruff format --check .
uv run ruff format .   # apply formatting
```

Ruff is a dev dependency (`[dependency-groups] dev` in
`pyproject.toml`, line length 88). Run `uv sync --group dev` (or
`uv lock` first if you change dependencies) to install it.

## Tests

Stdlib `unittest` only — no extra test dependencies:

```bash
python -m unittest discover -s tests -v
```

Tests use temporary config / `.env` files and mocked Discord
objects, so they never touch the real bot token or the network.
`bot.run()` is never called. To run them, `nextcord`,
`python-dotenv` and `pyyaml` need to be installed (`uv sync`).

`tests/test_config.py` covers prod/beta settings, `test_permissions.py`
covers the admin/user split, `test_extensions_discovery.py` covers
extension discovery, `test_main.py` covers intents and bot startup,
`test_events.py` covers voice-event embeds, and
`test_integration.py` is an end-to-end smoke test that loads the bot
with dummy prod and beta configs.
