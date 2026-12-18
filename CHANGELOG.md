# Changelog

## [2.0.0] - 2026-12-17

### Changed

- Config UI: Setup/Help tabs, status row, password field, loading/disabled states (`module-padding`)
- Never expose the Free Mobile API key to the UI; leave blank on save to keep the stored key
- User id must be 8 digits (stricter validation); strip whitespace on save
- Shared SMS delivery path for `send_sms` / `on_render`; API timeout 5s
- Add black/isort pre-commit hooks, `.codacy.yml`, `pyproject.toml`, leaner `.gitignore`
- Point Free Mobile help links to HTTPS

### Fixed

- Config note image used a missing `freemobile.png` filename (now `freemobilesms.png`)
- Debug logs no longer include the API key in the request URL
- Unit tests: install `responses` via `tests/requirements.txt` (CI still runs cleepcli 1.50.24)

## [1.1.0] - 2025-01-31

### Changed

- Update code after core changes
- Migrate frontend to Cleep components
- Add unit tests

## [1.0.0] - 2020-12-13

- First release
