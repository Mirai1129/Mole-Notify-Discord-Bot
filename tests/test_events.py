from __future__ import annotations

import sys
import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import nextcord

from src.core.config import Settings
from src.events.event import Event, _build_voice_embed

_SETTINGS = Settings(
    mode="prod",
    token_env_var="DISCORD_BOT_TOKEN",
    admin_ids=frozenset({111111}),
    guild_ids=(111111,),
    voice_event_channel_id=111111,
    discord_bot_token="dummy",
)


def _member(guild_id=111111):
    return SimpleNamespace(
        display_name="Mole",
        display_avatar=None,
        guild=SimpleNamespace(id=guild_id),
    )


def _channel(name):
    return SimpleNamespace(mention=f"#{name}")


def _state(channel):
    return SimpleNamespace(channel=channel)


class TestBuildVoiceEmbed(unittest.TestCase):
    def test_join_produces_green_embed(self):
        embed = _build_voice_embed(_member(), _state(None), _state(_channel("lobby")))
        self.assertIsNotNone(embed)
        self.assertEqual(embed.description, "進入 #lobby")
        self.assertEqual(embed.color, nextcord.Color.green())
        self.assertEqual(embed.author.name, "Mole")

    def test_leave_produces_red_embed(self):
        embed = _build_voice_embed(_member(), _state(_channel("lobby")), _state(None))
        self.assertIsNotNone(embed)
        self.assertEqual(embed.description, "離開 #lobby")
        self.assertEqual(embed.color, nextcord.Color.red())

    def test_move_produces_blue_embed(self):
        embed = _build_voice_embed(
            _member(), _state(_channel("lobby")), _state(_channel("games"))
        )
        self.assertIsNotNone(embed)
        self.assertEqual(embed.description, "#lobby → #games")
        self.assertEqual(embed.color, nextcord.Color.blue())

    def test_no_change_returns_none(self):
        channel = _channel("lobby")
        embed = _build_voice_embed(_member(), _state(channel), _state(channel))
        self.assertIsNone(embed)

    def test_both_channels_none_returns_none(self):
        self.assertIsNone(_build_voice_embed(_member(), _state(None), _state(None)))

    def test_embed_has_utc_timestamp(self):
        embed = _build_voice_embed(_member(), _state(None), _state(_channel("lobby")))
        self.assertIsNotNone(embed.timestamp)


class TestOnVoiceStateUpdate(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        super().setUp()
        self.bot = mock.MagicMock()
        self.cog = Event(self.bot)
        self._patcher = mock.patch(
            "src.events.event.load_settings", return_value=_SETTINGS
        )
        self._patcher.start()
        self.addCleanup(self._patcher.stop)

    def _text_channel(self):
        channel = mock.MagicMock(spec=nextcord.TextChannel)
        channel.send = mock.AsyncMock()
        channel.guild.id = 111111
        return channel

    async def test_join_sends_embed_to_text_channel(self):
        channel = self._text_channel()
        self.bot.get_channel.return_value = channel
        await self.cog.on_voice_state_update(
            _member(), _state(None), _state(_channel("lobby"))
        )
        self.bot.get_channel.assert_called_once_with(111111)
        channel.send.assert_awaited_once()
        _, kwargs = channel.send.await_args
        self.assertEqual(kwargs["embed"].description, "進入 #lobby")

    async def test_no_change_sends_nothing(self):
        channel = self._text_channel()
        self.bot.get_channel.return_value = channel
        shared = _channel("lobby")
        await self.cog.on_voice_state_update(_member(), _state(shared), _state(shared))
        channel.send.assert_not_called()

    async def test_missing_channel_sends_nothing(self):
        self.bot.get_channel.return_value = None
        with self.assertLogs("src.events.event", level="WARNING"):
            await self.cog.on_voice_state_update(
                _member(), _state(None), _state(_channel("lobby"))
            )

    async def test_non_text_channel_sends_nothing(self):
        self.bot.get_channel.return_value = mock.MagicMock(spec=nextcord.VoiceChannel)
        with self.assertLogs("src.events.event", level="WARNING"):
            await self.cog.on_voice_state_update(
                _member(), _state(None), _state(_channel("lobby"))
            )

    async def test_other_guild_sends_nothing(self):
        channel = self._text_channel()
        self.bot.get_channel.return_value = channel
        await self.cog.on_voice_state_update(
            _member(guild_id=999999), _state(None), _state(_channel("lobby"))
        )
        channel.send.assert_not_called()

    async def test_no_configured_guilds_only_reports_channel_guild(self):
        channel = self._text_channel()
        self.bot.get_channel.return_value = channel
        settings = replace(_SETTINGS, guild_ids=())
        with mock.patch("src.events.event.load_settings", return_value=settings):
            await self.cog.on_voice_state_update(
                _member(guild_id=999999), _state(None), _state(_channel("lobby"))
            )
            channel.send.assert_not_called()
            await self.cog.on_voice_state_update(
                _member(), _state(None), _state(_channel("lobby"))
            )
            channel.send.assert_awaited_once()

    async def test_send_failure_is_swallowed(self):
        channel = self._text_channel()
        response = mock.Mock(status=500, reason="error")
        channel.send.side_effect = nextcord.HTTPException(response, "boom")
        self.bot.get_channel.return_value = channel
        await self.cog.on_voice_state_update(
            _member(), _state(None), _state(_channel("lobby"))
        )
        channel.send.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
