# Agent Guide

atcf-data-parser is a small Python package and command-line tool that downloads
and parses the "a-deck" cyclone forecast files posted by the Automated Tropical
Cyclone Forecasting System. It is published on PyPI.

## Repository Structure

- `atcf_data_parser/`: The package (`__init__.py` holds the parsing functions,
  `cli.py` holds the Click command-line tool).
- `tests/`: Tests. Network calls are recorded with `pytest-vcr` in `tests/cassettes/`.
- `docs/`: Sphinx documentation source, built with `sphinx-palewire-theme`.
- `scripts/`: Development helpers (worktree setup, suppression check).
- `.github/workflows/`: CI, docs, CodeQL, Scorecard, and release automation.
- `Makefile`: Common development and verification commands.

Dependencies live in `[dependency-groups]` in `pyproject.toml` (`dev`, `test`,
`docs`) and are locked in `uv.lock`. The package has no optional extras.

## Documentation

Document public behavior in `docs/index.md`. Update it with every user-facing
change, and build it with `make docs-check` (warnings fail the build). The
documentation workflow builds the site on every push and deploys it from `main`
using the repository's AWS secrets. Do not change the deployment or its secrets
without asking.

## Development Workflow

Install dependencies with:

```sh
make bootstrap
```

The bootstrap uses Git metadata to identify the primary checkout. In a linked
worktree, it can share the primary checkout's ignored `.env` and creates an
ignored `.env.worktree` with a stable `WORKTREE_ID`. Applications must
explicitly load dotenv files; when they do, `.env.worktree` should load after
`.env`.

Use these commands while making changes:

```sh
make check   # Fast, non-mutating lint, format, and type checks
make verify  # Full local CI suite: checks, tests, build, and docs
make test-serial  # Debug tests without parallel workers
make test-parallel  # Use for a large, independent test suite
```

Use `make fix` or `make format` only when changes to source files are
intended. `make hooks` may also modify files.

### Lint and type suppressions

`make check` includes `make suppression-check`. It lists every `# noqa`,
`# ty: ignore[...]` and `# type: ignore` comment in the Python files and
compares the list with `scripts/suppression_baseline.json`. It fails when a
suppression is new, or when the baseline lists one that is gone. It never
writes the baseline.

Never add a suppression just to make a check pass. Fix the code first. If a
suppression is truly needed, name the rule and write the reason after it, for
example `# noqa: S603 - fixed argument list`.

To remove entries after cleaning up, run
`uv run python scripts/check_suppression_inventory.py --write-baseline`.
To approve a new suppression, first get a reviewer to agree. Then run
`uv run python scripts/check_suppression_inventory.py --write-baseline --allow-growth`
and commit the baseline in the same pull request, so the diff shows the new
entry.

### Agent skills

Skills are short instruction files that an assistant loads for a particular
job. They live in `.github/skills/<name>/SKILL.md`, and this repository ships
two examples: `code-review` and `work-safely`. Run `make link-skills` (also part
of `make bootstrap`) to link `.claude/skills` to that folder so Claude Code
finds them. It is safe to re-run, and it refuses to replace a real
`.claude/skills` folder.

To add a skill, create `.github/skills/<name>/SKILL.md` that starts with a
front matter block holding `name` (the same as the folder name) and
`description` (what it does and when to use it), then plain-language steps.
`tests/test_skills.py` checks this layout, and the Validate agent skills
workflow runs `gh skill publish .github/skills --dry-run`, which publishes
nothing.

## Worktrees and Parallel Agents

Start new work from the remote copy of `main`. Fetch first, then branch from
`origin/main`, then set up the new worktree:

```sh
git fetch origin main
git worktree add -b my-branch ../my-repo-my-branch origin/main
cd ../my-repo-my-branch
make bootstrap
```

Never branch from local `main`. It goes stale quickly in any repository where
bots or several people merge all day, and a branch cut from it carries old code.

- Edit only the current checkout. Never modify the primary checkout or sibling
  worktrees.
- Avoid broad clean, reset, or delete operations. Do not stop services that may
  be shared with another checkout or agent.
- Do not run `git stash`, `git reset`, `git clean`, or `git checkout -- .` in a
  checkout that another session may be using. The stash list is shared by every
  worktree of a repository, so one agent stashing and popping can briefly
  remove everyone else's uncommitted edits. To set work aside, make a temporary
  WIP commit on your own branch.
- Edit files with the editor tools, not `sed -i`. On macOS, `sed -i` leaves
  backup files such as `file.py-E`. They show up as stray untracked files and
  can break packaging tests. For find-and-replace in a shell, use a tool such
  as `sd`, or a short Python script.
- Give each agent its own worktree.
- When you split work between agents, give each one a list of files it may
  change. Tell it to leave everything else alone, and to stop and report, not
  fix, anything outside its list.
- Agents that share one checkout must not commit. The coordinating session
  runs the checks and makes the commits. Agents that each have their own
  worktree commit on their own branch but do not push. The coordinating session
  brings the branches together (rebase them one on another, or cherry-pick),
  runs `make check` and the full tests on the combined result, and only then
  pushes.
- Coordinate ownership of conflict-prone files such as lockfiles, schemas,
  migrations, snapshots, and generated artifacts.
- Serialize or stack changes that update state which cannot be merged safely.
- Never hand-edit files declared as generated; use their generator.
- `pytest-xdist` runs tests in parallel, but it does not isolate external
  resources across worktrees. Give each worktree separate ports, databases,
  caches, containers, and similar resources when tests use them.

### Finish and clean up

After a pull request merges, remove its worktree and local branch.
`make prune-worktrees` lists what is safe to remove; add `ARGS=--apply` to
remove those, one question at a time. Keep only a handful of worktrees open at
once (about five), because each is a full copy with its own installed packages.
Never delete a worktree that has uncommitted or unpushed work.

After changing code, verify the wheel can be installed and imported:

```sh
make package-check
make coverage
```

## Releases

Releases are made by a person who publishes a tagged GitHub release; the
Continuous deployment workflow then publishes to PyPI. Agents must not create
tags, releases, documentation deployments, or package publications without
explicit human approval.

## Change Guidelines

- Keep production code, tests, package configuration, and documentation aligned.
- Add tests for new behavior under `tests/`. Do not hit the live NOAA site in tests; use recorded cassettes or mocks.
- Write Google-style docstrings for every function, including private ones.
  List every argument under `Args`, add `Returns` and `Raises` where they apply,
  and add an `Examples` section. Pytest runs examples as doctests, so make them
  pass or mark them `# doctest: +SKIP` (for example when they need the network).
- Use the configured Ruff and ty checks; do not introduce duplicate tooling.
- Never commit `.env` files, `.env.worktree`, virtual environments, build output,
  or credentials.
