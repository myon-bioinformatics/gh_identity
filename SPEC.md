# gh_identity v0.1 implementation contract

## Decision

v0.1 is the first practical release, not an intentionally tiny preview.

Runtime requirement is **Python standard library only**. `gh` and `git` are preferred when available but are not mandatory. Public read operations can fall back to `urllib` against GitHub REST. A token is optional for public reads and required only when the selected GitHub operation/permission requires authentication.

## Transport

```text
public gh_identity API
  ├─ gh transport       preferred
  ├─ urllib REST        fallback / anonymous public read
  └─ Git bridge         local checkout identity; reuse canonical Git semantics
```

One public behavior contract is shared across transports. Transport-specific code must not independently redefine normalization, pagination, digest, provenance, write guards or error semantics.

## Identity

Keep repository, PR number, head/base SHA, comment/review ID, workflow/run ID + attempt, job/check identity, code SHA and data/result SHA distinct. Rebase/history rewrite invalidates old-head observations until reacquired.

## Output and context economy

Prefer structured output. With `gh`, use `--json` / built-in `--jq` rather than parsing human tables or requiring external jq. Long threads are digest-first: IDs, timestamps, author, character count, preview and URL, then selected bodies.

## Errors

Distinguish launcher failure, authentication, permission/rate limit, inaccessible/not-found, timeout, invalid JSON, cancellation, unsupported transport capability, mutation failure and mutation uncertainty. A write that may have succeeded must not be blindly retried.

## Reviews

Keep conversation comments, review submissions, inline review comments and review threads distinct. Preserve explicit Blocking / Should / Non-blocking / Nit labels without inventing severity from arbitrary prose. Severity and merge-gate are separate axes.

## Actions and evidence

Run ID, attempt and executed SHA are first-class. 0 checks is not green. Partial expected matrices are incomplete. JUnit/xprobe integration stores compact failure identity, not huge logs/tracebacks/secrets.

### Bounded job-log contract

The public Python entry point is:

```python
job_log(r, run_id, job_id, *, attempt, max_bytes=1_000_000,
        redact=(), transport="auto", timeout=30)
```

The CLI entry point is:

```text
job-log OWNER/REPO RUN_ID JOB_ID --attempt N
    [--log-bytes N] [--redact-env NAME ...]
    [--transport auto|gh|urllib] [--timeout SECONDS]
    [--max-pages N] [--max-items N] [--max-bytes N]
```

Repeated redaction options each supply one environment-variable name, for example
`--redact-env FIRST --redact-env SECOND`. The variable's value is a literal secret
to redact, not a regex. An unset or empty variable is invalid. Secret values must
not be supplied as CLI arguments. Python `redact` supplies a list or tuple of up
to 100 nonempty literal strings totaling at most 65,536 UTF-8 bytes. Run/job IDs
and the explicit attempt are positive identifiers; booleans are rejected. Local
byte limits are positive integers; timeouts are
positive finite numbers of seconds. Invalid arguments fail before network I/O.

#### Identity and scope

1. Read the exact run attempt with `run(r, run_id, attempt=attempt)` and obtain its
   full executed head SHA.
2. Read `jobs(r, run_id, attempt=attempt)` under the same operation budget. Require
   a complete observation, a unique requested job, matching repository/run/attempt
   and matching full head SHA. Job rows retain `head_sha` for this comparison.
3. Require the selected job to be completed before fetching its log. A failed,
   cancelled or skipped conclusion is not itself an identity failure.
4. Build links only for the observed job's step numbers using
   `step_url_from_jobs()` and `step_url()`. Do not infer step numbers from list
   position or equate a UI anchor with a downloadable log endpoint.
5. Download only `repos/{r}/actions/jobs/{job_id}/logs`. Do not combine logs across
   attempts/jobs, silently switch to the latest rerun, or fetch whole-run archives.

The result is one job's text observation. `complete` refers to bounded transfer
completion, not test success, a complete workflow matrix, or a transactional
GitHub snapshot. Step links establish observed step identity; they do not prove
that text or a particular log line exists. Per-step text parsing/retrieval is
outside this contract.

