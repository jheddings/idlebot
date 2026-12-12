"""Application configuration data for idlebot."""

import logging
import logging.config
import os
import os.path
import re

import yaml
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

# `$$` is an escaped `$`; `${NAME}` is a reference to the environment variable NAME
ENV_REF_PATTERN = re.compile(r"\$\$|\$\{([A-Za-z_][A-Za-z0-9_]*)\}")


class ConfigError(ValueError):
    """Raised when the configuration cannot be loaded."""


def expand_env_refs(value):
    """Replace `${NAME}` references in string values with environment variables.

    Dicts and lists are walked recursively; only values are expanded, never keys.
    `$$` produces a literal `$`, and values without references are returned as they
    are. A reference to a variable that is not set raises ConfigError naming it.
    Substituted text is not expanded again.
    """

    if isinstance(value, dict):
        return {key: expand_env_refs(item) for key, item in value.items()}

    if isinstance(value, list):
        return [expand_env_refs(item) for item in value]

    if not isinstance(value, str):
        return value

    def _replace(match):
        name = match.group(1)

        if name is None:
            return "$"

        if name not in os.environ:
            raise ConfigError(f"config references environment variable that is not set: {name}")

        return os.environ[name]

    return ENV_REF_PATTERN.sub(_replace, value)


class PlayerConfig(BaseModel):
    name: str
    password: str | None = None
    class_: str = Field(alias="class", default="Bot")


class IRCConfig(BaseModel):
    nickname: str
    fullname: str

    server: str = "moo.slashnet.org"
    port: int = 6667
    passwd: str | None = None


class IdleRPGConfig(BaseModel):
    game_channel: str = "#G7"
    game_bot: str = "bot"


class AppConfig(BaseModel):
    """Application configuration for IdleBot."""

    irc: IRCConfig
    idlerpg: IdleRPGConfig
    player: PlayerConfig
    metrics: int | None = None
    logging: dict | None = None

    @classmethod
    def load(cls, config_file):
        if not os.path.exists(config_file):
            raise FileNotFoundError(f"config file does not exist: {config_file}")

        with open(config_file) as fp:
            data = yaml.load(fp, Loader=yaml.SafeLoader)

        conf = AppConfig.model_validate(expand_env_refs(data))

        logger = cls._configure_logging(conf)
        logger.info("loaded AppConfig from: %s", config_file)

        return conf

    @classmethod
    def _configure_logging(cls, conf):
        if conf.logging is None:
            logging.basicConfig(level=logging.WARNING)
        else:
            logging.config.dictConfig(conf.logging)

        return logging.getLogger()
