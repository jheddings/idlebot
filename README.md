# idlebot #

A simple IRC bot for playing IdleRPG.

## Configuration

idlebot reads a YAML config file; see `etc/example_config.yaml` for every option.

Any string value in the config can refer to an environment variable as `${NAME}`.
idlebot substitutes it when it loads the file, so secrets such as the player's
password can come from the environment instead of being written into the file:

```yaml
player:
  name: "${IDLERPG_USERNAME}"
  password: "${IDLERPG_PASSWORD}"
  class: Palindrome
```

- A reference to a variable that is not set stops idlebot at startup, with an
  error that names the variable. A variable that is set to an empty string is
  substituted as empty.
- `$$` is a literal `$`, so `pa$$word` reads as `pa$word`.
- Only values are expanded, never keys, and substituted text is not expanded
  again. Values without `${` are used exactly as written.
