from unittest import mock

import nextcord

from src import main
from tests.base import BotTestCase


class TestMain(BotTestCase):
    def test_only_needed_intents_are_requested(self):
        self.assertEqual(
            main.create_bot().intents, nextcord.Intents(guilds=True, voice_states=True)
        )

    def test_missing_token_stops_the_bot(self):
        self.configure(env="")
        with self.assertRaises(SystemExit):
            main.main()

    def test_bot_runs_with_the_token(self):
        with mock.patch.object(main, "create_bot") as create_bot:
            main.main()
        create_bot.return_value.run.assert_called_once_with("prod-token")
