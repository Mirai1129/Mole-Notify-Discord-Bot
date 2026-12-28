from unittest import mock

import nextcord
from nextcord.ext import commands

from tests.base import BotTestCase, make_interaction

GENERAL = "src.commands.general"


class TestExtensions(BotTestCase):
    def setUp(self):
        super().setUp()
        from src.commands.admin import extensions

        self.extensions = extensions
        self.bot = mock.create_autospec(commands.Bot, instance=True)
        self.bot.extensions = {GENERAL: mock.Mock()}
        self.cog = extensions.Extensions(self.bot)

        patch = mock.patch.object(
            extensions, "walk_extensions", return_value=[GENERAL, "src.events.event"]
        )
        patch.start()
        self.addCleanup(patch.stop)

    async def run_command(self, command, *args, user_id=1):
        """Run a command as an admin and return the bot's reply."""
        interaction = make_interaction(user_id)
        await command.callback(self.cog, interaction, *args)
        reply = (
            interaction.followup.send.await_args
            or interaction.response.send_message.await_args
        )
        return reply.args[0]

    async def test_group_itself_does_nothing(self):
        interaction = make_interaction(user_id=1)
        await self.cog.extensions_group.callback(self.cog, interaction)
        interaction.response.send_message.assert_not_called()

    async def test_load(self):
        reply = await self.run_command(self.cog.load, GENERAL)
        self.bot.load_extension.assert_called_once_with(GENERAL)
        self.assertEqual(reply, f"✅ Done: `{GENERAL}`")

    async def test_unload(self):
        reply = await self.run_command(self.cog.unload, GENERAL)
        self.bot.unload_extension.assert_called_once_with(GENERAL)
        self.assertEqual(reply, f"✅ Done: `{GENERAL}`")

    async def test_unload_refuses_the_manager_itself(self):
        reply = await self.run_command(self.cog.unload, self.extensions.__name__)
        self.bot.unload_extension.assert_not_called()
        self.assertIn("can't unload itself", reply)

    async def test_reload(self):
        reply = await self.run_command(self.cog.reload, GENERAL)
        self.bot.reload_extension.assert_called_once_with(GENERAL)
        self.assertEqual(reply, f"✅ Done: `{GENERAL}`")

    async def test_list_all(self):
        reply = await self.run_command(self.cog.list_all)
        self.assertEqual(reply, f"🟢 `{GENERAL}`\n🔴 `src.events.event`")

    async def test_commands_are_admin_only(self):
        for command, args in (
            (self.cog.load, [GENERAL]),
            (self.cog.unload, [GENERAL]),
            (self.cog.reload, [GENERAL]),
            (self.cog.list_all, []),
        ):
            with self.subTest(command.name):
                reply = await self.run_command(command, *args, user_id=2)
                self.assertIn("not allowed", reply)

    async def test_replies_are_only_visible_to_the_admin(self):
        for command, args in (
            (self.cog.list_all, []),
            (self.cog.unload, [self.extensions.__name__]),
        ):
            interaction = make_interaction(user_id=1)
            await command.callback(self.cog, interaction, *args)
            interaction.response.send_message.assert_awaited_once_with(
                mock.ANY, ephemeral=True
            )

        # The replies after a defer are as visible as the defer itself.
        interaction = make_interaction(user_id=1)
        await self.cog.load.callback(self.cog, interaction, GENERAL)
        interaction.response.defer.assert_awaited_once_with(ephemeral=True)

    async def test_run_asks_discord_to_wait_before_the_change(self):
        steps = []
        interaction = make_interaction(user_id=1)
        interaction.response.defer.side_effect = lambda **_: steps.append("wait")
        self.bot.load_extension.side_effect = lambda _: steps.append("load")
        await self.cog._run(interaction, self.bot.load_extension, GENERAL)
        self.assertEqual(steps, ["wait", "load"])

    async def test_run_updates_discord_after_the_change(self):
        await self.cog._run(make_interaction(1), self.bot.load_extension, GENERAL)
        self.bot.sync_all_application_commands.assert_awaited_once_with()

    async def test_run_refuses_unknown_extensions(self):
        interaction = make_interaction(user_id=1)
        await self.cog._run(interaction, self.bot.load_extension, "os")
        self.bot.load_extension.assert_not_called()
        interaction.followup.send.assert_awaited_once_with(
            "❌ That extension doesn't exist."
        )

    async def test_run_logs_errors_and_keeps_them_out_of_the_reply(self):
        extension_error = commands.ExtensionError("secret", name=GENERAL)
        discord_error = nextcord.HTTPException(mock.Mock(), "secret")
        for method, error in (
            (self.bot.load_extension, extension_error),
            (self.bot.sync_all_application_commands, discord_error),
            (self.bot.sync_all_application_commands, ConnectionResetError("secret")),
        ):
            method.side_effect = error
            interaction = make_interaction(user_id=1)
            with (
                self.subTest(type(error).__name__),
                self.assertLogs("mole_notify", "ERROR"),
            ):
                await self.cog._run(interaction, self.bot.load_extension, GENERAL)
                interaction.followup.send.assert_awaited_once_with(
                    "❌ That failed. Check the bot's log."
                )
            method.side_effect = None

    def test_setup_adds_the_cog(self):
        self.extensions.setup(self.bot)
        cog = self.bot.add_cog.call_args.args[0]
        self.assertIsInstance(cog, self.extensions.Extensions)
