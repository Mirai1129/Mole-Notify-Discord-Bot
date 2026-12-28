from datetime import UTC, datetime
from unittest import mock

import nextcord

from src.events.event import Event, setup
from tests.base import PROD, BotTestCase


def voice(name=None):
    return mock.Mock(channel=name and mock.Mock(mention=f"#{name}"))


class TestVoiceEvents(BotTestCase):
    def setUp(self):
        super().setUp()
        self.channel = mock.MagicMock(spec=nextcord.TextChannel)
        self.channel.guild.id = 111
        self.bot = mock.Mock()
        self.bot.get_channel.return_value = self.channel

    async def send(self, before, after, guild_id=111):
        member = mock.Mock(display_name="Mole")
        member.display_avatar.url = "https://example.com/mole.png"
        member.guild.id = guild_id
        await Event(self.bot).on_voice_state_update(member, before, after)

    async def test_join_leave_and_move(self):
        cases = [
            (voice(), voice("a"), "進入 #a", nextcord.Color.green()),
            (voice("a"), voice(), "離開 #a", nextcord.Color.red()),
            (voice("a"), voice("b"), "#a → #b", nextcord.Color.blue()),
        ]
        for before, after, description, color in cases:
            with self.subTest(description):
                await self.send(before, after)
                embed = self.channel.send.await_args.kwargs["embed"]
                self.assertEqual(embed.description, description)
                self.assertEqual(embed.color, color)
                self.assertEqual(embed.author.name, "Mole")
        self.bot.get_channel.assert_called_with(10)

    async def test_message_shows_the_avatar_and_the_time(self):
        start = datetime.now(UTC)
        await self.send(voice(), voice("a"))
        embed = self.channel.send.await_args.kwargs["embed"]
        self.assertEqual(embed.author.icon_url, "https://example.com/mole.png")
        self.assertTrue(start <= embed.timestamp <= datetime.now(UTC))

    async def test_mute_or_deafen_sends_nothing(self):
        same = voice("a")
        await self.send(same, same)
        self.channel.send.assert_not_called()

    async def test_other_servers_send_nothing(self):
        await self.send(voice(), voice("a"), guild_id=999)
        self.channel.send.assert_not_called()

    async def test_without_guild_ids_only_the_channels_server_is_reported(self):
        self.configure(PROD | {"guild_ids": []})
        await self.send(voice(), voice("a"), guild_id=999)
        self.channel.send.assert_not_called()
        await self.send(voice(), voice("a"))
        self.channel.send.assert_awaited_once()

    async def test_wrong_channel_id_logs_a_warning(self):
        for channel in (None, mock.MagicMock(spec=nextcord.VoiceChannel)):
            self.bot.get_channel.return_value = channel
            with self.assertLogs("mole_notify", "WARNING"):
                await self.send(voice(), voice("a"))

    async def test_discord_error_is_logged(self):
        self.channel.send.side_effect = nextcord.HTTPException(mock.Mock(), "boom")
        with self.assertLogs("mole_notify", "ERROR"):
            await self.send(voice(), voice("a"))

    def test_setup_adds_the_cog(self):
        setup(self.bot)
        self.assertIsInstance(self.bot.add_cog.call_args.args[0], Event)
