## 💖 Support This Project — Donations Keep It Free!

If you find this project useful, please consider supporting its development with a donation.

**Bitcoin (BTC):**
`bc1pzwa89e05x3ym25729tdduc0t77ktpe2xf24mwlw6ryamx3dz6v9q478eul`

**Solana (SOL):**
`DScse4Skd1JpW3sc7RrdMeJdZVkUpXw6X98B28Uv9Gmp`

---

# Agent Git Manager

An AI agent that manages Git repositories — commits, branches, PRs, conflict resolution, and changelog generation.

## Features

- **Repository Management** — Clone, init, commit, push, pull, and check status of Git repositories.
- **Branch Operations** — Create, switch, merge, delete, and list branches with ease.
- **Diff Analysis** — Parse hunks, summarize changes, and get statistics from diffs.
- **Changelog Generation** — Automatically generate categorized changelogs from commit history.
- **Pull Request Management** — Create, review, merge, and list pull requests via the GitHub CLI.
- **Conflict Resolution** — Detect merge conflicts, suggest resolutions, and auto-resolve simple cases.

## Installation

```bash
pip install -r requirements.txt
```

## Quick Start

```python
from agent_git import GitManager, BranchManager, ChangelogGenerator

# Initialize a repo
manager = GitManager("/path/to/repo")
manager.init()

# Work with branches
branches = BranchManager("/path/to/repo")
branches.create("feature/new-thing")
branches.switch("feature/new-thing")

# Generate a changelog
changelog = ChangelogGenerator("/path/to/repo")
md = changelog.to_markdown()
print(md)
```

## Examples

- `examples/manage_repo.py` — Basic repository management workflow.
- `examples/auto_changelog.py` — Automated changelog generation from commits.

## Project Structure

```
agent-git-manager/
├── agent_git/
│   ├── __init__.py
│   ├── manager.py        # GitManager
│   ├── branch.py         # BranchManager
│   ├── diff.py           # DiffAnalyzer
│   ├── changelog.py      # ChangelogGenerator
│   ├── pr.py             # PRManager
│   └── conflicts.py      # ConflictResolver
├── examples/
│   ├── manage_repo.py
│   └── auto_changelog.py
├── requirements.txt
├── LICENSE
└── README.md
```

## License

MIT License — see [LICENSE](LICENSE) for details.
