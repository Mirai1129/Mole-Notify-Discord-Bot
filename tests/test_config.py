from src.core.config import load_settings
from tests.base import PROD, BotTestCase


class TestLoadSettings(BotTestCase):
    def test_prod_is_the_default_mode(self):
        settings = load_settings()
        self.assertEqual(settings.mode, "prod")
        self.assertEqual(settings.admin_ids, [1])
        self.assertEqual(settings.guild_ids, [111])
        self.assertEqual(settings.voice_event_channel_id, 10)
        self.assertEqual(settings.token, "prod-token")

    def test_beta_uses_its_own_section_and_token(self):
        self.configure(env="ENV_MODE= BETA \nDISCORD_BOT_TOKEN_BETA=beta-token")
        settings = load_settings()
        self.assertEqual(settings.mode, "beta")
        self.assertEqual(settings.admin_ids, [2])
        self.assertEqual(settings.token, "beta-token")

    def test_beta_never_uses_the_shared_token(self):
        self.configure(env="ENV_MODE=beta\nDISCORD_BOT_TOKEN=prod-token")
        self.assertEqual(load_settings().token, "")

    def test_prod_token_wins_over_the_shared_token(self):
        self.configure(env="DISCORD_BOT_TOKEN=shared\nDISCORD_BOT_TOKEN_PROD=own")
        self.assertEqual(load_settings().token, "own")

    def test_config_without_sections_still_works(self):
        self.configure(PROD)
        self.assertEqual(load_settings().guild_ids, [111])

    def test_settings_are_read_once(self):
        self.assertIs(load_settings(), load_settings())

    def test_token_is_hidden_when_printed(self):
        self.assertNotIn("prod-token", repr(load_settings()))

    def test_unknown_mode_is_rejected(self):
        self.configure(env="ENV_MODE=staging")
        with self.assertRaises(ValueError):
            load_settings()

    def test_bad_values_are_rejected(self):
        bad_configs = {
            "missing section": {"beta": PROD},
            "ids not a list": PROD | {"admin_ids": 1},
            "text id": PROD | {"admin_ids": ["1"]},
            "zero id": PROD | {"guild_ids": [0]},
            "bool id": PROD | {"admin_ids": [True]},
            "no channels": PROD | {"channels": None},
            "no channel id": PROD | {"channels": {}},
        }
        for name, data in bad_configs.items():
            with self.subTest(name):
                self.configure(data)
                with self.assertRaises(ValueError):
                    load_settings()
