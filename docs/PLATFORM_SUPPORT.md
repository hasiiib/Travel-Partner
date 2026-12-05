# Cross-platform support policy

## Supported hosts

The same Linux containers are used on every supported host.

| Host OS | Required runtime | Launch command |
|---|---|---|
| Windows 10/11 (64-bit) | Docker Desktop; WSL 2 backend recommended | docker compose up --build |
| macOS (Apple Silicon or Intel) | Docker Desktop for the matching CPU architecture | docker compose up --build |
| Linux (64-bit) | Docker Engine and Docker Compose v2 plugin | docker compose up --build |
| GitHub Codespaces | Codespaces dev-container support | Create a Codespace on the development branch |

A downloaded copy does not require a separately installed Python interpreter or MySQL server. Docker remains a prerequisite. Codespaces uses hosted compute and account-specific usage limits or billing may apply.

## Portability rules

- Use the same Python and MySQL versions inside containers on all host operating systems.
- Use Docker Compose v2 syntax, not the legacy docker-compose command.
- Use pathlib for Python filesystem paths; do not hard-code host paths.
- Read configuration from environment variables, not shell-specific activation scripts.
- Keep text files UTF-8 and normalize line endings with .gitattributes.
- Avoid case-only filename differences.
- Quote paths containing spaces in documented commands.
- Test database initialization against an empty volume.
- Never commit .env files, credentials, database files, caches or OS metadata.
- Keep dependency versions within declared compatibility ranges and test Python on Windows and Linux CI.

## Validation policy

GitHub Actions will test the Python application on Windows and Linux and initialize the schema/seed data against the declared MySQL version. The app and database use the same container image/configuration on macOS. Automated CI is not a substitute for manual testing on every Docker Desktop release; those checks must be reported separately.

## Host prerequisites and limitations

- Windows needs virtualization enabled and Docker Desktop/WSL 2 configured.
- macOS needs Docker Desktop for its CPU architecture.
- Linux users need permission to access Docker.
- Host ports 5000 and 3306 must be available unless changed in .env.
- First launch needs internet access to pull images and packages.
- Docker Desktop licensing and Codespaces billing are controlled by their providers; this project does not guarantee free usage.
