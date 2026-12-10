# GitHub Topics

Personal tool for managing GitHub repository topics.

- `index.html` — browser UI (also served by GitHub Pages). Browse topics/repos, drag-and-drop assign, export `topics.json`.
- `topics.json` — source of truth for topic assignments.
- `.github/workflows/sync-topics.yml` — GitHub Action that syncs `topics.json` to GitHub repo topics on push.

## Setup

1. Create a fine-grained personal access token with **Administration** (read/write) permission for the repositories you want to manage (or a classic PAT with `repo` scope).
2. Add it as a repository secret named `TOPICS_SYNC_TOKEN`.
3. In Settings → Pages, set **Source** to **GitHub Actions** (the `Deploy Pages` workflow publishes `index.html` and `topics.json`).

## Workflow

1. Open the GitHub Pages URL (or `index.html` locally).
2. Edit topic assignments.
3. Click **Export JSON** and commit the downloaded `topics.json` to this repo.
4. The sync workflow applies the changes to GitHub.

You can also run sync locally:

```sh
./scripts/sync.sh            # dry-run
./scripts/sync.sh --apply    # apply
```

Refresh repo list / rebuild local HTML:

```sh
./scripts/refresh.sh hpcsc
```

## Files

- `topics.json` — source of truth (`owner`, `topics`, `assignments`)
- `index.html` — interactive topic manager (open locally / GitHub Pages)
- `index.template.html` — template used by the refresh script
- `scripts/sync.sh` — fetches current topics via `gh`, calculates a plan with Python, applies changes via `gh`
- `scripts/sync_plan.py` — pure sync-plan calculation (tested)
- `scripts/refresh.sh` — fetches repo list via `gh` and rebuilds `index.html`
- `scripts/refresh_build.py` — pure merge/build calculation (tested)
