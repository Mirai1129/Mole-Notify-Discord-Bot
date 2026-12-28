from unittest import mock

from nextcord.ext import commands

from src.main import main
from tests.base import BotTestCase


class TestStartup(BotTestCase):
    def start(self):
        with mock.patch.object(commands.Bot, "run", autospec=True) as run:
            main()
        return run.call_args.args

    def test_bot_starts_with_every_extension(self):
        bot, token = self.start()
        self.assertEqual(token, "prod-token")
        self.assertEqual(
            sorted(bot.extensions),
            [
                "src.commands.admin.extensions",
                "src.commands.general",
                "src.commands.mole_talk",
                "src.events.event",
            ],
        )

    def test_beta_starts_with_the_beta_token(self):
        self.configure(env="ENV_MODE=beta\nDISCORD_BOT_TOKEN_BETA=beta-token")
        self.assertEqual(self.start()[1], "beta-token")
