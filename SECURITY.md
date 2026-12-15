# Security Policy

## Scope

This is a single-file user-space script that reads `/proc` and sysfs, shells
out to `gsettings` (fixed argv, no shell), and writes PNG files under
`~/.cache/deskclock/`. It runs under `systemd --user`, never as root, and has
no network surface.

## Reporting a vulnerability

Please use GitHub's
[private vulnerability reporting](https://github.com/MikeLindner/gnome-bg-clock/security/advisories/new)
rather than opening a public issue.

Expect an acknowledgement within a few days. This is a hobby tool maintained
in spare time — be kind.

## Automated scanning

Every push and PR is scanned by:

- **Bandit** — Python SAST (subprocess usage is `#nosec`-annotated with
  justification: fixed argv, absolute path, no shell)
- **ShellCheck** — `install.sh`
- **Gitleaks** — secret scanning over full history
- **CodeQL** — GitHub semantic code analysis

Plus Dependabot for dependency and GitHub Actions updates, and GitHub secret
scanning/push protection on the repo itself.
