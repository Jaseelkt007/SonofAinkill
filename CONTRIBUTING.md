# Contributing to Son of AinKill

Thank you for considering a contribution. All kinds of help are welcome — bug reports, feature suggestions, documentation improvements, and code.

## Reporting Bugs

Open a [GitHub Issue](https://github.com/Jaseelkt007/SonofAinkill/issues) and include:

- A clear description of the problem
- Steps to reproduce it
- What you expected to happen vs what actually happened
- Relevant log output or error messages
- Python version and OS

## Suggesting Features

Open an issue with the `enhancement` label. Describe the feature, why it would be useful, and any implementation ideas you have. Check open issues first to avoid duplicates.

## Submitting a Pull Request

1. Fork the repository and create a branch from `main`:
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. Make your changes. Keep commits focused — one logical change per commit.

3. Test your changes by running the bot locally before submitting.

4. Open a pull request against `main` with:
   - A clear title and description of what changed and why
   - Reference to any related issue (e.g. `Closes #42`)

## Development Setup

```bash
git clone https://github.com/Jaseelkt007/SonofAinkill.git
cd SonofAinkill
pip install -r requirements.txt
cp .env.example .env
# Fill in your API keys in .env
python main.py
```

For local testing without PostgreSQL, switch to the SQLite backend — see the README for instructions.

## Code Guidelines

- Follow the existing code style (no strict linter enforced, just keep it consistent)
- Keep changes focused — don't refactor unrelated code in the same PR
- All bot configuration should go through `bot_config.py`, not hardcoded in `main.py`
- Secrets and credentials must never be committed — use `.env` only

## Areas Open for Contribution

- Additional rank tiers or XP mechanics
- New bot commands
- Improved search routing or query classification
- Additional LLM provider support
- Better profile card designs
- Bug fixes and performance improvements
- Memory update for bot

## License

By contributing, you agree that your contributions will be licensed under the [Apache License 2.0](LICENSE).
