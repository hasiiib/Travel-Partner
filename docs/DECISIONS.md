
### D-013 — One container runtime across host operating systems
- **Date:** 2026-12-06
- **Status:** Accepted
- **Decision:** Use the same Docker Compose services and containerized Python/MySQL versions on Windows, macOS and Linux. Codespaces uses the same Compose definition.
- **Reason:** Avoid OS-specific dependency drift and late-stage environment failures.
- **Implication:** Provide configurable host ports, UTF-8/LF repository rules, portable paths and cross-platform CI. Docker is a prerequisite for downloaded-copy execution.
- **Verification:** CI matrix and manual host checks are tracked separately; never claim a physical OS test from CI alone.
