# Mole-Notify-Discord-bot

A nextcord bot using the cog + extension pattern, loosely modeled on the
[python-discord/bot](https://github.com/python-discord/bot) project structure.

## Environment settings

```bash
uv sync            # or: pip install -r requirements.txt
cp .env.example .env   # then fill in DISCORD_BOT_TOKEN
cp config-example.yaml config.yaml   # then fill in config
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
