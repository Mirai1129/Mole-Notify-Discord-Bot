from itertools import count
from unittest import mock

import nextcord

from src.main import create_bot
from tests.base import BotTestCase

GUILD_ID = 111
BOT_ID = 9


class FakeDiscordTestCase(BotTestCase):
    """Run the real bot, replacing only the requests it sends to Discord."""

    def setUp(self):
        super().setUp()
        self.commands = {}  # What Discord shows to users, by command name.
        self.new_ids = count(1001)
        self.replies = mock.AsyncMock()
        for target, name in (
            (nextcord.InteractionResponse, "send_message"),
            (nextcord.InteractionResponse, "defer"),
            (nextcord.Webhook, "send"),
        ):
            replacement = mock.AsyncMock() if name == "defer" else self.replies
            patch = mock.patch.object(target, name, replacement)
            patch.start()
            self.addCleanup(patch.stop)

    async def start_bot(self):
        self.bot = create_bot()
        self.state = self.bot._connection
        self.state._get_client = lambda: self.bot
        self.state.application_id = BOT_ID
        self.state.user = mock.Mock(id=BOT_ID)

        http = self.state.http
        http.get_guild_commands = self._get_commands
        http.upsert_guild_command = self._save_command
        http.delete_guild_command = self._delete_command
        await self.bot.sync_all_application_commands()

    async def _get_commands(self, application_id, guild_id):
        return list(self.commands.values())

    async def _save_command(self, application_id, guild_id, payload):
        saved = self.commands.get(payload["name"])
        ids = {
            "id": saved["id"] if saved else str(next(self.new_ids)),
            "application_id": str(application_id),
            "guild_id": str(guild_id),
            "version": "1",
        }
        self.commands[payload["name"]] = payload | ids
        return self.commands[payload["name"]]

    async def _delete_command(self, application_id, guild_id, command_id):
        for name, command in list(self.commands.items()):
            if command["id"] == str(command_id):
                del self.commands[name]

    async def use_command(self, name, subcommand=None, extension=None, user_id=2):
        """Send a slash command to the bot like Discord does, return the reply."""
        data = {"id": self.commands[name]["id"], "name": name, "type": 1}
        if subcommand:
            option = {"name": subcommand, "type": 1, "options": []}
            if extension:
                option["options"] = [
                    {"name": "extension", "type": 3, "value": extension}
                ]
            data["options"] = [option]

        interaction = nextcord.Interaction(
            data={
                "id": "1",
                "application_id": str(BOT_ID),
                "type": 2,
                "token": "token",
                "version": 1,
                "guild_id": str(GUILD_ID),
                "channel_id": "10",
                "member": member(user_id),
                "data": data | {"guild_id": str(GUILD_ID)},
            },
            state=self.state,
        )
        self.replies.reset_mock()
        await self.bot.process_application_commands(interaction)
        return self.replies.await_args.args[0]


def member(user_id):
    return {
        "user": {
            "id": str(user_id),
            "username": "Mole",
            "discriminator": "0",
            "avatar": None,
        },
        "roles": [],
        "joined_at": None,
        "permissions": "8",
        "deaf": False,
        "mute": False,
        "flags": 0,
    }
