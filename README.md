# Mole Notify Discord Bot

Posts a message when someone joins, leaves or switches voice channels.

## Setup

1. Install [uv](https://docs.astral.sh/uv/), then run:

   ```bash
   uv sync
   cp .env.example .env
   cp config-example.yaml config.yaml
   ```

2. Put your bot token in `.env`.
3. Put your server, admin and channel IDs in `config.yaml`.

## Run

```bash
./run.sh
```

On Windows, run it in Git Bash. To run the test bot instead, set
`ENV_MODE=beta` in `.env`.
