from tests.integration.fake_discord import FakeDiscordTestCase

ADMIN = "src.commands.admin.extensions"
GENERAL = "src.commands.general"
ALL_COMMANDS = {"extensions", "mole_talk", "ping"}


class TestCommands(FakeDiscordTestCase):
    async def asyncSetUp(self):
        await self.start_bot()

    async def manage(self, subcommand, extension=None, user_id=1):
        return await self.use_command("extensions", subcommand, extension, user_id)

    async def test_commands_are_registered_on_discord(self):
        self.assertEqual(set(self.commands), ALL_COMMANDS)

    async def test_only_the_admin_command_is_hidden_from_members(self):
        administrator = "8"
        self.assertEqual(
            self.commands["extensions"]["default_member_permissions"], administrator
        )
        self.assertNotIn("default_member_permissions", self.commands["ping"])

    async def test_everyone_can_use_the_user_commands(self):
        self.assertIn("Pong!", await self.use_command("ping"))
        self.assertEqual(await self.use_command("mole_talk"), "對不起，不行")

    async def test_unloading_and_loading_updates_discord(self):
        self.assertIn("✅", await self.manage("unload", GENERAL))
        self.assertEqual(set(self.commands), ALL_COMMANDS - {"ping"})
        self.assertIn(f"🔴 `{GENERAL}`", await self.manage("list"))

        self.assertIn("✅", await self.manage("load", GENERAL))
        self.assertEqual(set(self.commands), ALL_COMMANDS)
        self.assertIn("Pong!", await self.use_command("ping"))

    async def test_commands_still_work_after_a_reload(self):
        for extension in (GENERAL, ADMIN):
            self.assertIn("✅", await self.manage("reload", extension))
        self.assertIn("Pong!", await self.use_command("ping"))
        self.assertIn(f"🟢 `{ADMIN}`", await self.manage("list"))

    async def test_server_administrators_are_not_bot_admins(self):
        # Every fake member has Discord's administrator permission.
        for subcommand, extension in (
            ("load", GENERAL),
            ("unload", GENERAL),
            ("reload", GENERAL),
            ("list", None),
        ):
            with self.subTest(subcommand):
                reply = await self.manage(subcommand, extension, user_id=2)
                self.assertIn("not allowed", reply)
        self.assertIn(GENERAL, self.bot.extensions)

    async def test_manager_stays_loaded(self):
        self.assertIn("can't unload itself", await self.manage("unload", ADMIN))
        self.assertIn(ADMIN, self.bot.extensions)
