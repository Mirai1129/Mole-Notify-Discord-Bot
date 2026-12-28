from unittest import mock

from src.utils import extensions
from tests.base import BotTestCase


class TestWalkExtensions(BotTestCase):
    def test_public_files_in_commands_and_events_are_listed(self):
        for name in (
            "commands/__init__.py",
            "commands/_helper.py",
            "commands/general.py",
            "commands/notes.txt",
            "commands/admin/tools.py",
            "events/voice.py",
            "core/config.py",
        ):
            path = self.folder / "src" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()

        with mock.patch.object(extensions, "ROOT", self.folder):
            self.assertEqual(
                extensions.walk_extensions(),
                [
                    "src.commands.admin.tools",
                    "src.commands.general",
                    "src.events.voice",
                ],
            )
