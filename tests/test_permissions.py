from __future__ import annotations

import inspect
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import nextcord

import src.core.config as config_module
from src.core.config import load_settings
from src.core.permissions import (
    deny_if_not_admin,
    get_admin_ids,
    is_admin,
    is_user,
    require_admin,
)

_ENV_KEYS = (
    "ENV_MODE",
    "MODE",
    "DISCORD_BOT_TOKEN",
    "DISCORD_BOT_TOKEN_BETA",
    "DISCORD_BOT_TOKEN_PROD",
)


def _make_interaction(user_id, response_done=False):
    interaction = mock.MagicMock(spec=nextcord.Interaction)
    interaction.user.id = user_id
    interaction.response.is_done.return_value = response_done
    interaction.response.send_message = mock.AsyncMock()
    interaction.followup.send = mock.AsyncMock()
    return interaction


class _DummyCog:
    @require_admin
    async def do_thing(self, interaction, value: str = "x"):
        return f"done:{value}"


class TestPermissions(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        super().setUp()
        self._saved_env = {
            key: os.environ[key] for key in _ENV_KEYS if key in os.environ
        }
        for key in _ENV_KEYS:
            os.environ.pop(key, None)
        self._tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tempdir.cleanup)
        config_path = Path(self._tempdir.name) / "config.yaml"
        env_path = Path(self._tempdir.name) / ".env"
        import yaml

        with config_path.open("w", encoding="utf-8") as handle:
            yaml.safe_dump(
                {
                    "prod": {
                        "guild_ids": [111111],
                        "admin_ids": [111111],
                        "channels": {"voice_event_channel_id": 111111},
                    },
                    "beta": {
                        "guild_ids": [222222],
                        "admin_ids": [222222],
                        "channels": {"voice_event_channel_id": 222222},
                    },
                },
                handle,
                sort_keys=False,
            )
        env_path.write_text("DISCORD_BOT_TOKEN=dummy\n", encoding="utf-8")
        self._patcher = mock.patch.multiple(
            config_module,
            _DEFAULT_CONFIG_PATH=config_path,
            _DEFAULT_ENV_PATH=env_path,
        )
        self._patcher.start()
        self.addCleanup(self._patcher.stop)
        load_settings.cache_clear()
        self.addCleanup(load_settings.cache_clear)

    def tearDown(self):
        for key in _ENV_KEYS:
            os.environ.pop(key, None)
        os.environ.update(self._saved_env)
        super().tearDown()

    def test_is_admin_true_for_listed_id(self):
        self.assertTrue(is_admin(111111))

    def test_is_admin_false_for_unlisted_id(self):
        self.assertFalse(is_admin(222222))

    def test_is_user_true_for_any_id(self):
        self.assertTrue(is_user(111111))
        self.assertTrue(is_user(222222))
        self.assertTrue(is_user(999999))

    def test_get_admin_ids_returns_frozenset(self):
        self.assertEqual(get_admin_ids(), frozenset({111111}))

    async def test_deny_if_not_admin_admin_returns_false_without_reply(self):
        interaction = _make_interaction(111111)
        self.assertFalse(await deny_if_not_admin(interaction))
        interaction.response.send_message.assert_not_called()
        interaction.followup.send.assert_not_called()

    async def test_deny_if_not_admin_non_admin_returns_true_and_sends_ephemeral_denial(
        self,
    ):
        interaction = _make_interaction(222222)
        self.assertTrue(await deny_if_not_admin(interaction))
        interaction.response.send_message.assert_awaited_once()
        _, kwargs = interaction.response.send_message.await_args
        self.assertTrue(kwargs["ephemeral"])
        sent = interaction.response.send_message.await_args.args[0]
        self.assertIn("not allowed", sent)

    async def test_deny_if_not_admin_uses_followup_when_response_done(self):
        interaction = _make_interaction(222222, response_done=True)
        self.assertTrue(await deny_if_not_admin(interaction))
        interaction.response.send_message.assert_not_called()
        interaction.followup.send.assert_awaited_once()
        _, kwargs = interaction.followup.send.await_args
        self.assertTrue(kwargs["ephemeral"])

    async def test_deny_if_not_admin_ignores_http_error_on_send(self):
        interaction = _make_interaction(222222)
        response = mock.Mock(status=500, reason="error")
        interaction.response.send_message.side_effect = nextcord.HTTPException(
            response, "boom"
        )
        self.assertTrue(await deny_if_not_admin(interaction))

    async def test_require_admin_passes_admin_through(self):
        cog = _DummyCog()
        interaction = _make_interaction(111111)
        result = await cog.do_thing(interaction, "y")
        self.assertEqual(result, "done:y")
        interaction.response.send_message.assert_not_called()

    async def test_require_admin_blocks_non_admin(self):
        cog = _DummyCog()
        interaction = _make_interaction(222222)
        result = await cog.do_thing(interaction, "y")
        self.assertIsNone(result)
        interaction.response.send_message.assert_awaited_once()

    def test_require_admin_preserves_signature(self):
        original = inspect.signature(_DummyCog.do_thing.__wrapped__)
        actual = inspect.signature(_DummyCog().do_thing)
        self.assertEqual(list(actual.parameters), ["interaction", "value"])
        self.assertEqual(actual.parameters["value"].default, "x")
        self.assertEqual(list(original.parameters)[1:], list(actual.parameters))

    async def test_require_admin_raises_type_error_without_interaction(self):
        cog = _DummyCog()
        with self.assertRaises(TypeError):
            await cog.do_thing("not-an-interaction")


if __name__ == "__main__":
    unittest.main()