#### Result schema

The output schema is `gh-identity-job-log/1`.

| Field | Contract |
| --- | --- |
| `repository`, `run_id`, `job_id`, `attempt`, `head_sha` | Exact validated GitHub identity, including executed full SHA. |
| `observed_at` | UTC observation timestamp. |
| `step_urls` | List of `{number, url}` links built from validated observed steps. |
| `complete`, `truncated` | Complete body: `true`, `false`. Local log cap exceeded: `false`, `true`. |
| `text` | Complete normalized/redacted Unicode text, or `null` for a local-cap result. Empty complete text remains an empty string. |
| `text_sha256` | Digest of returned sanitized text encoded as UTF-8, or `null` when text is withheld. Never hash raw credentials as evidence. |
| `bytes_read` | Raw log bytes observed, including at most one probe byte beyond the local cap. May be zero when Content-Length already exceeds the cap; not a claimed total remote size. |
| `limit_bytes` | Requested local raw-body cap. |
| `redirects` | Count of validated followed redirects; does not expose redirect URLs. |
| `transport` | `urllib`, the body transport, including when metadata/authentication use `gh`. |
| `credential_source` | `environment`, `gh`, or `anonymous`; no token/account-secret value. |
| `redaction` | Boolean `applied` means sanitization ran. Integer `replacements` counts replacement operations, not distinct secrets; it can be zero. A withheld body uses `false` and `0`. |
| `normalization` | Boolean `bom_removed` and `ansi_removed`, describing text normalization. Both are `false` for a withheld body. |

An intentionally capped observation withholds all body text and its digest.
Returning a sanitized-looking prefix is insufficient: truncation could split a
token, Authorization field, mask declaration or private-key block before the
redactor can recognize it. No raw/prefix field or raw-log digest is included.

#### Transport and authentication

Metadata continues to use the existing gh-first/urllib-fallback behavior. Body
retrieval uses the private stdlib worker for one redirect/stream/error contract;
it does not parse `gh run view --log` output or inherit CLI-version formatting.
The chosen metadata transport and the reported body transport are different
concepts.

For body authorization, prefer `GH_TOKEN`, then `GITHUB_TOKEN`. If neither is set,
`auto`/`gh` may read the existing GitHub CLI credential with the bounded
`gh auth token --hostname github.com` command. `auto` permits an anonymous request
when the CLI is missing or unauthenticated; explicit `gh` preserves that failure.
Cancellation and other CLI failures remain errors instead of anonymous fallbacks.
Explicit `urllib` does not invoke `gh`. Credential output is bounded, kept in
memory, and supplied to the worker through stdin. Credentials and signed URLs
must not enter command-line arguments, error messages or provenance.

The initial GitHub API request may receive Authorization. Download redirects
never receive that header. Redirects are handled manually with a maximum of
three followed redirects. Only HTTPS subdomains of `actions.githubusercontent.com`
or `blob.core.windows.net` are allowed download destinations. Invalid/missing
locations, unsupported destinations and excess redirects are distinguishable
errors, not opportunities to retry through a less restricted client.

