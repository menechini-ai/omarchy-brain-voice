# Contributing

Small, focused improvements are welcome. Describe the user-visible problem and
check for an existing issue before starting a large feature. The project targets
Omarchy on Linux; the supported Python baseline is 3.11.

Automated contributors must also follow [AGENTS.md](AGENTS.md), which covers
public-data hygiene, maintenance standards, and safe publishing.

## Set up

```sh
git clone https://github.com/menechini-ai/omarchy-brain-voice.git
cd omarchy-brain-voice
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
git config core.hooksPath .githooks
```

Install ShellCheck to lint the shell scripts, including `install.sh` and `uninstall.sh`: `sudo pacman -S shellcheck`
on Omarchy/Arch (CI pins 0.12.0).

Use the GitHub noreply email shown in your account's email settings for this
repository's `git config user.email`. Commit and push hooks check staged content,
commit identities, and complete pushed ancestry. Do not bypass a privacy failure.

The editable Python install provides `omarchy-brain-voice`; it does
not install desktop bindings, widgets, or a user service. Use `./install.sh` for that
integration. Unit tests do not require an API key or a running Omarchy desktop.

## Branches and pull requests (gitflow)

| Branch | Purpose |
|---|---|
| `main` | Published, releasable code. Changes arrive only by pull request from `develop` (or `release/*`, `hotfix/*`). |
| `develop` | Integration branch. Every feature is merged here first. |
| `feature/<topic>` | One change, branched from `develop`. Use English kebab-case names, for example `feature/session-dock`. `fix/<topic>` is the same for bug fixes. |

Never push directly to `develop` or `main`. Branch from `develop`, push the branch, open a pull
request into `develop`, and wait for CI (lint, tests, secret scan and privacy check) and for the
maintainer's approval. The maintainer merges; automated contributors do not merge or approve.
A release is a pull request from `develop` into `main`. Run gitleaks and
`python tools/check_public_files.py --history` before pushing.

### Versions and releases

Before a release, raise `__version__` in `src/omarchy_brain_voice/__init__.py`
in a small pull request into `develop`. The `Release` workflow then:

- fails the pull request into `main` if the tag for that version already exists;
- after the merge into `main`, creates the tag `vX.Y.Z` and a GitHub Release
  with generated notes;
- marks the release as **beta** (pre-release) while the version is below 1.0.0.
  From 1.0.0 on the mark disappears on its own.

## Validate a change

```sh
python -m unittest discover -s tests
python -m compileall -q src tests tools
shellcheck -x install.sh uninstall.sh share/install-paths.sh tools/bootstrap-claude-engine.sh .githooks/pre-commit .githooks/pre-push
bash -n install.sh uninstall.sh share/install-paths.sh
python tools/check_public_files.py --staged
python tools/check_quality.py --all
python -m build
```

`tools/check_quality.py` runs ruff (unused imports and variables), bandit (security,
medium and above), vulture (dead code) and pyright (types) through `uvx` with pinned
versions. Bandit and pyright compare against `tools/quality/*-baseline.json`, so existing
findings do not block a commit but new ones do. Run `python tools/check_quality.py
--update-baseline` only for an accepted false positive.

CI runs the full unit suite on Python 3.11 and 3.14, builds the distribution, and
checks publication history. Local test sockets must be permitted; a sandbox that
blocks them can prevent network and control-socket tests from running. Do not
weaken production security to make a test pass.

For documentation-only changes, check relative links and command syntax, compare
TOML examples with `src/omarchy_brain_voice/config.py`, and run `git diff --check` plus
the staged publication scan. Do not execute example actions or paid probes just
to check their syntax. Keep behavior tests for changes to executable code.

Keep tests that verify behavior, failure handling, and execution boundaries.
When removing a feature or development-only tool, remove its orphaned tests too.
Avoid tests that only repeat implementation details. Use synthetic data, fake
providers, and temporary directories; never commit a real desktop transcript or
credential as a fixture.

Optional integration checks run outside CI:

| Command | Scope |
| --- | --- |
| `python tools/check_tasks.py` | Temporary systemd workers and bubblewrap with a fake provider; no model API calls |

Read a check's help and requirements before running it. Keep generated evidence
under ignored `benchmarks/` or `docs/private/` and inspect it before sharing.

## Find the code

| Location | Responsibility |
| --- | --- |
| `src/omarchy_brain_voice/` | Voice engines, desktop tools, policy, and durable workers |
| `tests/` | Automated behavior and security regressions |
| `tools/` | Publication checks, opt-in integration checks, trace analysis |
| `share/`, `omarchy/`, `plugin/` | Desktop configuration, command wrappers, and widgets |
| `docs/` | User and contributor reference guides |

The package version lives in `src/omarchy_brain_voice/__init__.py`. `pyproject.toml`
reads it when building. Wheels contain the Python application; source archives
also contain the installer, integration files, guides, and tests.

## Send a pull request

Explain the problem, the resulting behavior, and how you verified it. Include
reproduction steps or a synthetic example when useful. Update the relevant guide
when a command, configuration option, or trust boundary changes. Keep unrelated
formatting and refactoring separate. Be respectful and discuss the code and its
behavior rather than the contributor.

Report vulnerabilities through [SECURITY.md](SECURITY.md), not a public issue or
pull request containing private data. See the [MIT License](LICENSE) for project
licensing.
