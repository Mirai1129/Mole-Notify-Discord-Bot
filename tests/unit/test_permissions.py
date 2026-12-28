from src.core.permissions import require_admin
from tests.base import BotTestCase, make_interaction


class Commands:
    @require_admin
    async def secret(self, interaction, value):
        return value


class TestRequireAdmin(BotTestCase):
    async def test_admin_can_run_the_command(self):
        interaction = make_interaction(user_id=1)
        self.assertEqual(await Commands().secret(interaction, "ok"), "ok")
        interaction.response.send_message.assert_not_called()

    async def test_other_users_are_refused(self):
        interaction = make_interaction(user_id=2)
        with self.assertLogs("mole_notify", "WARNING"):
            self.assertIsNone(await Commands().secret(interaction, "ok"))
        interaction.response.send_message.assert_awaited_once_with(
            "❌ You're not allowed to use this command.", ephemeral=True
        )
