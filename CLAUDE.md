# Repository purpose

`ha-pyroscope` is a Home Assistant custom integration, installed through HACS, that runs the
Pyroscope Python SDK (`pyroscope-io`) inside Home Assistant Core and sends continuous profiles to
a Pyroscope server or Grafana Cloud Profiles. [README.md](README.md) is the user documentation.

# Layout

| Path | Contents |
|---|---|
| `custom_components/pyroscope/__init__.py` | Starts the profiler on entry setup and stops it on unload |
| `custom_components/pyroscope/config_flow.py` | The setup form (URL, credentials, service name) and the options flow (sample rate, memory profiling) |
| `custom_components/pyroscope/strings.json` | UI strings. `translations/en.json` is an identical copy |
| `custom_components/pyroscope/manifest.json` | Integration manifest, including the pinned `pyroscope-io` version and the release version |
| `hacs.json` | HACS metadata, including the minimum Home Assistant version |
| `tests/` | `pytest-homeassistant` tests |
| `.github/workflows/` | `ci.yml` (ruff and pytest), `validate.yml` (hassfest and the HACS action), `pr-title.yml` (Conventional Commit titles), `release.yml` (release-please) |
| `release-please-config.json`, `.release-please-manifest.json` | release-please settings, and the last released version |
| `CHANGELOG.md` | Written by release-please. Don't edit it by hand |

# Design rules

- **The SDK is process-global.** `pyroscope.configure` profiles the whole Python process, and a
  second call would replace the first. The manifest sets `single_config_entry`, so keep it.
- **Call the SDK from the executor.** `configure` and `shutdown` start and join native threads
  and do network I/O, so they run through `hass.async_add_executor_job`, never on the event loop.
- **Options changes reload the entry.** The options flow subclasses `OptionsFlowWithReload`,
  which unloads (`shutdown`) and sets up (`configure`) again. The SDK supports this cycle in one
  process.
- **Don't send identifying tags.** Tags are visible to anyone who can read the profiles. Don't
  add `hass.config.location_name`, the external URL or anything else that can identify the home.
- **Keep `strings.json` and `translations/en.json` identical.** Custom integrations get no
  build step that generates translations, so `%key:...%` references don't resolve. Write literal
  strings in both.
- **Keep the manifest keys ordered** as hassfest expects: `domain`, `name`, then the rest
  alphabetically.

# Development

Use `uv` with Python 3.14, the version Home Assistant requires:

```sh
uv venv -p 3.14
uv pip install -r requirements_test.txt
uv run ruff check .
uv run ruff format --check .
uv run pytest
```

Tests patch `custom_components.pyroscope.pyroscope` through the `mock_pyroscope` fixture, so
they never start the real profiler. Run all four commands before you commit, because CI runs the
same ones.

To try a change on a real instance, copy `custom_components/pyroscope/` into the instance's
`/config/custom_components/` and restart Home Assistant.

# Dependencies

- `pyroscope-io` is pinned in both `manifest.json` and `requirements_test.txt`. Bump them
  together. Before you bump it, check that PyPI has `musllinux` wheels for the new version on
  the Python version current Home Assistant uses, because the Home Assistant container runs
  Alpine and cannot build the Rust extension.
- `pytest-homeassistant`, core's own test helpers, pins the matching Home Assistant release. Its
  `bluetooth` extra pins the Bluetooth library that its fixtures patch, so keep the extra. Renovate
  (`renovate.json`) opens pull requests for it, for `ruff`, for `pyroscope-io` in both files,
  for the uv and Python versions in `ci.yml` and for the GitHub Actions, which are pinned to
  commit SHAs. CI reads the `ruff` version from `requirements_test.txt`.

# Releases

HACS offers users the GitHub releases, and release-please makes them. Don't bump `version` in
`manifest.json` or push tags by hand.

1. A pull request titled `fix: …` or `feat: …` merges into `main`.
2. `release.yml` opens or updates the release pull request, which bumps `version` in
   `manifest.json` and `.release-please-manifest.json` and adds to `CHANGELOG.md`. It merges
   itself once its checks pass.
3. On that merge, `release.yml` tags `v<version>` and publishes the GitHub release.

Titles typed `chore`, `ci`, `docs`, `test`, `build` or `refactor` don't release. Renovate types
`pyroscope-io` updates `fix(deps)` and everything else `chore(deps)`.

# Git workflow

`main` is protected, so every change goes through a pull request, which is squash-merged with
its title as the commit message. Titles are Conventional Commits, `<type>(<area>): <lowercase
summary>`, for example `fix(config_flow): validate the url scheme` or `ci: pin ruff`. The type
decides whether the change is released (see Releases), and `pr-title.yml` rejects any other
form. Explain why in the pull request body when the change is not self-evident.

This repo is public. Before every commit, check the change for credentials, Pyroscope or Grafana
Cloud tokens, instance IDs, home addresses and public IP addresses. Test data uses
`profiles.example.com` and placeholder credentials such as `test-token`.
