# Security notes

## Threat model

The command reads the README it is given and the source files that README names, and `sync` writes
the README. It opens no network connection and runs no code from those files. The main risks are:

- **Paths in the README**: a snippet block can name any file relative to the README, including
  `../`, and `sync` copies a marked region of it into the README. Only marked regions are copied,
  but do not run `sync` on a README that you do not trust. Absolute paths are rejected.

- **Supply chain**: a compromised dependency or CI action. Mitigation: no runtime dependencies,
  Dependabot weekly updates, actions pinned to major versions, minimal workflow permissions.
- **Leaked secrets**: tokens committed by mistake. Mitigation: `gitleaks` runs in the local gates
  and in CI; `.env` files are git-ignored.
- **Insecure code**: shell injection, weak hashes, unsafe deserialization. Mitigation: Ruff's
  `S` rules in lint and a `security` gate (Bandit, high severity fails, `# nosec` ignored); fix the
  code instead of silencing it.
- **Malformed input**: an unclosed block or region, an unknown attribute or text that is not UTF-8
  stops the command with an error and leaves the README untouched. File sizes are not limited.

## Publishing

The package is not published to any registry. It is installed from this repository.

To report a vulnerability, see [SECURITY.md](../SECURITY.md).
