from unittest import mock

from tests.base import BotTestCase, make_interaction


class TestMoleTalkCommand(BotTestCase):
    def setUp(self):
        super().setUp()
        from src.commands import mole_talk

        self.mole_talk = mole_talk
        self.bot = mock.Mock()

    async def test_mole_talk(self):
        cog = self.mole_talk.MoleTalkCommand(self.bot)
        interaction = make_interaction(user_id=2)
        await cog.mole_talk.callback(cog, interaction)
        interaction.response.send_message.assert_awaited_once_with("對不起，不行")

    def test_setup_adds_the_cog(self):
        self.mole_talk.setup(self.bot)
        cog = self.bot.add_cog.call_args.args[0]
        self.assertIsInstance(cog, self.mole_talk.MoleTalkCommand)
