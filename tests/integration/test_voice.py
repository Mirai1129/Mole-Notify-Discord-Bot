import asyncio
from unittest import mock

import nextcord

from tests.integration.fake_discord import GUILD_ID, FakeDiscordTestCase, member

TEXT, LOBBY, GAMES = "10", "11", "12"


class TestVoiceMessages(FakeDiscordTestCase):
    async def asyncSetUp(self):
        await self.start_bot()
        for guild_id in (GUILD_ID, 999):
            self.state._add_guild_from_data(
                {
                    "id": str(guild_id),
                    "name": "Server",
                    "channels": self.channels() if guild_id == GUILD_ID else [],
                }
            )
        patch = mock.patch.object(nextcord.TextChannel, "send", mock.AsyncMock())
        self.send = patch.start()
        self.addCleanup(patch.stop)

    def channels(self):
        return [
            {"id": TEXT, "type": 0, "name": "log", "position": 0},
            {"id": LOBBY, "type": 2, "name": "lobby", "position": 1}
            | {"bitrate": 64000, "user_limit": 0},
            {"id": GAMES, "type": 2, "name": "games", "position": 2}
            | {"bitrate": 64000, "user_limit": 0},
        ]

    async def move_to(self, channel_id, guild_id=GUILD_ID, muted=False):
        """Report a member's new voice state to the bot like Discord does."""
        self.state.parse_voice_state_update(
            {
                "guild_id": str(guild_id),
                "channel_id": channel_id,
                "user_id": "2",
                "session_id": "session",
                "member": member(user_id=2),
                "deaf": False,
                "mute": False,
                "self_deaf": False,
                "self_mute": muted,
                "self_video": False,
                "suppress": False,
                "request_to_speak_timestamp": None,
            }
        )
        await asyncio.sleep(0)

    async def test_join_mute_move_and_leave(self):
        await self.move_to(LOBBY)
        await self.move_to(LOBBY, muted=True)
        await self.move_to(GAMES)
        await self.move_to(None)
        messages = [
            call.kwargs["embed"].description for call in self.send.await_args_list
        ]
        self.assertEqual(messages, ["進入 <#11>", "<#11> → <#12>", "離開 <#12>"])

    async def test_other_servers_are_not_reported(self):
        await self.move_to(LOBBY, guild_id=999)
        await self.move_to(None, guild_id=999)
        self.send.assert_not_called()
