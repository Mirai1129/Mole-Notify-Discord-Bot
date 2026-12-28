from tests.integration.fake_discord import BOT_ID, GUILD_ID, FakeDiscordTestCase


class TestFakeDiscord(FakeDiscordTestCase):
    async def save(self, name):
        command = await self._save_command(BOT_ID, GUILD_ID, {"name": name})
        return command["id"]

    async def test_every_command_gets_its_own_id(self):
        self.assertNotEqual(await self.save("ping"), await self.save("kick"))

    async def test_updated_command_keeps_its_id(self):
        self.assertEqual(await self.save("ping"), await self.save("ping"))
