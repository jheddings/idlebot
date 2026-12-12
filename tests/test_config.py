"""Unit tests for environment variable references in the idlebot config."""

import os
import tempfile
import unittest
from unittest import mock

from idlebot.config import AppConfig, ConfigError, expand_env_refs

BASE_CONFIG = """
irc:
  nickname: tacocat
  fullname: Taco Cat
  port: 6667

idlerpg:
  game_channel: '#G7'

player:
  name: "${IDLERPG_USERNAME}"
  password: "${IDLERPG_PASSWORD}"
  class: Palindrome
"""


def env_without(*names, **values):
    """Return a copy of the environment with `names` removed and `values` set."""

    env = {key: val for key, val in os.environ.items() if key not in names}
    env.update(values)

    return env


class ExpandEnvRefsTest(unittest.TestCase):
    """Expanding ${NAME} references in loaded config data."""

    @mock.patch.dict(os.environ, {"IDLEBOT_TEST_VALUE": "secret"})
    def test_reference_resolves(self):
        self.assertEqual(expand_env_refs("${IDLEBOT_TEST_VALUE}"), "secret")

    @mock.patch.dict(os.environ, {"IDLEBOT_TEST_HOST": "irc.example.org"})
    def test_reference_inside_text(self):
        self.assertEqual(
            expand_env_refs("ircs://${IDLEBOT_TEST_HOST}:6697"), "ircs://irc.example.org:6697"
        )

    @mock.patch.dict(os.environ, env_without("IDLEBOT_TEST_MISSING"), clear=True)
    def test_unset_reference_names_the_variable(self):
        with self.assertRaisesRegex(ConfigError, "IDLEBOT_TEST_MISSING"):
            expand_env_refs({"player": {"password": "${IDLEBOT_TEST_MISSING}"}})

    @mock.patch.dict(os.environ, {"IDLEBOT_TEST_EMPTY": ""})
    def test_empty_value_is_allowed(self):
        self.assertEqual(expand_env_refs("${IDLEBOT_TEST_EMPTY}"), "")

    @mock.patch.dict(os.environ, {"IDLEBOT_TEST_VALUE": "secret"})
    def test_double_dollar_escapes(self):
        self.assertEqual(expand_env_refs("pa$$word"), "pa$word")
        self.assertEqual(expand_env_refs("$${IDLEBOT_TEST_VALUE}"), "${IDLEBOT_TEST_VALUE}")

    def test_value_without_references_is_unchanged(self):
        self.assertEqual(expand_env_refs("plain $text with a lone $"), "plain $text with a lone $")

    @mock.patch.dict(
        os.environ,
        env_without("IDLEBOT_TEST_INNER", IDLEBOT_TEST_OUTER="${IDLEBOT_TEST_INNER}"),
        clear=True,
    )
    def test_substituted_value_is_not_expanded_again(self):
        self.assertEqual(expand_env_refs("${IDLEBOT_TEST_OUTER}"), "${IDLEBOT_TEST_INNER}")

    @mock.patch.dict(os.environ, {"IDLEBOT_TEST_VALUE": "secret"})
    def test_nested_values_and_non_strings(self):
        data = {
            "irc": {"port": 6667, "passwd": None},
            "player": {"password": "${IDLEBOT_TEST_VALUE}"},
            "items": ["${IDLEBOT_TEST_VALUE}", 3, True],
        }

        self.assertEqual(
            expand_env_refs(data),
            {
                "irc": {"port": 6667, "passwd": None},
                "player": {"password": "secret"},
                "items": ["secret", 3, True],
            },
        )

    @mock.patch.dict(os.environ, {"IDLEBOT_TEST_VALUE": "secret"})
    def test_keys_are_not_expanded(self):
        data = {"${IDLEBOT_TEST_VALUE}": "x"}

        self.assertEqual(expand_env_refs(data), data)


class AppConfigLoadTest(unittest.TestCase):
    """References are expanded when a config file is loaded."""

    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.config_file = os.path.join(self.tmpdir.name, "idlebot.yaml")

        with open(self.config_file, "w") as fp:
            fp.write(BASE_CONFIG)

    def tearDown(self):
        self.tmpdir.cleanup()

    @mock.patch.dict(os.environ, {"IDLERPG_USERNAME": "tacocat", "IDLERPG_PASSWORD": "racecar"})
    def test_load_expands_player_credentials(self):
        conf = AppConfig.load(self.config_file)

        self.assertEqual(conf.player.name, "tacocat")
        self.assertEqual(conf.player.password, "racecar")
        self.assertEqual(conf.irc.port, 6667)

    @mock.patch.dict(
        os.environ, env_without("IDLERPG_PASSWORD", IDLERPG_USERNAME="tacocat"), clear=True
    )
    def test_load_fails_on_unset_reference(self):
        with self.assertRaisesRegex(ConfigError, "IDLERPG_PASSWORD"):
            AppConfig.load(self.config_file)
