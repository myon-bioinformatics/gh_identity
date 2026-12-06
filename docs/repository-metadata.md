# Repository metadata (schema 1.0)

Status: implemented in `gh_identity.py` (`checkout_head`, `repository_metadata_v1`,
`validate_repository_metadata_v1`, `tool_versions`, `write_repository_metadata`)
and the `repo-metadata` CLI. Stdlib only.

| Concern | Where it lives |
| --- | --- |
| Repository identity, checkout HEAD SHA, branch label, commit time and subject | gh_identity (`checkout_head`, `repository_metadata_v1`) |
| Tool versions (python, git, gh, node, npm, npx) | `tool_versions()` / `--tool` |
| GitHub-reported size, working-tree size, artifact size | Caller-supplied (`measurements=`) |
| App version, per-screen sizes, routes | Not here; the app's own build step |

Field rules (`validate_repository_metadata_v1`):

- `head` is the **checkout identity**: what `git rev-parse HEAD` says at `root`.
  Environment variables never replace it (on `pull_request`, `GITHUB_SHA` is a
  temporary merge commit).
- `short_sha = sha[:8]`; lowercase full SHA; ISO 8601 times with zone;
  `head.timestamp` is the committer date (`%cI`), `head.subject` the first line of `%s`.
- `branch` label: `GITHUB_HEAD_REF`, then `GITHUB_REF_NAME`, then the checkout
  branch, else `"detached"` (the SHA is still the checkout HEAD).
- `measurements` always has the three keys; a measured `0` stays `0`, unmeasured is `null`.
- `tooling` contains only what the caller supplied or explicitly requested.
- `generated_at` is the only value that changes between identical checkouts;
  pass `generated_at=` (`--generated-at`) to compare records byte for byte.

## Declared advisory tooling observations

`tooling_observations()` reuses `tool_versions()` and observes only the named installed
Python distributions through the standard library's metadata API. It imports no
observed package, makes no network request, and reports `generated_at_utc`,
`runtime`, `commands`, and `packages` separately from repository identity.
Missing or invalid versions are omitted; duplicate output owners fail before
probing. The existing PSWB tooling-meta JSON shape is supported directly:

```sh
python -S gh_identity.py tooling --tool python --tool git --tool gh --tool node --tool npx --distribution pytest --distribution stagehand --output tooling-meta.json
```

Run without `-S` in the environment whose installed distributions must be observed.
Without `--output`, the record is printed to stdout. The CLI has no app-specific
default package list and does not perform package installation.
