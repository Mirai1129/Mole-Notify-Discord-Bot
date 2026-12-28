from unittest import mock

from tests.base import BotTestCase, make_interaction


class TestGeneralCommand(BotTestCase):
    def setUp(self):
        super().setUp()
        # The command files read the settings when they are imported.
        from src.commands import general

        self.general = general
        self.bot = mock.Mock(latency=0.05)
        self.cog = general.GeneralCommand(self.bot)
        self.interaction = make_interaction(user_id=2)

    async def test_ping_shows_the_latency(self):
        await self.cog.ping.callback(self.cog, self.interaction)
        self.interaction.response.send_message.assert_awaited_once_with(
            "Pong! 50.00 ms", ephemeral=True
        )

    def test_setup_adds_the_cog(self):
        self.general.setup(self.bot)
        cog = self.bot.add_cog.call_args.args[0]
        self.assertIsInstance(cog, self.general.GeneralCommand)
