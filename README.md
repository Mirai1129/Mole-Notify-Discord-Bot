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

- **Admin**: anyone whose Discord ID is in `admin_ids` in `config.yaml`.
  Admin commands use the `@require_admin` decorator from
  `src/core/permissions.py`.
- **User**: everyone else. Commands without the decorator are open to all.

Discord also hides `/extensions` from members who aren't server
administrators, but server owners can change that, so always keep
`@require_admin` on admin commands.

## Adding commands and events

Put a new file in `src/commands/` or `src/events/` with a `setup(bot)`
function. Every `.py` file there is loaded as an extension, so start the
name of a helper file with `_`. Admins can use `/extensions load`,
`unload`, `reload` and `list` without restarting the bot.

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

```bash
uv run python -m unittest discover -s tests
```

The tests use temporary config files and a fake Discord, so they never
touch the real bot token or the network.
