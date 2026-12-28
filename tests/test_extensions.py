import tempfile
from pathlib import Path
from unittest import mock

import nextcord

from src.main import create_bot
from src.utils import extensions
from tests.base import BotTestCase, make_interaction

ADMIN = "src.commands.admin.extensions"
GENERAL = "src.commands.general"
ALL = [ADMIN, GENERAL, "src.commands.mole_talk", "src.events.event"]


class TestExtensions(BotTestCase):
    def setUp(self):
        super().setUp()
        self.bot = create_bot()
        self.bot.sync_all_application_commands = mock.AsyncMock()
        self.cog = self.bot.get_cog("Extensions")

    async def run_command(self, name, *args, user_id=1):
        interaction = make_interaction(user_id)
        await getattr(self.cog, name).callback(self.cog, interaction, *args)
        reply = interaction.followup.send.await_args
        return (reply or interaction.response.send_message.await_args).args[0]

    def test_every_extension_is_found_and_loaded(self):
        self.assertEqual(extensions.walk_extensions(), ALL)
        self.assertEqual(sorted(self.bot.extensions), ALL)

    def test_new_files_are_found_and_private_ones_skipped(self):
        with tempfile.TemporaryDirectory() as folder:
            commands = Path(folder, "src", "commands")
            commands.mkdir(parents=True)
            for name in ("new.py", "_helper.py", "__init__.py"):
                (commands / name).touch()
            with mock.patch.object(extensions, "ROOT", Path(folder)):
                self.assertEqual(extensions.walk_extensions(), ["src.commands.new"])

    def test_broken_extension_is_logged_and_the_rest_still_load(self):
        names = ["src.commands.missing", GENERAL]
        with (
            mock.patch("src.main.walk_extensions", return_value=names),
            self.assertLogs("mole_notify", "ERROR"),
        ):
            self.assertEqual(list(create_bot().extensions), [GENERAL])

    async def test_unload_load_and_reload(self):
        self.assertIn("✅", await self.run_command("unload", GENERAL))
        self.assertNotIn(GENERAL, self.bot.extensions)
        self.assertIn("✅", await self.run_command("load", GENERAL))
        self.assertIn("✅", await self.run_command("reload", GENERAL))
        self.assertIn(GENERAL, self.bot.extensions)
        self.assertEqual(self.bot.sync_all_application_commands.await_count, 3)

    async def test_list_shows_what_is_loaded(self):
        self.bot.unload_extension(GENERAL)
        reply = await self.run_command("list_all")
        self.assertIn(f"🔴 `{GENERAL}`", reply)
        self.assertIn(f"🟢 `{ADMIN}`", reply)

    async def test_manager_cannot_unload_itself(self):
        self.assertIn("can't unload itself", await self.run_command("unload", ADMIN))
        self.assertIn(ADMIN, self.bot.extensions)

    async def test_other_modules_cannot_be_loaded(self):
        for name in ("os", "src.main", "../../etc/passwd"):
            self.assertIn("doesn't exist", await self.run_command("load", name))

    async def test_failures_are_logged_without_details_in_the_reply(self):
        with self.assertLogs("mole_notify", "ERROR"):
            self.assertIn("failed", await self.run_command("load", GENERAL))
        self.bot.sync_all_application_commands.side_effect = nextcord.HTTPException(
            mock.Mock(), "secret detail"
        )
        with self.assertLogs("mole_notify", "ERROR"):
            reply = await self.run_command("reload", GENERAL)
        self.assertNotIn("secret detail", reply)

    async def test_every_command_refuses_non_admins(self):
        for name, args in (
            ("load", [GENERAL]),
            ("unload", [GENERAL]),
            ("reload", [GENERAL]),
            ("list_all", []),
        ):
            reply = await self.run_command(name, *args, user_id=2)
            self.assertIn("not allowed", reply)
        self.assertEqual(sorted(self.bot.extensions), ALL)