GitHub documents this endpoint as an expiring redirect to plain-text job logs,
with unauthenticated access for public resources. Fine-grained credentials for
private repositories need Actions read permission; classic PATs/OAuth credentials
need repository access with `repo` scope. See
[GitHub workflow jobs REST](https://docs.github.com/en/rest/actions/workflow-jobs#download-job-logs-for-a-workflow-run)
and [GitHub CLI auth token](https://cli.github.com/manual/gh_auth_token).

#### Byte/time limits and failure semantics

The local `max_bytes`/`--log-bytes` cap applies to raw downloaded log bytes before
decoding or normalization. The reader may probe one extra byte to distinguish an
exactly-at-limit complete body from an oversized body. A Content-Length that
already exceeds the cap stops reading immediately with `bytes_read=0`. Metadata,
credential lookup, redirects and log transfer remain inside the existing cumulative
operation deadline/byte budget. The public `timeout` does not restart for each
request. Existing byte accounting also includes worker stdout/stderr; do not
assume the global byte budget equals the body cap. A local-cap observation does
not override a failed global budget.

| Condition | API/CLI behavior |
| --- | --- |
| Complete validated body | Sanitized result; exit `0`. |
| Local log cap exceeded | `complete=false`, `truncated=true`, `text=null`, `text_sha256=null`; exit `1`. |
| Cumulative byte budget exceeded | `Error("bytes_limit")`; exit `2`. |
| Operation deadline or network timeout | `Error("operation_timeout")`; exit `2`. |
| Invalid arguments | `ValueError` (CLI `invalid_argument`); exit `2`, no network I/O. |
| Invalid run SHA/identity | `invalid_run_identity` or existing `run()` validation error; exit `2`. |
| Missing job, inconsistent job identity or unfinished job | `job_not_found`, `job_identity_mismatch`, or `job_not_completed`; exit `2`. |
| Invalid/ambiguous steps or incomplete job metadata | `invalid_step_identity` or existing `jobs()`/step-helper validation error; exit `2`. |
| HTTP 401 | `authentication_required`; exit `2`. |
| HTTP 403 | `permission_or_rate_limit`, or `rate_limit` when remaining/retry headers identify a rate limit; exit `2`. |
| HTTP 429 | `rate_limit`; exit `2`. |
| HTTP 404 | `not_found_or_inaccessible`; exit `2`; no inference about the existence of inaccessible logs. |
| HTTP 410 | `log_not_available`; exit `2`. |
| HTTP 5xx | `server_error`; exit `2`. |
| HTTP 206/Content-Range, short Content-Length body, broken chunked response | `incomplete_log_response`; exit `2`, not a local-cap observation. |
| Missing redirect location | `invalid_log_redirect`; exit `2`. |
| Unsafe redirect destination | `unsafe_log_redirect`; exit `2`, no unrestricted fallback. |
| Excess or cyclic redirect | `log_redirect_limit`; exit `2`. |
| Unsupported compression or UTF-16/32 BOM | `unsupported_log_encoding`; exit `2`, no automatic decompression or alternate decoding. |
| Invalid UTF-8 body | `invalid_log_encoding`; exit `2`. |
| Malformed/contradictory headers, unsupported content type or unexpected HTTP status | `invalid_log_response`; exit `2`. |
| Invalid credential response | `invalid_authentication_response`; exit `2`, no credential value in the diagnostic. |
| Connection or worker transport failure | `transport_error` or existing process/gh error; exit `2`. |

Error messages remain compact classifications; they do not include remote error
bodies, downloaded log fragments, credentials or signed request URLs. Failed
authentication is not an empty successful log. A network cutoff is not a
deliberately truncated result. Do not infer total remote size from a bounded read.

#### Text normalization, redaction and evidence

Decode the complete body strictly as UTF-8, remove BOM characters, ANSI
CSI/OSC/DCS sequences and unsafe C0/C1 terminal controls, and convert CRLF/CR to
LF before redaction. The `ansi_removed` flag covers removed terminal control
sequences/characters; newline normalization alone does not set it. The built-in
policy covers supported GitHub token patterns, the current GitHub credential,
Authorization credential values, explicitly provided literals, Actions `add-mask`
declarations (case-insensitive, including whitespace-separated words and command-data
escapes), private-key blocks, credential-like assignments and signed URL query
values. Normalize before matching so terminal controls cannot split a matched
secret. Collect and merge overlapping matches on the original normalized text
before replacing them; one mask must not disable another rule. Application-specific
secrets require caller-supplied literal values;
the policy makes no universal secret-detection guarantee.

Return and hash only sanitized complete text. No helper automatically saves raw
logs, signed URLs or secret hashes to a file, stdout diagnostic or JUnit report.
The CLI JSON is a deliberate output of sanitized text; downstream evidence
collection should retain compact identity/outcome, not unconditionally copy the
whole observation. Offline fixtures use synthetic values and cover exact
identity, caps/timeouts, redaction, BOM/ANSI, redirects, authentication and
incomplete responses. Live GitHub checks are separate and opt-in.

CI runs the suite on Python 3.15 and compares deterministic results with 3.12.
`project.requires-python` in `pyproject.toml` declares the
Python 3.12+ source/runtime support floor. Passing a given PR's CI is evidence for that
exact head and tested interpreters, not a promise about an untested future
release. This job-log addition addresses only its slice of Issue #20. Other
pending read APIs and contract-validation items remain open; this implementation
does not close Issue #20.

## Comments / inbox

Comment ID is stable command identity. Stable reply markers provide idempotency. Backfill is allowed; reruns must not duplicate replies. Unknown parser input remains undetermined rather than being forced onto a known command.

## Variables

Repository/environment/organization variables are GitHub configuration, not secrets. `gh variable set` or equivalent REST is supported with explicit write and post-write verification.

## Help-first discovery

An agent should not guess that GitHub CLI lacks a feature. Check installed `gh` help/JSON fields, then dedicated command, then `gh api` REST/GraphQL, then declare unsupported. Installed `gh` behavior is the execution truth for that environment.

## Existing assets to absorb

- myon-bioinformatics `gh_ops.py` (absorbed the former browser-test-kit copy and `gh_workflow.py` dispatch): urllib fallback, pagination, PR/check/comment/review observation, guarded merge, workflow dispatch.
- flutter_navigation_basic vendored `gh_ops.py` and `actions_latest.py`: portable consumer and Actions observation.
- MAKIMONO vendored gh_ops/MCP adapter: GHI remains canonical, MCP is an adapter.
- Aoi: comment identity/reply markers, variables, code-vs-results SHA, state concurrency and run receipts; research semantics stay in Aoi.
- existing git_inspector/repository-metadata producer: connect/reuse; do not fork mature local Git semantics.

## CI

```text
py_compile
  → explicit import smoke
  → CLI --help smoke
  → offline tests
  → controlled failure / JUnit / xprobe
  → opt-in live GitHub tests
```

Compile alone cannot catch `from module import nonexistent_name`; import smoke is mandatory.

## Workflow discovery (PR #28)

`workflow_run_discovery` resolves a workflow ID/path via `workflow()`, then uses the workflow-scoped Actions runs endpoint with branch/event server-side filters and an exact head SHA client-side filter. Limits are per operation. The result schema is `gh-identity-workflow-runs/1` with `runs`, `complete`, `truncated`, `limit_reason`, `pages_fetched` and `next_page`/`next_offset`. `max_items` may stop within a page: `next_page` and `next_offset` together identify the continuation position. No silent limit escalation or guaranteed snapshot isolation is promised. Authentication, timeouts, and byte limits may raise errors rather than return partial records.

For time-scoped automatic observations, `created_from` and `created_before` (CLI `--created-from`, `--created-before`) accept two ordered offset-aware whole-second timestamps. The API uses GitHub's `created` range; the local result is half-open `[from, before)` and records normalized UTC bounds in `filters`. Returned creation times and requested workflow/branch/event/head must agree. The bounded query requires a stable `total_count` and matching raw coverage before it claims completeness; the 1,000-result GitHub search cap remains incomplete (`search_cap`, no continuation). A narrower window is required, not more pages. This does not prove schedule delivery or identify its cron occurrence, and repeated calls are not an immutable snapshot. See [GitHub REST workflow runs](https://docs.github.com/en/rest/actions/workflow-runs#list-workflow-runs-for-a-workflow).


Resume note: the CLI accepts `--start-offset N` together with `--start-page N`. A continuation is positional, not an immutable snapshot; newly inserted or deleted workflow runs may shift pages. Byte/time budget errors remain fail-closed and do not promise partial output.

## Optional repository inventory contract

`repository_inventory` and `repo-inventory` return `gh-identity-repository-inventory/1` for an explicit owner. Only public repository records are included; archived ones only with `--include-archived` (`include_archived=True`), and each row carries `archived` and `fork`. The owner is a user or an organisation (`--kind auto|user|org`; the result names the `kind` read). Fields: `name,size-kb,run-count,updated-at,stars,forks,license,language,pushed-at`; sorting is optional. `size_kb` is the GitHub repository metadata size (KiB), not lines of code. `run_count` is repository-wide Actions `total_count` fetched on demand. `run_count_status` distinguishes unavailable from zero. `complete/truncated`, `limit_reason`, and `sort_scope` prevent partial results from being mistaken for a global ranking. `--max-repos`, `--page-limit`, and global operation budgets limit work. Repository history and run counts can change during measurement; no snapshot guarantee is implied. Ascending and descending sorts place unavailable (null) metric values last; zero is a valid value, not missing. For `updated-at` and `pushed-at`, timezone-aware ISO timestamps are compared as UTC instants; missing or malformed timestamps sort last. Equal metric values use repository name ascending as a deterministic tie-breaker.

Reaching `max_repos` conservatively reports `truncated=true` and `sort_scope="partial"`, even when the available repository count happens to equal the limit; no extra request is made to prove exhaustion.

### Review observation API contract (Issue #20)

- `inline_comments(r,n,*,max_items=100,max_pages=10,transport="auto",timeout=30)`:
  bounded REST `/pulls/{n}/comments`, schema `gh-identity-inline-comments/1`.
- `review_threads(...)`: identical options, GraphQL query-only transport,
  schema `gh-identity-review-threads/1`. Cursor pagination includes each thread's
  comments, independently bounded. Preserve Boolean resolution/outdated state,
  resolver, source comment URL and REST comment IDs; null is unknown, not false.
- `review_observations(...)`: reuse bounded `comments()`/`reviews()`, retain four
  distinct collections and per-component completeness/error metadata;
  schema `gh-identity-review-observations/1`. Explicit limits are per listing;
  enclosing operation limits are cumulative including nested member queries.
- `diff_pr_observations(before,after)`: pure identity-based comparison of matching
  repository/PR observations, schema `gh-identity-review-diff/1`; incomplete
  baseline suppresses additions and incomplete new collection suppresses
  removals. Changes to shared IDs remain observed changes, not merge decisions.
- A GraphQL POST containing a query is a read. No dispatch, resolution mutation,
  retry of a mutation, merge, or arbitrary POST CLI is introduced. REST/GraphQL
  use the existing gh and urllib transports. Auth/permission errors, GraphQL
  partial-error responses, missing cursors, wrong member counts, duplicate IDs
  and malformed responses cannot produce `complete=true`. Aggregate failures
  retain successful components but mark failed components unknown. Global
  byte/time/page/item failures remain fail-closed exceptions.
- New CLIs `inline-comments`, `review-threads`, `review-observations` take
  `--limit`/`--page-limit` and existing global limits. Exit 0=complete, 1=returned
  incomplete, 2=raised input/transport failure. No atomic live snapshot is promised.
- Explicit severity syntax: line-start label (`Blocking`, `Should`,
  `Non-blocking`, `Nit`, case-insensitive), optionally bullet/heading/bold,
  followed by colon or end of line. Preserve canonical label, exact source line
  and provenance `explicit_body_label`. Skip fenced examples. Arbitrary prose,
  summary counts and review state never manufacture severity or merge-gate.
  Compact preview and body hash are retained; digest/filter/full-body persistence
  and other unimplemented Issue #20 items stay unfinished.

API references: [REST review comments](https://docs.github.com/en/rest/pulls/comments)
and [GraphQL pull request types](https://docs.github.com/en/graphql/reference/pulls).
Offline fixtures are synthetic; no gh-version/live-access claims are implied.

`repository` and `repo` return `gh-identity-repository/1`. The keys `repository,id,default_branch,visibility,archived,url,observed_at` are unchanged; the licence (SPDX id), counts, topics, language, dates and fork parent from the same response are additive. `include` sections (`health`, `fork-diff`, `languages`, `contributors`, `community`, `releases`) are opt-in because each costs requests; an unreadable section is `{"error": code}`. `releases` returns `gh-identity-releases/1` and `rate_limit` returns `gh-identity-rate-limit/1`; `capabilities` performs no request unless `rate_limit=True`. All are read-only.

Repository health combines check runs with the combined legacy commit status on the same default-branch SHA (one additional status request). Failure or pending legacy contexts cannot be hidden by successful check runs. An unreadable or malformed legacy status leaves `ci_state` unknown and supplies `ci_error`, rather than claiming success. `capabilities(rate_limit=True)` forwards the selected transport and timeout to its quota read.

### PR files, remote file read, ref comparison, check step enrichment, workflow listing, failed job logs, and code/repo search

- `pr_files(r, n, *, path=None, include_patch=False, patch_bytes=4000, max_items=100, max_pages=10, transport="auto", timeout=30)` and CLI `pr-files`: bounded `/repos/{r}/pulls/{n}/files` observation returning `gh-identity-pr-files/1`. Verified against the PR head/base SHA (`pr_summary`). Supports glob filtering via `path`/`--path` and opt-in bounded patch previews via `include_patch`/`--patch` and `patch_bytes`/`--patch-bytes`.
- `remote_file_bytes(repository, path, commit, transport="auto", timeout=30, max_bytes=8 * 1024 * 1024)`: read-only exact bytes, including binary; for pinned commits, tries the existing bounded public raw acquisition first and falls back to verified Contents API bytes for eligible acquisition errors. Callers staging immutable sources must compare `git_blob_sha(data)` to the expected blob SHA before use. The existing `remote_file` metadata API delegates to this same function.
- `remote_file(repository, path, ref="main", *, max_bytes=1_000_000, transport="auto", timeout=30)` and CLI `file`: resolves `ref` to a 40-hex commit SHA (`resolve_ref`), reads `/repos/{r}/contents/{path}?ref={sha}`, verifies the Git blob SHA (`git_blob_sha`) against the decoded bytes, and returns `gh-identity-file/1` with `sha256`, `git_blob_sha`, `size`, and UTF-8 `text` (when valid UTF-8 and within `max_bytes`).
- `compare_refs(r, base, head, *, max_items=100, transport="auto", timeout=30)` and CLI `compare`: bounded `/repos/{r}/compare/{base}...{head}` observation returning `gh-identity-compare/1` with `status`, `ahead_by`, `behind_by`, `total_commits`, `base_sha`, `head_sha`, `merge_base_sha`, and bounded `commits` and `files` lists. Reused internally by `_repo_fork_diff`.
- `workflows(r, *, max_items=100, max_pages=10, transport="auto", timeout=30)` and CLI `workflows`: bounded `/repos/{r}/actions/workflows` observation returning `gh-identity-workflows/1` with `render_workflows` (`--text`).
- `failed_job_logs(r, run_id, *, attempt=None, max_jobs=5, max_bytes=200_000, tail_lines=200, redact=(), transport="auto", timeout=30)` and CLI `failed-logs`: resolves the exact attempt and head SHA of `run_id`, inspects `jobs()` once, and downloads bounded, redacted logs (`_download_job_log`) for up to `max_jobs` completed failed jobs, returning `gh-identity-failed-logs/1` with failed step permalinks and a `tail_lines` tail (`render_failed_job_logs` for `--text`).
- `pr_checks(..., steps=True)` and CLI `pr-checks --steps`: shares failed check-run step and annotation enrichment (`_enrich_failed_checks`) and rendering (`_render_failed_check_details`) with `fleet_checks`.
- `search(query, kind="code"|"repo", ...)` and CLI `search --kind {pr,issue,code,repo}`: extends `gh-identity-search/1` to support GitHub code search (`search/code`) and repository search (`search/repositories`) alongside `pr` and `issue`, plus text rendering via `render_search` (`--text`).
- `render_runs` (`runs --text`, `head-runs --text`, `workflow-runs --text`) and `render_jobs` (`jobs --text`), plus filter flags (`--branch`, `--head-sha`, `--event`, `--exclude-event`, `--limit`) on CLI `runs`.

## Pin audit merge commits and commit classification

`pin_audit` stays read-only and token-free. Default states are unchanged:
`ok`, `drift`, `not_final`, `unmerged`, `unavailable`. Every result also carries
`parent_count` (int or null) and `kind`: `merge` when `parent_count >= 2`,
`single` when it is 1, `root` when it is 0, `unknown` otherwise.
`--require-merge-commit` / `require_merge=True` is opt-in. A pin that is on the
default-branch first-parent line and whose `parent_count` is an int `< 2`
becomes `not_merge` instead of `ok` or `drift`. A pin on that line whose
`parent_count` is null becomes `unknown_parents` (fail closed: not ok, exit 1).
Without the flag, a null parent count stays `ok` or `drift`.
Unreadable remotes stay `unavailable` with a null repository, commit, and parent
count; private names are not printed. A declared repository is accepted only as
a bare OWNER/REPO or a github.com URL of that repository. A name may start with
`.` (for example `acme/.github`). A segment that is exactly `.` or `..`, a
backslash, a second slash, a non-GitHub URL, or an absolute path is rejected
before `remote_base + repository` is passed to git; it is not trimmed or omitted.

The first-parent list is `_exact_first_parent_lines`, the exact-git half of
`first_parent_check`. API history remains `_first_parent_contains`. Pin audit
does not keep a second `git rev-list --first-parent` walk. Parent count on that
path is `git cat-file -p` (header lines `parent ` before the blank line).

`--include-markdown` reads only `README.md` at the checkout root and
`docs/**/*.md`. A pin is either a standalone plausible `OWNER/REPO@` + 40
lowercase hex digits (not a longer path; trailing `.git` stripped; allowed
inside fenced and inline code) or another standalone 40-lowercase-hex token
outside fences and inline code. A bare `OWNER/REPO` qualifies a SHA only on
the same line, so a checksum on the neighbouring line is not a pin. A
`github.com/OWNER/REPO` URL also qualifies the immediately previous or next
line. URLs continuing `/issues/`, `/pull/`, `/pulls/`, or `/discussions/`
are not qualifiers. Same line beats a neighbor; ties break toward the earlier
line, then the earlier column. A blank line breaks adjacency. The all-zero SHA,
bare prose SHAs, uppercase hex, longer hex runs, common-word pairs (`and/or`),
and file-like names (`docs/guide.md`) are not matches. Workflow files are not
read here. Action `uses:` SHAs stay on the workflow scanner only.

`--repo` is repeatable. Values are stripped; blank is unset. The audit keeps
pins whose repository is in the remaining set. It combines with `--only`.

`commit_classify` / `commit-classify` is read-only. API mode calls
`first_parent_check` and `commit_pulls`. Exact mode calls `_exact_open` once
(the same bare session as `first_parent_check`: one branch fetch, then
`git cat-file -p`) and `commit_pulls`. It does not add a walker.
`on_first_parent` is null when the API walk stops for `max_pages`. `parent_count`
is that cat-file result when `exact=True` and `GET repos/{r}/commits/{sha}`
otherwise (null when the commit is missing or `parents` is not a list). `kind` uses
`squash_or_single` for one parent. `pulls` are sorted by integer `number`,
non-integers last, with `is_merge_commit` (`sha == merge_commit_sha`), `is_head`
(`sha == head_sha`), and `base_ref`. Repository, sha, and branch are stripped;
empty sha or repository is rejected; empty branch is unset. CLI JSON uses
`sort_keys`. `--text` prints `render_commit_classify`. Exit 0 on success, 2 on
bad input.

日本語: 既定の pin-audit の状態は変えない。`--require-merge-commit` のとき、
first-parent 上で親が 2 未満なら `not_merge`、親の数が不明なら `unknown_parents`
で失敗させる。markdown から拾う SHA は上の規則だけ。`commit-classify --exact` は
一時 bare リポジトリを 1 回だけ使う。
