import unittest
from unittest import mock

from src.core.core import BotCogs


class TestBotCogs(unittest.TestCase):
    def test_bot_is_kept(self):
        bot = mock.Mock()
        self.assertIs(BotCogs(bot).bot, bot)
