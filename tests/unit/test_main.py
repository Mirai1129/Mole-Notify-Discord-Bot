from unittest import mock

import nextcord
from nextcord.ext import commands

from src import main
from tests.base import BotTestCase, make_interaction


class TestCreateBot(BotTestCase):
    def create_bot(self, extensions=()):
        with mock.patch.object(main, "walk_extensions", return_value=extensions):
            return main.create_bot()

    def test_only_needed_intents_are_requested(self):
        self.assertEqual(
            self.create_bot().intents, nextcord.Intents(guilds=True, voice_states=True)
        )

    def test_every_extension_is_loaded(self):
        with mock.patch.object(commands.Bot, "load_extension") as load:
            self.create_bot(["one", "two"])
        self.assertEqual(load.call_args_list, [mock.call("one"), mock.call("two")])

    def test_failed_extension_is_logged_and_the_rest_still_load(self):
        error = commands.ExtensionError("boom", name="one")
        with (
            mock.patch.object(
                commands.Bot, "load_extension", side_effect=[error, None]
            ) as load,
            self.assertLogs("mole_notify", "ERROR") as logs,
        ):
            self.create_bot(["one", "two"])
        self.assertEqual(load.call_count, 2)
        self.assertIn("one", logs.output[0])

    async def test_on_ready_is_logged(self):
        bot = self.create_bot()
        with self.assertLogs("mole_notify", "INFO") as logs:
            await bot.on_ready()
        self.assertIn("has connected to Discord", logs.output[0])

    async def test_log_command_shows_the_user_channel_and_command(self):
        interaction = make_interaction(user_id=2)
        interaction.user.__str__.return_value = "Mole"
        interaction.channel.name = "general"
        interaction.channel_id = 10
        interaction.application_command.qualified_name = "extensions list"
        with self.assertLogs("mole_notify", "INFO") as logs:
            await self.create_bot()._application_command_before_invoke(interaction)
        self.assertEqual(
            logs.output,
            ["INFO:mole_notify:Mole (2) in #general(10) used /extensions list"],
        )


class TestMain(BotTestCase):
    def test_bot_runs_with_the_token(self):
        with mock.patch.object(main, "create_bot") as create_bot:
            main.main()
        create_bot.return_value.run.assert_called_once_with("prod-token")

    def test_missing_token_stops_the_bot(self):
        self.configure(env="ENV_MODE=beta\nDISCORD_BOT_TOKEN=prod-token")
        with (
            mock.patch.object(main, "create_bot") as create_bot,
            self.assertRaisesRegex(SystemExit, "beta"),
        ):
            main.main()
        create_bot.assert_not_called()
