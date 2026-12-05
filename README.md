# <img src="https://myon-bioinformatics.github.io/gh_identity/icon.png" width="40" height="40" alt="GHI search icon"> gh_identity (GHI)

![GHI fingerprint and commit graph README hero](assets/branding/readme-hero.svg)

Single-file, stdlib-only Python interface for portable GitHub identity and operations.

📘 [利用ガイド / Usage guide](https://myon-bioinformatics.github.io/gh_identity/) (GitHub Pages)

- **No third-party Python runtime dependency**
- Prefers authenticated **`gh`** when available
- Falls back to stdlib **`urllib`** for supported REST operations, including anonymous public reads
- Keeps repository / PR / SHA / review / comment / workflow / run identity explicit
- Bounded, digest-first output for long GitHub threads
- Guarded writes with dry-run/verification and mutation-uncertainty handling
- Designed to absorb the proven GitHub-operation patterns currently spread across BrowserTestKit, Ironmate, Flutter, mcp-toolcall-lab and Aoi

## Architecture and visual identity

GHI gives callers one explicit identity and operations interface. It prefers
authenticated `gh`, with a stdlib `urllib` fallback for supported REST operations.

![GHI architecture: callers use the GHI identity interface, which selects gh or urllib to reach GitHub](assets/branding/architecture.svg)

The three concepts are used provisionally by purpose: **A** for the README hero,
**B** for architecture and identity cards, and **C** for compact icons. See the
[comparison board, reusable assets and actual-size favicon previews](docs/branding.md).

## Read-only workflow concept

![gh_identity concept: inspect GitHub and local checkout state, assess merge readiness, and return bounded JSON with unavailable fields kept as null](docs/images/repository-concept.png)

The supplied diagram focuses on the read-only inspection workflow. Its `gh`-wrapper description is not the full current scope: GHI also has a stdlib `urllib` fallback for supported REST operations and explicitly requested, guarded writes. A readiness report is an observation, not a merge action. See the architecture and command documentation for current behavior.

### Challenges, responsibilities and intended outcomes

![gh_identity complementary concept: observe GitHub state, inspect merge readiness and guard writes to produce bounded JSON for CI or review](docs/images/repository-concept-v2.png)

This additional supplied panel organizes the read-only workflow by challenges, responsibilities and intended outcomes. The `gh`-focused illustration complements rather than replaces the broader interface described above: the `urllib` fallback and explicit guarded-write commands remain available. Merge-readiness is still an observation, not a merge action.

## No-argument workspace overview

Run `python gh_identity.py` (or `python gh_identity.py overview`) to print a best-effort, read-only JSON summary. It includes Python/Git/gh versions, local checkout summary (HEAD/branch, working-tree change counts, GitHub repository identity), and bounded samples of recent PRs, open issues and workflow runs when a GitHub origin can be identified. Missing or inaccessible sections are `null`, not zero. Suggested commands are static examples, not automated actions. Local paths (`cwd`, Git top level, relative directory), raw remote URLs, commit subjects and local error details are omitted. Use the explicit `local-position` command when local placement details are needed. No operating-system metadata is collected. No repository or authentication is required to obtain the local portion.

## Default environment versions

The `capabilities` command includes `git_version` and `gh_version` by default, in addition to existing `git` and `gh` availability booleans. Values are parsed from local `git --version` and `gh --version` (5-second timeout per probe); missing, malformed, or failing probes produce JSON `null` without aborting the command. This does not alter the `repo-metadata` v1/v2 contract.

## Python compatibility

Python 3.11 and newer is the compatibility target declared by `project.requires-python` in `pyproject.toml`. The pytest CI lane requires a managed Python 3.15 interpreter. The result parity workflow runs the same vendor lock check on Python 3.11–3.14 and compares each output to the Python 3.15 result by SHA-256.

## Quick start

```bash
python gh_identity.py capabilities
python gh_identity.py repo myon-bioinformatics/gh_identity
python gh_identity.py comments OWNER/REPO 9
python gh_identity.py variable-get OWNER/REPO NAME

# Explicit write
python gh_identity.py variable-set OWNER/REPO NAME VALUE --write
```

Use `--transport gh` or `--transport urllib` to force a transport; default is `auto`.

See [SPEC.md](SPEC.md) for the v0.1 contract.

## Exact PR, Issue and commit content

```bash
python gh_identity.py content OWNER/REPO pr 23 --field title --field body
python gh_identity.py content OWNER/REPO issue 20 --field body
python gh_identity.py content OWNER/REPO commit FULL_40_CHARACTER_SHA --field body
```

`content(repo, kind, identifier)` returns `gh-identity-content/1` with exact
repository/kind/number or SHA, URL, observed_at, title and full body. PR and
Issue body means the description, not comments. Commit body is the entire
commit message including its subject, blank lines and trailers. Null and empty
Issue/PR descriptions remain distinct; missing/malformed content is an error.
Commit selectors must be full SHAs; resolve a branch/ref first using
`resolve_ref`, then read that immutable identity. No clone is needed.

```python
import gh_identity as GHI
hits = GHI.search('repo:OWNER/REPO is:open', kind='pr')
if hits['items']:
    selected = GHI.content_from_hit(hits['items'][0])
    body_only = GHI.select_content(selected, ['body'])  # offline, no extra GET
```

Search/list results remain digest-first. `content_from_hit` re-reads the chosen
repository/number/kind and does not trust an old search body. It also accepts
an explicit commit identity with repository/kind/sha; commit search is not
implemented by this change. `select_content` selects exact top-level fields
and always retains identity/provenance; it does not interpret or execute text.
Unknown fields raise ValueError. All content calls share existing gh/urllib
transports and byte/time budgets. Permission/404/oversize failures are errors,
not successful empty content. `pr()` retains its compact state/head/base API.

### Commit/tree identity without a tree listing

`resolve_ref(repository, ref, include_tree=True)` returns the existing resolved
`sha` plus `root_tree_sha` from one commit response. It rejects missing/invalid
tree identity and disagreement with an explicit full requested SHA. It never
enumerates a tree or fetches a blob. The existing bulk tree reader uses the
same resolver before enumerating entries when a caller actually needs them.

`checkout_tree_identity(root, remote="origin")` observes the actual local HEAD
commit and its root tree without listing paths, including detached checkouts.
The configured GitHub repository is reported without credentials, or null with
a reason if unavailable. Both local scope inspection and this observation use
the same no-replace-object commit/tree resolver. A configured remote is not
authentication; committed object IDs do not establish worktree cleanliness,
dependency closure, run/attempt provenance, or successful tests. Compare the
independently resolved and observed identities in the caller's evidence scope.
No fetch, checkout or write is performed by either observation.

### Git history versus GitHub discussion data

Git stores commit messages, trees and blobs, so local show/log/diff/blame can
reuse the established git_inspector APIs consolidated in merged PR #23.
PR/Issue descriptions and discussions are GitHub records, read via gh/API;
cloning does not obtain those descriptions. `clone --depth 1` truncates history:
older blame and comparisons need the relevant objects/history fetched first.
The local reader does not clone/fetch on its own or pretend missing history is
complete. This content API introduces no subprocess Git or HTML parser.

Code patches, PR changed-file pagination, remote comparisons and review/comment
bodies are separate from descriptions and are not returned here. A REST commit
response's optional files/patch data is deliberately not presented as a complete
diff. These broader read contracts remain unfinished and were tracked in Issue
#20, which is now closed; local Git inspection landed in merged PR #23. See [GitHub Issues REST](https://docs.github.com/en/rest/issues/issues#get-an-issue),
[GitHub Commits REST](https://docs.github.com/en/rest/commits/commits#get-a-commit),
and [Git shallow-clone behavior](https://git-scm.com/docs/git-clone).

## Repository structure with directory/file exclusions

```bash
# Top-level files and folders of main; no clone or blob download
python gh_identity.py tree OWNER/REPO
# Two levels, with selected folders and file patterns excluded
python gh_identity.py tree OWNER/REPO --ref main --depth 2 \
  --exclude-dir vendor --exclude-dir node_modules --exclude-file '*.lock'
# All included subtrees
python gh_identity.py tree OWNER/REPO --recursive \
  --exclude-dir 'docs/generated' --exclude-file '*.png'
```

The Python API is `tree(repo, ref="main", depth=1, exclude_dirs=(),
exclude_files=(), bulk=False, transport="auto", timeout=30)`; `depth=None` means recursive.
It resolves the ref once, then reads tree metadata at that commit and the
returned subtree SHAs. The output includes commit/tree SHA, full relative paths,
kind, Git mode and object SHA. It never fetches file bodies, follows symlinks or
submodules, or invokes clone, diff or blame. No local `.git` is required.
This feature is independent of the local history inspection work in merged PR #23.

Depth 1 means root entries, depth 2 adds their direct children. Directory rows
include `expanded` to distinguish visited directories from depth boundaries.
For a complete unfiltered inventory, opt into `tree(repo, ref=SHA, depth=None, bulk=True)`
(or `tree OWNER/REPO --ref SHA --recursive --bulk`). It resolves the commit
and its root tree SHA, then requests the recursive tree once (two API calls).
The same mode/path/size validation and shared request budget apply. Truncation
remains explicit; never use an incomplete tree to prove a path absent. The
normal pruned traversal remains available for excluded/depth-limited queries.
There are no implicit exclusions. Repeated `--exclude-dir`/`--exclude-file`
options use case-sensitive Python fnmatch patterns: patterns without `/` match
a basename at any depth; patterns containing `/` match the full relative path.
Use `vendor`, not `vendor/`, to exclude that folder. These are not gitignore
rules: no negation, and fnmatch `*` can span `/` in a full-path pattern.
Directories are pruned before any subtree request. File exclusions apply to
non-directory entries, including symlinks and submodule pointers.

`complete` refers only to `scope: selected_depth_and_exclusions`, not the whole
repository. If any GitHub tree response is truncated, `complete=false` and
`truncated=true`. Malformed/duplicate entries, mismatching child identities,
cycles, permission and transport failures raise errors. Existing operation
limits cover response bytes/time; tree requests charge max_pages and all
received entries (even excluded ones) charge max_items. Limit exhaustion raises
an error rather than claiming a complete list. `excluded_entries` counts only
observed excluded entries, not unseen children of pruned directories.

Tree metadata uses the existing gh/urllib read transport. Public repository
reads support the existing anonymous HTTP fallback. GitHub's
[Git Trees API](https://docs.github.com/en/rest/git/trees#get-a-tree) documents
tree modes, non-recursive retrieval and upstream truncation.

## Actions step permalinks

```python
import gh_identity as GHI

# Pure URL construction from explicit IDs, without network calls:
url = GHI.step_url("OWNER/REPO", 20, 91, 7, line=1)

# Validate against a complete observation of the exact run attempt:
observation = GHI.jobs("OWNER/REPO", 20, attempt=2)
url = GHI.step_url_from_jobs(observation, 91, 7, line=1)
```

```bash
python gh_identity.py step-url OWNER/REPO 20 91 7 --line 1
```

The observation helper requires a unique matching job, matching run/attempt and an existing step number. It does not infer the step number from list position. The pure builder formats explicitly supplied identities; it does not establish that a job, step or log line exists. A line anchor selects the GitHub UI location, not a log API endpoint. Step links are independent of log availability. The bounded job-log API below reuses these helpers; the other read contracts remain tracked in [Issue #20](https://github.com/myon-bioinformatics/gh_identity/issues/20).

## Bounded Actions job-log text

```bash
# RUN_ID and JOB_ID are numeric; select an exact attempt explicitly.
python gh_identity.py job-log OWNER/REPO RUN_ID JOB_ID --attempt 2

# Separate the log-body cap from the whole operation's byte/time budget.
# PRIVATE_VALUE is an already-set environment variable; its value stays off argv.
python gh_identity.py job-log OWNER/REPO RUN_ID JOB_ID --attempt 2 \
  --log-bytes 500000 --max-bytes 3000000 --timeout 20 \
  --redact-env PRIVATE_VALUE
```

```python
import os
import gh_identity as GHI

observation = GHI.job_log(
    "OWNER/REPO", 20, 91,
    attempt=2,
    max_bytes=500_000,
    redact=(os.environ["PRIVATE_VALUE"],),
    transport="auto",
    timeout=20,
)
if observation["complete"]:
    # Decide where to send the sanitized text; the API creates no log file.
    text = observation["text"]
else:
    # The body exceeded max_bytes. No possibly cut secret/prefix is returned.
    assert observation["truncated"] and observation["text"] is None
```

`job_log(repo, run_id, job_id, *, attempt, max_bytes=1_000_000, redact=(),
transport="auto", timeout=30)` requires a positive explicit attempt; it never
substitutes the latest attempt. It calls the existing `run()` and `jobs()` APIs
and validates the requested repository/run/attempt, a unique job in the complete
attempt observation, matching full head SHA, and a completed job before requesting
its log. A completed job may have failed; completion does not mean a green result.
`step_urls` are produced by the existing observation helper and pure URL builder.
They identify observed steps, not byte ranges or verified log-line locations.

The `gh-identity-job-log/1` result carries repository, run ID, job ID, attempt,
head SHA, observation time, `step_urls`, and the following log fields:

| Field | Meaning |
| --- | --- |
| `complete`, `truncated` | `true`/`false` for a complete downloaded body; `false`/`true` when the local log-byte cap is exceeded. |
| `text` | Normalized, redacted text only after the entire bounded response has been received; otherwise `null`. |
| `text_sha256` | SHA-256 of the returned sanitized UTF-8 text; `null` when text is withheld. It is not a raw-log hash. |
| `bytes_read`, `limit_bytes` | Raw body bytes observed and the requested local log cap. A declared oversized Content-Length can stop the read at zero bytes; otherwise an over-limit observation may include one probe byte. This does not claim the full remote size. |
| `redirects` | Number of validated download redirects followed. Signed download URLs are not returned. |
| `transport`, `credential_source` | Body transport is `urllib`; credential source is `environment`, `gh`, or `anonymous`. |
| `redaction`, `normalization` | `redaction.applied` reports whether sanitization ran, even with zero replacement operations; normalization reports BOM/ANSI removal. These flags are false when text is withheld. |

### Transports, credentials and redirects

Run/job metadata retains the existing `auto` policy: prefer `gh`, with `urllib`
fallback for missing/unauthenticated `gh`. The log body always uses a bounded stdlib
worker so redirect, decoding and error behavior are consistent across installed
`gh` versions. Thus `--transport gh` chooses metadata/authentication behavior;
it does not switch the raw body to `gh run view --log`.

The body request first uses `GH_TOKEN`, then `GITHUB_TOKEN`. With `auto` or `gh`,
an existing CLI credential can be read using `gh auth token --hostname github.com`
over bounded pipes when no environment token is available. `auto` permits an
anonymous public request if `gh` is unavailable or unauthenticated; explicit
`gh` reports that failure. Cancellation and other CLI failures remain errors.
Explicit `urllib` never requests a CLI credential.
The worker receives credentials through stdin, not command-line arguments.

GitHub documents anonymous access to public job logs. Private repositories need
appropriate access; fine-grained tokens require Actions read permission, while
classic PATs/OAuth tokens require the `repo` scope. The job-log endpoint returns
a short-lived redirect to a plain-text download. See the
[GitHub job-log API](https://docs.github.com/en/rest/actions/workflow-jobs#download-job-logs-for-a-workflow-run)
and [gh auth token](https://cli.github.com/manual/gh_auth_token).

GHI follows at most three manual redirects, restricted to HTTPS subdomains of
`actions.githubusercontent.com` or `blob.core.windows.net`. Only the initial
GitHub API request receives Authorization; redirected requests do not inherit
it. Missing, unsafe and excessive redirects are errors. Tokens and signed URLs
are omitted from public output and error diagnostics.

### Limits, normalization and failure handling

`max_bytes`/`--log-bytes` caps the raw log body before UTF-8 decoding. An oversized
body returns a truncated observation with `text=null` and `text_sha256=null`;
it does not return a prefix, which might cut a secret before it can be recognized.
CLI exit **1** means this explicit local-limit result. The outer operation's
`--max-bytes` and `--timeout` still apply cumulatively to metadata, credential
lookup and body retrieval. Exhausting them raises `bytes_limit` or
`operation_timeout` and exits **2**. CLI exit **0** means complete sanitized text.
Network, authentication, identity and malformed/incomplete-response exceptions
also exit **2**, never an empty or truncated successful body.

Normalization removes UTF-8 BOM characters, ANSI CSI/OSC/DCS sequences and unsafe
terminal control characters, and converts CRLF/CR newlines to LF before redaction.
Redaction covers supported GitHub token patterns, the current GitHub credential,
Authorization credentials, explicit literal values, Actions `add-mask` values/words,
private-key blocks and credential-like assignments/signed URL queries. Overlapping
matches are combined before a single replacement pass. This is not a detector for every
possible secret. Supply application-specific values with `redact=(...)`; this
accepts a list or tuple of up to 100 nonempty strings, at most 65,536 UTF-8 bytes
combined. The CLI accepts repeatable `--redact-env NAME` instead of secret values
on argv. An unset or empty named variable is an argument error.

HTTP 206, Content-Range, a body shorter than its declared Content-Length, and
broken chunked responses are `incomplete_log_response`, distinct from an
intentional local cap. HTTP 401 is `authentication_required`; 403 is
`permission_or_rate_limit` unless response headers identify rate limiting;
429 is `rate_limit`; 404 is `not_found_or_inaccessible`; 410 is
`log_not_available`; and 5xx is `server_error`. See [SPEC.md](SPEC.md#bounded-job-log-contract)
for identity, redirect, encoding and response-format errors. Only UTF-8 plain
text is decoded; compressed responses and UTF-16/32 BOMs fail with
`unsupported_log_encoding`, and invalid UTF-8 is `invalid_log_encoding`.

The API/CLI does not automatically write raw logs, signed URLs or secret hashes
to files or JUnit evidence. Offline regressions use synthetic log fixtures;
routine JUnit results contain test outcomes and compact identity. Live GitHub
verification is an explicit separate operation. This addition implements only
Issue #20's job-log slice (Issue #20 is now closed; this section covers only the job-log part).

## Issue / PR labels (`labels`)

```bash
python gh_identity.py labels OWNER/REPO 144 --add priority:high --remove status:in-progress          # plan
python gh_identity.py labels OWNER/REPO 144 --add priority:high --remove status:in-progress --write  # apply
```

Intentional changes to one Issue or PR only. Without `--write` it prints the
plan (`before`, `target`, the labels it would add/remove). Only labels that
already exist in the repository can be added; an unknown name is
`rejected_missing_labels` and nothing is created. With `--write` it adds, then
removes, then reads the issue back: `verified` when the labels equal `target`,
otherwise `verification_mismatch`. Nothing to change is `already_satisfied`.
Exit `0` for `planned`, `already_satisfied` or `verified`; `1` otherwise.

## Write receipts and CLI exit codes

Comment writes require an operation marker. A successful POST alone does not
produce a verified receipt: the returned positive comment ID is read back and
its repository/issue identity, exact body (including marker), and web URL must
match. Invalid POST identity is `mutation_uncertain`; failed readback is
`verification_failed`; differing readback is `verification_mismatch`. A receipt
retains a known comment ID and successful mutation state even if verification
fails. The implementation never automatically reposts after these outcomes.

For `comment` and `variable-set`, CLI exit 0 means `planned`, `already_exists`,
or `verified`; other receipt states return 1. Argument/transport exceptions
handled by the CLI return 2. Always inspect the receipt: a nonzero exit does
not mean a write did not happen, and must not trigger a blind retry.

This covers existing comment and variable-set operations only. Variable deletion,
workflow dispatch and guarded PR merge remain separate unfinished work; they were tracked in Issue #2, which is now closed.

## Read observation validation

`jobs()` rejects malformed or duplicate job identities and rows that do not
match the requested run or explicit attempt. When no attempt is specified,
observed per-job attempts are preserved and need not all match. This keeps
partial-rerun observations usable without asserting an unrequested attempt.

`comments(last=N)` accepts nonnegative integers: zero shows no comments while
retaining the observed total; negative values, booleans and other types fail
before transport. This is an output limit, not a collection-memory limit.
Check normalization prefers GitHub's human-facing `html_url`, falling back to
`url` for pre-normalized consumer rows.


## Operation limits and transport injection

Every public network operation shares a cumulative budget across its nested
requests, pagination and gh-to-urllib fallback: 100 collection pages, 10,000
collected items, 10,000,000 response bytes and 30 seconds by default. Filtered-out
collection rows still count. Page/item limits apply to collection helpers;
response bytes and elapsed time also cover individual requests. `timeout=` sets
the outer operation deadline, rather than restarting it on each page.

```python
with GHI.operation(max_pages=20, max_items=2000, max_bytes=2000000, timeout=15):
    checks = GHI.checks_for_sha("OWNER/REPO", sha)
    comments = GHI.comments("OWNER/REPO", 9, last=5)
```

Explicit scopes share limits across multiple calls and cannot be nested. CLI
flags `--max-pages`, `--max-items`, `--max-bytes`, and `--timeout` accept the same
limits before or after the command. Counts must be positive integers; time must
be positive and finite. Budget exhaustion raises `Error` with `pages_limit`,
`items_limit`, `bytes_limit`, or `operation_timeout` (CLI exit 2), never a complete
or green partial result. Once exceeded, a budget stays failed until its scope
exits: catching the exception cannot enable another request in that scope. A
blocked follow-up write has not started and is not marked uncertain.
Existing discovery helpers retain their explicit
`truncated` result for their own smaller discovery limits. A short check response
with a valid but unmatched total is `complete=false`, `state=incomplete`;
missing, invalid, changing or exceeded totals raise `pagination_incomplete`.

The built-in transports drain bounded stdout/stderr pipes and stop their child
process on the wall deadline. urllib runs in a private Python worker so stalled
DNS or response reads can be stopped too; credentials are sent through stdin.
This requires permission to start the current Python executable and access to
the module file. The byte budget includes gh diagnostics; it limits collected
response bytes, not total interpreter memory. An interrupted mutation remains
uncertain and must not be blindly retried.

`pages(..., requester=...)` and `checks_for_sha(..., requester=...)` accept a
callable with signature `requester(method, path, *, transport, timeout)` for
existing clients and offline fixtures. Return parsed JSON to use numbered
pagination, or `GHI.Page(data, headers)` to preserve Link pagination. Explicit
headers without a next link end the collection, even on a full page. Next links
must advance one page on the same GitHub API endpoint with unchanged filters.
This retains injectable client transports without duplicating check classification.

An adapter can wrap an existing client's response as follows:

```python
def requester(method, path, *, transport, timeout):
    # Configure your client's transport to enforce this remaining timeout.
    response = client.request(method, "/" + path)
    return GHI.Page(response.data, response.headers)

checks = GHI.checks_for_sha("OWNER/REPO", sha, requester=requester)
```

Injected callables are trusted: they must bound their own I/O and allocations and
honor the supplied remaining timeout. GHI checks elapsed time and charges the
serialized payload size after they return; it cannot interrupt arbitrary Python
callbacks. Existing consumer deployment/vendor updates remain tracked in #4;
this interface and its parity fixtures provide the migration seam.

## Issues and cross-repository PR search

```bash
# Exact Issue body, state and identity (a PR number is rejected)
python gh_identity.py issue myon-bioinformatics/gh_identity 20
# Repository Issues only, excluding PRs
python gh_identity.py issues myon-bioinformatics/gh_identity --state open
# Existing repository PR discovery, now reachable from the CLI
python gh_identity.py prs myon-bioinformatics/gh_identity --state all
# Cross-repository PR search under a user account
python gh_identity.py search 'user:myon-bioinformatics is:open' --kind pr
# Organization search; use the actual organization login
python gh_identity.py search 'org:YOUR_ORG is:closed is:unmerged' --kind pr --sort created
# Issue search by labels, author, text or date
python gh_identity.py search 'user:myon-bioinformatics is:open label:bug' --kind issue --limit 50
```

Python entry points are `issue(repo, number)`, `issues(repo, state="open")`,
`pull_requests(repo, state="open")`, and
`search(query, kind="pr", sort="updated", order="desc")`. All share the existing
stdlib transport, gh preference, urllib fallback, and cumulative operation budget.
No new runtime dependency or write operation is introduced.

Search accepts GitHub search syntax, including multiple `repo:` qualifiers,
`user:`/`org:`, `is:open`/`is:closed`, `author:`, `assignee:`, `label:`,
`created:`/`updated:`, and PR-specific `is:merged`/`is:unmerged`, `draft:`,
`head:`/`base:`. GHI appends the selected `is:pr` or `is:issue`; do not supply a
contradictory kind. Search hits retain repository + number + kind + URL, so the
same number in different repositories is unambiguous. A free-text `60` is not an
exact PR-number selector; use `pr OWNER/REPO 60` for exact identity.

`--sort` selects `updated`, `created`, `comments`, or `best-match`; `--order`
selects `asc`/`desc`. Discovery `--limit` and `--page-limit` default to 100 items
and 10 pages (`max_items`/`max_pages` in Python). These are separate from the
existing cumulative `--max-items`/`--max-pages`/`--max-bytes`/`--timeout` limits.
Global limits raise errors rather than returning a successful partial result.
Issue listing counts filtered PRs against those global budgets.

Discovery output includes `complete`/`truncated`; search also retains
`total_count`, `incomplete_results`, and `scope: accessible_search_results`.
GitHub search exposes at most 1,000 results per query and may omit inaccessible
or not-yet-indexed data. `complete` only means the observed search response total
was collected without reported incompleteness, **not** complete fleet enumeration
or a transactional snapshot. Changing totals and duplicate identities fail;
short/incomplete pages and discovery limits never become complete results.
Narrow large searches using repository/date filters. Permission, rate-limit and
transport failures remain errors, not an empty successful search.

Lists/searches omit full bodies; `issue` returns the selected Issue body. PR hits
are search observations, not full PR head/base/check or mergeability evidence;
use `pr`/`observe_pr` to re-read exact current identity before subsequent work.
See the [GitHub search contract](https://docs.github.com/en/rest/search/search#search-issues-and-pull-requests).

### Full-response CLI replay

Six recorded public PR/Issue/commit REST responses are retained under
`content_snapshots` in `tests/fixtures.json` (full returned JSON text, with provenance
under `_about`). `python -m pytest tests/test_content.py -k recorded_public_content`
compares full and body-selected CLI output against their exact body strings, one
case per response (POSIX). A temporary recorded `gh` executable supplies the saved
responses; this does not certify live connectivity.
See the fixture README for capture endpoints and fresh-capture instructions.

### Saved HTML / serialized DOM body text

```sh
python gh_identity.py html-content saved-page.html \
  --selector '#issue-description' --selector '.specific-description-body'
python gh_identity.py html-content saved-dom.html \
  --selector '#selected-body' --source-kind dom
```

These selectors are illustrative: inspect the saved document and choose its
actual unique description/container identifier. Supported selectors are simple
`#id`, `.class`, or tag names, in priority order; this is not a full CSS selector
engine. The first existing candidate must be unique. Multiple matches fail,
including multiple comment bodies; missing candidates never fall back to page
text. There is deliberately no unverified GitHub layout heuristic yet.

`html_content(text, selectors, source_kind="html")` is an offline stdlib API.
It removes script/style/template/noscript and navigation/header/footer/button/SVG
subtrees, explicit hidden/aria-hidden elements and simple inline display:none or
visibility:hidden. It decodes entities, keeps link text and image alt text, inserts
block/line/table boundaries, and preserves preformatted code whitespace. CSS
selectors inside code/text are content and remain intact. It does not execute JS,
load stylesheets, calculate layout/accessibility, or certify browser-visible text.
The `dom` label means the caller supplied serialized DOM; it does not launch a
browser. Caller-chosen containers may still contain unrelated UI elements.

Output records the selected pattern, input SHA-256 and source kind, with
`visibility: structural_only` and `identity_verified: false`; a saved page alone
is not authenticated PR/Issue/commit identity evidence. Runtime does no network
access. UTF-8 input defaults to a 10 MB limit (`--input-bytes`) and nesting is
bounded. Invalid/missing/ambiguous input exits 2. The usual REST `content` command
continues returning exact Markdown/message text rather than this normalized text.

The HTML tests currently use synthetic layouts with Japanese, entities, code,
hidden elements and adjacent comments. Real GitHub HTML/DOM layout validation is
still outstanding: the capture connector converts GitHub page URLs to REST JSON.
Saving HTML once allows repeated extraction without repeat requests; fetching an
HTML page is not necessarily smaller than fetching its API representation.

### HTML / Markdown round-trip probe (`html-roundtrip`)

```sh
python gh_identity.py html-roundtrip /path/to/vendor/markdown.py
python gh_identity.py html-roundtrip /path/to/vendor/markdown.py --web-ui-module /path/to/web_ui.py
```

Looks across projects without adding a dependency: it loads the explicitly supplied,
trusted markdown module (and optionally PySaiyanWeBoo), no network. Six CSS-free HTML
examples go HTML → Markdown → HTML → Markdown. Per case: `semantic_match` (normalized
structure, links, preformatted whitespace), `markdown_stable`, and with
`--web-ui-module` `web_ui_wrapper_match`: GHI extraction is unchanged after
PySaiyanWeBoo's `render_document` wraps the fragment with inline CSS and shared
CSS/script references. One JSON object with module SHA-256 identities; exit 0 all
matched, 1 drift, 2 runner error. Python: `html_roundtrip(markdown_module, web_ui_module=None)`.
Not a byte-for-byte reversibility claim, a live GitHub layout test, or a CSS/JS check.
The plain-text `html-content` output is not the round-trip input; keep the original HTML.

Observed with mcp-toolcall-lab's locked markdown.py `c3063e0887c6eb6a531ee774793682ceff8a164d`
(2026-10-09): all cases matched except code (`<pre><code>x\n</code></pre>` gains a trailing
newline), while all six Markdown forms stabilized, which is why stability alone is
insufficient. With PySaiyanWeBoo PR #43 (`9ee0232494cb124ed24b79ef87980630bc550e31`) all six
wrapper cases matched. Both results apply to those pins; rerun with the adopted files.

Page-family regressions now model Wiki plus sidebar, file code plus controls,
PR/Issue description plus replies, commit message plus diff statistics, release
notes plus assets, and README details/code. Duplicate containers and sign-in pages
fail closed. These are deliberately synthetic, not recorded GitHub DOM selectors.
Public page text was inspected at https://github.com/obsproject/obs-studio/wiki
and https://github.com/python/cpython/blob/main/README.rst on 2026-10-09; this
confirmed the need to separate navigation/controls from content but did not supply
raw DOM compatibility evidence. Directly selecting `pre` now preserves its exact
leading/trailing newlines instead of trimming them as block boundaries.

Live-browser DOM evidence now exists for two code blocks in the public GHI
README file preview, captured once on 2026-10-09. See
`browser_dom/file-code` in `tests/fixtures.json` and `tests/test_content.py`.
The saved `outerHTML` includes actual nested GitHub syntax-highlight spans;
CLI extraction is compared exactly with the browser's recorded `innerText`.
No repeated network access is needed for replay. Scope is these two observed
file-preview fragments, not the whole page, file Code tab, or all GitHub layouts.
No login interaction was performed. This does not resolve the separate Markdown
round-trip newline drift or establish CSS/JS equivalence for arbitrary pages.

### Reproducing a page that cannot be inspected

Local rendering lives in PySaiyanWeBoo, whose Gradio + Chromium DOM integration test passed
in PR #43 at `8ff5bfb` ([CI evidence](https://github.com/myon-bioinformatics/PySaiyanWeBoo/actions/runs/37887560280)).
Save the rendered DOM there and extract it here with `html-content FILE --selector ...`.
That reproduces local rendering only, not a site's computed CSS, JavaScript state,
authentication or network restrictions, and it is no CORS workaround.

A live OBS Studio Wiki inspection on 2026-10-09 also exposed an important scope
boundary: `#wiki-body` contains the "Add a custom footer" edit affordance, while
its `.markdown-body` child contains the article. Do not infer that a body-named
ID excludes all UI. The first article paragraph DOM is rebuilt in memory by `tests/test_content.py`
(no .html file) and matched to observed browser text. Source: https://github.com/obsproject/obs-studio/wiki (public, no login).
This is a paragraph-level capture, not whole-Wiki certification. Selected `pre`
regressions cover zero, one and two trailing newlines, leading newlines, tabs,
indentation and Japanese text, independently of the Markdown converter.
The same capture also yields the four-link help sublist (`WIKI_LINKS`, rendered by `wiki_links_html()`).
Its text/order is compared after whitespace normalization, explicitly excluding
browser-generated list markers and layout spacing from that claim.

Additional live DOM probes outside GitHub (2026-10-09) are in
`browser_dom/simple-sites` in `tests/fixtures.json`. Abe Hiroshi's official top page
uses Shift_JIS (observed `document.characterSet`), legacy font/table layout and
an entry frameset referring to `menu.htm` and `top.htm`. The child heading was
captured from the observed `top.htm` reference. Browser-serialized DOM is already
Unicode; this is not evidence that the UTF-8 file CLI decodes original Shift_JIS
HTTP bytes. Frame parent markup does not include child documents; no auto-fetch
or frame traversal has been added.

TOHO's plain news heading matches browser innerText exactly. Its image-backed
main heading supplies `Moments for Life` in image alt, which innerText omits but
GHI deliberately retains. That case checks alt plus text, not identical visible
text. A visually-hidden CSS class was also observed; generic class-based hiding
cannot be inferred without styles/computed layout. These small captures validate
specific tag patterns, not complete extraction or CSS fidelity for either site.

Global-site variation: small live Google company-info and Apple accessibility DOM
captures (2026-10-09) now cover colored inline spans with U+200B zero-width spaces,
a nested card with decorative SVG, and a paragraph with NBSP and JSON-valued data
attributes. See `browser_dom/global-sites` in `tests/fixtures.json` and `tests/test_content.py`. The CLI is
exercised against saved fragments without repeat HTTP access. Google inline text
matches exactly and retains U+200B. Card/Apple comparisons explicitly normalize
whitespace: GHI collapses NBSP outside pre, so these are not byte-exact browser
innerText claims. SVG and attribute data do not leak into text. No site-specific
parser branches, cookie actions, or authentication were introduced.

### Public chat UI structural cases

ChatGPT's logged-out top page, Gemini's consent dialog and Claude's login/FAQ
surface were inspected on 2026-10-09 without accepting consent, signing in,
entering input or sending chat messages. `chat-surfaces.json` retains documented
semantic projections of observed DOM (not verbatim captures): empty textarea
placeholder/label, custom-element icons under aria-hidden, and an accordion
heading whose text is inside a button. Volatile bindings/layout classes are
removed; relevant text/attributes remain. Source state is recorded per case.

`html-content --include-controls` / `html_content(..., include_controls=True)`
opts into button text, useful for FAQ headings. The default still excludes
buttons. Explicit hidden and aria-hidden subtrees stay excluded in either mode;
`data-hidden` alone is not treated as HTML `hidden`. Input labels/placeholders
are not substituted for empty user content, and no control is activated. These
are text extraction semantics, not a DOM interaction/accessibility tree API.
The option is recorded in output. These cases establish neither authenticated
chat transcript extraction nor whole-site support.

### Browser capture ownership

Browser launch/DOM acquisition now belongs to BrowserTestKit PR #54:
https://github.com/myon-bioinformatics/BrowserTestKit/pull/54

From a BrowserTestKit checkout:

```sh
python examples/capture_browser_dom.py https://chatgpt.com/ --selector h1 --output chatgpt-dom.json
```

It reuses the kit's existing Playwright/Chromium lane and adds a local browser
fixture test. GHI owns offline selected-body extraction and GitHub resource
identity/content; it does not ship the browser launcher or require Playwright.
Recorded DOM fixtures remain here as consumer regression evidence. Gradio fixture
reproduction and conversion checks remain optional test helpers, not GHI runtime
APIs. Neither PR is merged and browser execution validation belongs to the kit CI.

### Inline visibility correction (2026-10-09)

The previous structural reader removed a subtree if *any* inline declaration
said `display:none` or `visibility:hidden`, even if a later declaration restored
it. The reader now resolves repeated declarations for each property in order;
`!important` wins over ordinary declarations, and the last declaration of equal
importance wins. Comments and semicolons within quoted strings or functions do
not become extra declarations. This limited rule follows the
[CSS cascade order](https://www.w3.org/TR/css-cascade-5/#cascade-order).

This is still structural body extraction, not browser `innerText`: `aria-hidden`
remains excluded for API compatibility even when CSS would display its text.
Image alt text remains included, and controls remain opt-in. BrowserTestKit's
page-text/capture path has a different visible-text comparison contract; do not
use equality between these APIs as proof of browser visibility. Use a recorded
browser `innerText` observation when that is the required reference.

The inline rule does not validate arbitrary CSS values, resolve custom properties,
stylesheet rules, inheritance, escapes, layout, or a descendant overriding an
ancestor's `visibility:hidden`. Unsupported values are unknown rather than a
computed-style result. No new CSS engine, dependency, transport, or browser
launcher is introduced. Regression cases exercise both candidate selection and
rendering so they cannot disagree about the corrected inline declarations.

## Local Git inspection

Read-only checkout observations now live in this standalone file, migrated from
parent `git_inspector.py` at `380d877`. Public APIs are `git_status`, `git_ls_files`,
`git_tracked_file_bytes`, `git_diff`, `git_log`, `git_log_numstat`, `git_show`, `git_blame`, `git_grep` and
`git_check_ignore`. Existing GitHub operations and `local_identity` remain separate.
`git_tracked_file_bytes(root)` sums actual sizes of tracked worktree file paths
(including file symlink targets), excludes missing files, directories and untracked
paths, and rejects a truncated inventory. It is a logical byte total, not a
filesystem allocation or Git object size.
CLI examples: `python gh_identity.py git-status --root PATH`,
`python gh_identity.py git-diff --root PATH`,
`python gh_identity.py git-blame --root PATH --path FILE`.
Each command has `--output-bytes`; record/path/count bounds remain available on
Python APIs. These local bounds are independent of GitHub pagination budgets.

The observations never fetch, stage, checkout, reset, commit or push. Git optional
locks and optional helpers are disabled; byte truncation is explicit. The checkout
configuration is trusted input, not an isolation boundary for hostile repositories.
Parent execution location does not imply parent ownership of this implementation.
A parent compatibility adapter can expose the old function names over these APIs
once its consumer lock explicitly selects this revision.

### Repository orientation (`repo-overview`)

Bounded, human-oriented summary of any local checkout, yours or another project's
(stdlib-only, `python -S`; from BrowserTestKit 61872b2d). `=== about ===`
(package.json / pyproject.toml description, README opening), key files (README, agent
notes, build/test configuration) capped at `--max-lines`, then up to `--max-files`
paths from `git_ls_files` (directory walk outside Git; dependency/cache/result
directories skipped). `--stats` adds per-extension totals; `--churn N` the top N files
by commit count (an approximation: many tiny commits outrank one rewrite). Symlinks
resolving outside ROOT are neither shown nor counted. Exit 2: ROOT is not a directory,
`--since` without `--churn`, or an `--include` glob leaving ROOT.
Python: `repo_overview(root, ...)`, `repo_overview_about`, `repo_overview_files`,
`repo_overview_stats`, `repo_overview_churn`.

```bash
python -S gh_identity.py repo-overview --stats --churn 10
python -S gh_identity.py repo-overview ../other-repo --max-lines 40 --no-files --include 'docs/*.md'
python -S gh_identity.py repo-overview --churn 10 --since '3 months ago'
```

The built-in `overview` command remains the JSON workspace summary; `repo-overview`
is the log-friendly text orientation.

## Local branch switching (`git-switch`)

```bash
python gh_identity.py git-switch [--root PATH] BRANCH [--write]      # existing local branch
python gh_identity.py git-switch [--root PATH] -c NEW_BRANCH [--write]  # create and switch
python gh_identity.py git-switch [--root PATH] - [--write]           # previous branch
```

The only local Git operation that changes the worktree. Like `comment` and
`variable-set`, it is **planned** (nothing changes) unless `--write` is given.
The receipt reports `before`, `target`, the exact `command`, and with `--write`
`after`, `mutation_status` and `verification_status` (the current branch must
equal the target; a created branch must start at the previous HEAD). Existing
branch switches use `--no-guess`, so a remote-tracking branch is never created
implicitly; a missing branch, an existing `-c` name, an invalid or option-like
name, or a previous detached position fails before any change. Local changes
that `git switch` refuses are reported as `mutation_failed`, never forced.
Exit `0` for `planned` or `verified`, otherwise `1` (`2` for invalid input).

## Work branch from a PR head or remote branch (`git-work`)

```bash
python gh_identity.py git-work [--root PATH] '#177' work/header-fix [--write]          # PR head
python gh_identity.py git-work [--root PATH] feature local-feature --upstream feature --write
```

Replaces the hand-written sequence `git fetch origin pull/N/head:...`,
`git checkout -B WORK origin/prN`, `git config branch.WORK.remote origin`,
`git config branch.WORK.merge refs/heads/WORK`. Planned unless `--write`; the
receipt lists every `command`. Steps:

1. fetch the source into an explicit remote-tracking ref
   (`#N` / `pr/N` -> `refs/remotes/origin/pr/N`, `BRANCH` -> `refs/remotes/origin/BRANCH`);
   in a shallow clone the fetch is `--depth 1` unless `--depth` is given, so history is not deepened;
2. `git switch -c WORK --no-track` at that ref (an existing WORK is refused, never reset like `-B`);
3. write `branch.WORK.remote` / `branch.WORK.merge` (UPSTREAM defaults to WORK), and add a
   fetch refspec for UPSTREAM when the clone's refspec does not cover it.

Step 3 is why this exists: in a `--depth 1 --single-branch` clone, `git branch -u
origin/X` fails ("not a branch") and, even with the config written by hand, `git
status -sb` shows no upstream after a push because the single-branch refspec maps
no tracking ref for X. Verification reads back the current branch, HEAD == the
fetched commit, and both config values. A failing fetch (e.g. a missing PR) is
`mutation_failed` with `completed_steps`. The fetch is the first network Git
command here, so it never prompts (`GIT_TERMINAL_PROMPT=0`, `GCM_INTERACTIVE=never`,
askpass disabled; default SSH uses `BatchMode=yes`) and is killed with its
transport helpers after `--fetch-timeout` seconds (default 120): a missing
credential or a stalled transfer ends as `mutation_failed`, never a hang.
Exit `0` for `planned` / `verified`,
otherwise `1` (`2` for invalid input).

### Authentication when reusing `git-work`

Only the fetch inherits authentication configuration. Local inspections and
branch/config mutations still isolate system/global Git settings and discard
process-routing and injected command-level config environment variables.
A bounded `git config --includes --null --show-scope --list` query reads the
caller's system/global configuration (including Git's normal XDG paths,
`GIT_CONFIG_GLOBAL`, `GIT_CONFIG_SYSTEM`, `GIT_CONFIG_NOSYSTEM`, and conditional
includes). Only `core.sshCommand` and `credential[.<URL>].helper`, `.username`,
and `.useHttpPath` are copied to a private temporary global config. System
entries precede global entries; repository config then retains Git's normal
higher precedence. Helper order, duplicate entries, URL matching, and empty
helper values that reset the list are preserved. Includes are resolved during
reading; no include directives or other global settings reach the fetch.
The snapshot is removed on success or failure, and is never returned/logged.

| SSH selection, highest priority first | Behavior |
| --- | --- |
| `GIT_SSH_COMMAND` | Preserve caller's command verbatim. |
| `core.sshCommand` | Repository overrides global, which overrides system. |
| `GIT_SSH` | Preserve caller's executable; no synthetic command overrides it. |
| Default `ssh` | Use `ssh -o BatchMode=yes`. |

SSH agent/config/key selection remains available through the selected SSH
program. Configure custom commands/wrappers for noninteractive operation
(e.g. OpenSSH `-o BatchMode=yes`); arbitrary wrappers are not rewritten with
OpenSSH-only flags. `GIT_TERMINAL_PROMPT=0`, `GCM_INTERACTIVE=never`,
`credential.interactive=false`, empty Git/core/SSH askpass settings, and
`SSH_ASKPASS_REQUIRE=never` disable the standard prompt paths. A custom helper
or wrapper may implement its own UI or block, but the cumulative fetch deadline
covers config discovery and transport execution. Existing process-group
termination on POSIX and bounded stdout/stderr retention remain in effect.
Git trace/curl verbosity environment variables are stripped to avoid leaking
helper commands or credentials; failures expose only generic status/timeout
messages, not remote URLs, helper values, or stderr.

Helpers and SSH commands are executable code: reuse this API only with a trusted
checkout, trusted caller environment, and trusted Git configuration. HTTPS
works with a noninteractive credential helper; `GH_TOKEN` alone does not become
a Git credential unless the selected helper uses it. Global proxy, URL rewrites,
HTTP extra headers, TLS overrides, and other non-allowlisted settings remain
isolated. If required, configure transport settings deliberately in the trusted
repository (never disable TLS verification to work around authentication).
Interactive OAuth/login, password, or key-passphrase flows must be completed
before running `git-work`; missing credentials yield `mutation_failed`.
The tests use ephemeral loopback TLS, fake credentials, and controlled helpers/
SSH wrappers, and require neither a GitHub account nor actual SSH keys/tokens.

## Where am I (`local-position`)

```bash
python gh_identity.py local-position [--root PATH]
```

Local only (no network): absolute `cwd`, the Git top level and `cwd` relative
to it, the checkout HEAD (`sha`, branch or detached, commit time, subject),
staged / unstaged / untracked counts, and the GitHub `owner/name` of `origin`.
The remote URL itself is never printed, so credentials or proxy addresses in it
cannot leak; a non-GitHub remote reports `not_github`. Outside a checkout,
`git` is `null` with `not_a_checkout` (or `no_commit` before the first commit).
Those two come only from an explicit Git answer; a missing `git`, a permission
error or a broken `.git` is `git_error` with a short `detail`, never an absence.

## Subtree split, read-only (`subtree-split`)

```bash
python gh_identity.py subtree-split --prefix DIR [--revision REV] [--root PATH] [--timeout SECONDS]
```

Runs `git subtree split -q --prefix=DIR <sha>` and returns
`{"schema":"gh-identity-subtree-split/1","prefix","source","sha","reason","write":false}`.
`sha` is the commit whose history contains only `DIR` (e.g. as the start of a new
repository). No `--write` is needed: `--branch`, `--rejoin`, `--onto` and
`--annotate` are never passed, so no ref is created or moved and the current
branch gets no commit (only new objects are added to the object database; the
`.git/subtree-cache/<pid>` scratch directory git-subtree leaves behind is removed).
If a successful `git subtree split` returns a stale SHA, its root tree is rejected
and a temporary local clone runs `filter-branch --subdirectory-filter` instead.
The resulting objects are imported with `fetch --no-write-fetch-head`: refs,
HEAD, index, working tree and `FETCH_HEAD` are preserved. The returned SHA is
unreferenced and may be pruned by Git GC; publish it or create a ref to retain it.
`method`, `warning`, `fallback_used` and `fallback_elapsed_seconds` expose recovery
and its cost. Recovery copies and filters the repository, so it can be expensive;
split and recovery share the specified timeout budget. No network fetch occurs.
Use `subtree-sync` below for guarded push/pull.
`DIR` must be a relative path inside the repository (no absolute path, `..`,
`.git` or leading `-`); `REV` is resolved to a SHA first. A missing directory is
`reason: "prefix_not_found"`; if the contrib `git subtree` command is not
installed, `reason: "subtree_unavailable"` (sha `null`).

## Subtree sync status (`subtree-sync-status`)

```bash
python gh_identity.py subtree-sync-status --root MONOREPO --prefix DIR --other-root SPLIT_CHECKOUT \
  [--other-ref main] [--revision REV] [--other-only-path GLOB ...]
```

Local inspection with the same object-only recovery and metadata preservation
as `subtree-split`. `trees_match` compares content; `history_related` independently
checks ancestry or an import trailer naming a commit in the compared child's
history (including squash imports). An old trailer for another child is not
evidence of a connection. Both checks use the requested revision.
`state` is `in_sync`, `monorepo_ahead`, `other_ahead`, `diverged`, `unrelated`,
or `subtree_add_required` (equal trees with unrelated histories). Commit counts,
bounded lists and SHA membership fields retain their actual values even when
trees match. `split_method`, `split_warning`, `fallback_used` and
`fallback_elapsed_seconds` report split recovery. Commits of the other side that only touch `--other-only-path` files
(e.g. `pyproject.toml`, `uv.lock`) are reported as `other_only_ignored`.

## Sync provenance (`sync-provenance`)

```bash
python gh_identity.py sync-provenance --root MONOREPO --prefix DIR --other-root SPLIT_CHECKOUT \
  [--direction push|pull] [--squash] [--output-dir DIR]
python gh_identity.py sync-provenance --root SPLIT_CHECKOUT --verify COMMIT [--monorepo-root MONOREPO]
```

Records which monorepo SHA and split SHA a sync came from
(`gh-identity-sync-provenance/1`), preserves `state`, `trees_match` and
`history_related`, and suggests the commit trailer
`Subtree-Split: <monorepo_sha> <split_sha> <prefix>`. `--output-dir` writes
`sync-provenance.json`. `--verify` reads the trailers of `COMMIT`; with
`--monorepo-root` the split is recomputed from the recorded SHA and must match
(`no_trailer` / `mismatch` otherwise). Nothing is committed.

## Subtree sync, explicit write (`subtree-sync`)

```bash
python gh_identity.py subtree-sync --prefix DIR --remote URL --branch B --direction push|pull [--squash] [-m MSG] [--write]
```

Push sends the validated split SHA directly with
`git push --force-with-lease=refs/heads/BRANCH: -- REMOTE SHA:refs/heads/BRANCH`.
The empty lease means BRANCH must still be absent on the remote, so a branch
created by someone else between the check and the push makes the push fail,
even when it would be a fast-forward. Pull uses `git subtree pull`.
`git subtree push` is never used because it would recompute an unchecked split.
Without `--write` it is plan-only:
it prints the git command, the split SHA (push) or remote tip (pull) and the
`Subtree-Split: <monorepo_sha> <split_sha> <prefix>` provenance, and changes
no remote refs. Planning leaves refs, index, work tree and `FETCH_HEAD`
unchanged; the split still writes unreferenced commit objects (as
`git subtree split` does), and the ancestry / child-only-path guards fetch the
remote only inside a temporary clone. Immediately before
push, the split tree is checked again; a mismatch aborts before any push.
`--write` runs the command and then verifies it (pushed branch equals the
split SHA; pulled tip reachable from HEAD, or recorded as `git-subtree-split:` with
`--squash`). Pull also reports whether the pulled tip carries a valid
`Subtree-Split:` trailer (recomputed against this checkout).

Push only creates a **new** branch on the remote: `main`/`master`, the remote
default branch and existing branches are refused. Pull needs a clean checkout on a
branch and a prefix that was added with `git subtree add`. `--squash` applies to
pull only. Arguments are validated before checking that `git subtree` is installed;
when it is missing the error is `subtree_unavailable`. Remotes must be
`https://`, `file://` or an absolute path without credentials; network git uses your
own git credential configuration (gh_identity never reads or passes tokens).
Leftover `.git/subtree-cache` entries created by the call are removed.

## Split preflight (`split-preflight`)

```bash
python gh_identity.py split-preflight --root MONOREPO --prefix DIR [--revision REV]
```

Read-only checklist before splitting `DIR` into its own repository, all read
from `REV` (not the working tree): split SHA and history size, imports and
path / `sys.path` / config references into `DIR` from the rest of the
repository (`inbound_refs`, with file and line), references from `DIR` to the
rest (`outbound_refs`), third-party imports inside `DIR`, and `checks` with an
overall `ok`. Imports are parsed with `ast`, never executed.

## Vendored files (`vendor-lock-check`, `vendor-lock-verify-remote`, `vendor-plan`, `vendor-matrix`)

All read-only; nothing is placed, updated or committed. `vendor-rules.json`,
`parent-pr.ref.json` and the other parent-repository files named below are
parent inputs, read from the parent checkout or API; they are not stored in this repository.

```bash
python gh_identity.py vendor-lock-check [--root .] [--lock vendor.lock.json] [--rules vendor-rules.json]
python gh_identity.py vendor-lock-verify-remote [--root .] [--lock vendor.lock.json] [--upstream]
python gh_identity.py vendor-plan [--root .] [--rules vendor-rules.json] --candidate OWNER/REPO:PATH@SHA [...]
python gh_identity.py vendor-matrix OWNER [--repos a,b,c] [--lock-path vendor.lock.json ...]
```

- The lock is `vendor-lock/1`, validated exactly like Ironmate `vendor/vendor_sync.py`
  (`repository, ref, commit, source, destination, blob_sha, sha256`).
- `vendor-lock-check` also reports a `parent_ref` section for
  `templates/parent-pr.ref.json` (or the root copy): schema, 40-hex non-zero
  commit, repository_id and pull_number. Missing is allowed unless
  `--parent-ref` is given; invalid fails the check. For repository+commit pins
  without PR metadata, the library helpers `public_github_branch_head`,
  `public_github_raw_bytes`, and `public_github_repository_check` read the
  public Atom feed and `raw.githubusercontent.com` (no token).
- `vendor-lock-check` hashes each destination: `ok`, `missing`,
  `digest_mismatch`, `header_modified` (only leading `#` lines were added, which
  breaks byte identity), `symlink`, and `unlocked` files under the vendor roots.
  With rules, destinations must match the layout and `ref` must be the commit.
- `vendor-lock-verify-remote` reads `repository@commit:source` through
  `raw.githubusercontent.com` for pinned commits with the default `auto`
  transport, otherwise the contents / git blobs API, and compares both digests.
  Explicit `gh`/`urllib` transports, `request_stub`, and a replaced `request`
  always use the API path. Public raw failures fall back to that same API path.
  `--upstream` adds the
  latest upstream commit touching the source (information only);
  `--first-parent` requires the pin to be on the source default-branch
  first-parent history (PR-intermediate commits fail);
  `--check-parent-ref` checks that `parent-pr.ref.json`'s commit equals the
  PR's `merge_commit_sha` (merged into the default branch) or `head.sha`
  (open) and that `repository_id` matches.
- `vendor-plan` decides `place` or `skip` in a fixed order: pinned 40-hex
  commit, deny list, upstream exists, standard library only, no relative
  imports (single file), imported by this project, LICENSE sidecar, then the
  destination from the layout or an override with a reason.
  When the LICENSE sidecar exists the decision also carries `license_spdx`,
  the SPDX id GitHub detects at that commit (`NOASSERTION` = unrecognised,
  `null` = could not be read); it informs, it never changes `place`/`skip`.
- `vendor-matrix` reads every repository's lock (default branch) and reports
  edges, placement roots per consumer, and `pin_mismatch` (one upstream source
  pinned at different commits).

`vendor-rules/1` (all fields optional except `schema`; defaults shown):

```json
{"schema": "vendor-rules/1",
 "root": "vendor",
 "require": {"stdlib_only": true, "single_file": true, "imported_by_project": true,
             "pinned_commit": true, "license_sidecar": true, "unmodified_bytes": true},
 "layout": {"module": "{root}/{basename}", "license": "{root}/{repo}-LICENSE"},
 "deny_sources": [],
 "overrides": [{"repository": "OWNER/REPO", "source": "PATH", "destination": "PATH", "reason": "why"}]}
```

## Files named after each repository (`repo-name-files`)

```bash
python gh_identity.py repo-name-files OWNER [--repos a,b] [--parent OWNER/REPO] [--parent-ref main] \
  [--include-forks] [--no-raw]
```

Read-only: search, existence checks and fetches only (no bundling, no writes).
Targets are the owner's public, non-archived, non-fork repositories (same
listing as `duplicate-files`). For each repository the candidate names are the
repository name as written, lowercased, with `-`/`.` replaced by `_`, and that
lowercased, crossed with `.py`, `.js`, `.mjs`, `.sh`, `.dart`; the top level is
checked first, then `src/<pkg>/`. Existence comes from one recursive tree read
of the default branch. Each hit reports its `raw.githubusercontent.com` URL at the
default branch (`raw_url`) and at the commit whose tree was read (`raw_commit_url`),
the fetch status, the tree blob SHA and whether the fetched bytes match it; the
bytes themselves are fetched at that commit, so `raw_commit_url` keeps pointing at
exactly what was checked after the branch moves. Python hits get a static `ast` import classification (`stdlib` via
`sys.stdlib_module_names`, `local` when the module exists next to the file, at
the top level or under `src/`, otherwise `external`).

The parent (`--parent`, default `OWNER/OWNER`) is read at one resolved commit:
`vendor-catalog.json` (an entry without `source` means `<repo>.py`),
`vendor-consumers.json` and `child-heads.json`. Consumption also comes from every
`vendor.lock.json` in every scanned tree, nested ones included; files with the
same name but another schema are listed in `other_lock_schemas`. Flags per
repository:

- `unregistered_source`: a hit that has no catalog entry
- `catalog_default_mismatch`: a catalog entry without `source` whose `<repo>.py` is not in the tree
- `consumed_uncatalogued`: a `.py/.js/.mjs/.sh/.dart` file of this repository that is locked or registered by a consumer but not catalogued
- `fleet_missing`: not in `child-heads.json` (the parent itself is exempt)
- `needs_bundle`: a Python hit with local, relative or external imports (a Python
  hit whose bytes were not fetched or did not match the blob reports
  `needs_bundle: null`, not `false`)

With `--repos`, consumption is only collected from the listed repositories. The
exit code is 0 only when every tree, lock and parent file was read, every raw fetch
that was attempted succeeded and matched its blob (failures are listed in
`raw_errors`), and nothing was truncated or redacted. `--no-raw` skips the
fetches, so it does not affect the exit code.

## Duplicate files across repositories (`duplicate-files`)

```bash
python gh_identity.py duplicate-files --owner OWNER [--repos a,b] [--ignore GLOB ...] [--no-default-ignore] \
  [--include-forks] [--min-repos 2] [--markdown [--top 30]]
```

Read-only. Repositories are always listed through the API for the user
(`users/OWNER/repos?type=owner`, so organization repositories are excluded) and
filtered explicitly: `visibility == public`, `archived == false`, forks
excluded unless `--include-forks`. Non-public names, including failures to
read them, are counted as `redacted` and never printed. `--repos` overrides
the list. `--heads child-heads.json` scans the recorded main SHAs. Each default
branch tree is read once (no blobs), files are grouped by basename (common
names such as `README.md`, `LICENSE`, `__init__.py`, `conftest.py`,
`pyproject.toml`, `.gitignore`, images and workflow names are ignored by
default), and for each copy:

- `provenance`: the `vendor-lock/1` entry whose `destination` is the file
  (`repository`, `source`, `commit`, `lock_blob_sha`), otherwise `null`;
- `origin` / `consumers`: some scanned lock points to this file;
- `stale`: the pinned blob differs from the upstream file on its default
  branch (`null` when the upstream was not scanned);
- `matches_lock`: the copy still has the pinned blob.

Groups carry `warnings` (`content_differs`, `unknown_provenance`, `stale_pin`,
`modified_after_lock`); `counts` summarizes null provenance and stale pins. `--markdown` prints a
summary table of the top groups for `$GITHUB_STEP_SUMMARY`.
`enrollment-progress --owner OWNER` reports, for each public consumer, whether
`provider:source` (default `myon-bioinformatics/gh_identity:gh_identity.py`) is
in its vendor lock, the pin, whether it is stale, and whether the pin is on the
provider's first-parent history.
`subtree-sync-status --mainline main` also reports `source_on_first_parent`.
`vendor-lock-check` and `vendor-lock-verify-remote` also accept `--ci-check`
(exit 1 unless ok; with `--upstream`, also when upstream moved) and
`--markdown` (a table for `$GITHUB_STEP_SUMMARY`).

## Pin audit (`pin-audit`)

```bash
python gh_identity.py pin-audit [--root .] [--json GLOB ...] [--only OWNER] [--repo OWNER/REPO ...] \
  [--require-merge-commit] [--include-markdown] [--remote-base https://github.com/] [--text]
```

Read-only. Collects commit pins from workflow `uses: OWNER/REPO@sha` and
checkout `repository:`+`ref:`, and from JSON objects with `repository`+`commit`
(vendor.lock.json, parent-pr.ref.json, child-heads.json, publication.json).
Each distinct (repository, commit) is checked with the same credential-free
exact git path as `first-parent --exact` (one first-parent walk per repository,
not a second walker): a temporary bare repository fetches the default branch
with `--filter=blob:none` (full history, no file contents — a shallow fetch
cannot prove ancestry). Parent count is `git cat-file -p` on that repository.
Every result includes `parent_count` and `kind`: `merge` (2 or more parents),
`single` (one parent), `root` (zero), or `unknown`.

States:

* `ok`        on the default-branch first-parent line (`+N` since the pin);
* `not_final` merged, but a PR head was pinned — `final` is the merge commit to pin;
* `drift`     pinned source files differ between the pin and the default-branch tip;
* `not_merge` only with `--require-merge-commit`: the pin is on the first-parent line but `parent_count < 2` (a squash or other single-parent commit, or the root);
* `unknown_parents` only with `--require-merge-commit`: the pin is on the first-parent line but the parent count could not be read (for example `git cat-file -p` failed). This is not ok. Without the flag, an unknown parent count stays `ok` or `drift`;
* `unmerged`  not reachable from the default branch;
* `unavailable` the remote could not be read without credentials (name redacted).

`--require-merge-commit` does not change the default. Without it, a squash-style
single-parent commit on the first-parent line is still `ok` or `drift`.
`--repo OWNER/REPO` (repeatable) limits the audit to those repositories. Values
are stripped; a blank value is unset and ignored. `--only OWNER` still filters
by owner and combines with `--repo`.

`--include-markdown` also reads `README.md` (checkout root only) and
`docs/**/*.md`. Nothing else is markdown, and `.github/workflows` is never read
by this rule, so action `uses:` SHAs stay on the workflow scanner only. Hex is
lowercase, 40 digits, the same as every other pin. The exact match is:

1. Explicit pin: a standalone plausible `OWNER/REPO@` plus 40 hex digits,
   including inside a fenced block or inline code. The token must not continue
   a longer path (`prefix/OWNER/REPO@…` does not match). A trailing `.git` on
   the repo name is stripped.
2. Qualified SHA: any other standalone 40-hex token **outside** a fence or
   inline code. A bare `OWNER/REPO` qualifies a SHA only on the same line, so a
   checksum on the next line is not a pin. A `github.com/OWNER/REPO` URL
   (optional `http://` or `https://`, optional `www.`) also qualifies the
   immediately previous or next line.
   URLs whose path continues `/issues/`, `/pull/`, `/pulls/`, or
   `/discussions/` are not qualifiers. The nearest allowed qualifier wins:
   same line beats a neighbor; equal distance breaks toward the earlier line,
   then the earlier column. A blank line is a real line and breaks adjacency.

A name is plausible when it is a GitHub owner and repository (no `.`, `..`,
extra slash, or trailing `.git`) and neither segment is a common prose or
directory word (`and`, `or`, `docs`, …), and the repository is not a file name
with a documentation, data, or image extension (`guide.md`). The all-zero SHA,
a bare 40-hex string in prose, uppercase hex, and a longer hex run are not pins.
A name that fails the GitHub owner/repo check is dropped before it is joined
onto a git remote.

Exit 0 when every pin is `ok`, 1 when a pin needs attention (`not_merge` and `unknown_parents` included),
and 2 for input errors. Malformed or unreadable selected JSON fails with its
checkout-relative filename; unrelated JSON is ignored and valid inputs with no
pins succeed. A selected markdown file that cannot be decoded fails the same way.
Generic: any repository. Parent-specific
lock / catalog / materialize / auto-fix stay in the parent `vendor_sync.py`.

日本語の要点: `pin-audit` は読み取り専用です。各結果に `parent_count` と `kind`
（`merge` / `single` / `root` / `unknown`）が付きます。`--require-merge-commit`
を付けたとき、first-parent 上で親が 2 未満なら `not_merge`、親の数が読めなければ
`unknown_parents` になり、どちらも終了コード 1 です。付けなければ親の数が不明でも
従来どおり `ok` または `drift` です。`--include-markdown` はルートの `README.md` と
`docs/**/*.md` だけを見ます。コードフェンスとインラインコードでは
`OWNER/REPO@40桁` だけを取り、地の文の SHA は GitHub の名前として尤もらしい
`OWNER/REPO` か `github.com/OWNER/REPO`（`/issues/` と `/pull/` は除く）が
同じ行か隣の行にあるときだけです。`and/or` や `docs/guide.md`、40 個の `0` は
取りません。`.` や `..` を含む名前は git の remote に渡しません。

## GitHub identity (`repo-identity`, `owner-repositories`, `pr-identity`, `commit-pulls`, `first-parent`)

```bash
python gh_identity.py repo-identity OWNER/REPO
python gh_identity.py owner-repositories OWNER [--kind auto|user|org] [--include-forks] [--include-archived]
python gh_identity.py pr-identity OWNER/REPO NUMBER
python gh_identity.py commit-pulls OWNER/REPO SHA
python gh_identity.py first-parent OWNER/REPO SHA [--exact] [--branch main]
python gh_identity.py commit-classify OWNER/REPO SHA [--branch main] [--exact] [--text]
```

Read-only, generic (no hard-coded repository names). Public archived repositories
are returned with `archived: true`; non-public repositories are
rejected (`not_public`) or omitted from lists. `owner-repositories` fetches at
most `max_pages` pages and reports `complete` / `pages_fetched` / `truncated_reason`. `first-parent --exact` uses a
temporary bare fetch with `--filter=blob:none` and disabled credential helpers
(same method as `pin-audit`); without `--exact` the commits API is used and may
return `null` when history is longer than the page budget. Tests can replace the
HTTP layer with `with gh_identity.request_stub(handler): ...`.

Library use: paginated functions (`pages`, `pages_bounded`, `list_owner_repositories`,
`commit_pulls`, ...) open a default `operation()` budget when called outside one,
and reuse the caller's budget when inside one. `first_parent_check(..., exact=True)`
accepts `remote=` (full URL or absolute path; URLs with credentials are rejected)
and `git_runner(args, cwd) -> (returncode, stdout)` so callers can run git with their
own sanitized subprocess or an offline double. Arguments always start with
`-c credential.helper= -c core.askPass= -c http.extraHeader=`; no token is ever passed to git.
`pin-audit` uses that same exact-git session for its one first-parent walk.

`commit-classify` composes `first_parent_check` and `commit_pulls` (it does not
walk history itself). JSON is sorted and stable. Fields: `repository`, `sha`,
`branch`, `on_first_parent` (`null` when the API walk is truncated), `parent_count`,
`kind` (`merge` for 2+ parents, `squash_or_single` for one, `root` for zero,
`unknown` otherwise), and `pulls` sorted by number. Each pull has `number`,
`state`, `is_merge_commit` (`sha == merge_commit_sha`), `is_head` (`sha == head_sha`),
and `base_ref`. `--exact` uses `git cat-file -p` for the parent count; without it
the commits API is used. Text inputs are stripped; a blank `--branch` is unset
and the default branch is used. `--text` prints one block instead of JSON.

日本語: `commit-classify` は first-parent 判定と、そのコミットに紐づく PR を
まとめて返します。履歴の歩き方は `first-parent` の API / `--exact` の二通りだけで、
別の walker は作りません。親の数は `--exact` なら `git cat-file`、それ以外は API です。

## Repository metadata (`repo-metadata`)

```bash
python gh_identity.py repo-metadata --repository OWNER/NAME [--root PATH] [--source-sha SHA] \
  [--expected-sha SHA] [--output-dir DIR]                       # minimal v2
python gh_identity.py repo-metadata --repository OWNER/NAME --format v1 \
  [--tool python --tool git ...] [--expected-sha SHA] [--output-dir DIR]   # Ironmate v1 compatible
```

`head` is always the commit actually checked out at `--root`
(`git rev-parse HEAD`), never `GITHUB_SHA`. `--source-sha` (for example a PR
head) is recorded separately under `source`. `--expected-sha` fails with exit
`2` before anything is written. `--output-dir` writes `repository-metadata.json`
(pretty) and `.jsonl` (one line). Sizes, tool versions and app build data are
not part of v2. Details, field rules and the Flutter migration path:
[docs/repository-metadata.md](docs/repository-metadata.md).

## Workflow-scoped run discovery (PR #28)

```bash
python gh_identity.py workflow-runs OWNER/REPO .github/workflows/ci.yml --branch main --event push --page-size 50 --page-limit 3
python gh_identity.py workflow-runs OWNER/REPO 12345 --start-page 4 --limit 50
```

`workflow_run_discovery(repo, workflow_id, *, branch=None, head_sha=None, event=None, max_items=100, max_pages=10, page_size=100, start_page=1)` provides workflow-specific runs. JSON reports `complete`, `truncated`, `limit_reason` and `next_page`/`next_offset`. `next_page` is a page-level continuation, a page-and-offset continuation. Pass both `--start-page` and `--start-offset` to resume within a page without skipping entries. Repeated requests can observe a changed run listing.

For time-scoped automatic observations, `created_from` and `created_before` (CLI `--created-from`, `--created-before`) accept two ordered offset-aware whole-second timestamps. The API uses GitHub's `created` range; the local result is half-open `[from, before)` and records normalized UTC bounds in `filters`. Returned creation times and requested workflow/branch/event/head must agree. The bounded query requires a stable `total_count` and matching raw coverage before it claims completeness; the 1,000-result GitHub search cap remains incomplete (`search_cap`, no continuation). A narrower window is required, not more pages. This does not prove schedule delivery or identify its cron occurrence, and repeated calls are not an immutable snapshot. See [GitHub REST workflow runs](https://docs.github.com/en/rest/actions/workflow-runs#list-workflow-runs-for-a-workflow).


Resume note: the CLI accepts `--start-offset N` together with `--start-page N`. A continuation is positional, not an immutable snapshot; newly inserted or deleted workflow runs may shift pages. Byte/time budget errors remain fail-closed and do not promise partial output.

## Same-head gates: runs, checks and PR staleness

Read-only gates for "is this exact head green?". Exit code is `0` only when the
observation is complete and green, `1` when it is pending, failed, missing,
incomplete or stale, and `2` for invalid input.

```bash
python gh_identity.py head-runs OWNER/REPO HEAD_SHA [--event pull_request] [--limit 100] [--page-limit 10]
python gh_identity.py checks OWNER/REPO HEAD_SHA [--min-checks 1]
python gh_identity.py observe-pr OWNER/REPO NUMBER [--min-checks 1]
```

- `head-runs` lists every workflow run for one head (with workflow `name`),
  filtered by the API (`head_sha`, `event`) and re-verified client-side; it
  reports `state` (`green` / `pending` / `failed` / `missing` / `incomplete`)
  and `by_conclusion`.
- `head-runs --exclude-event dynamic` leaves out non-CI runs such as Copilot
  code review (event `dynamic`); the default is unchanged and the output reports
  `excluded_count` and `filters.exclude_events`.
- `checks` is the CLI for `checks_for_sha`; its summary now includes
  `by_conclusion`.
- `observe-pr` reads the PR head, its checks, conversation and reviews, then
  re-reads the head; `stale` is true if the head moved meanwhile.
- `workflow-runs --head-sha` now sends `head_sha` to the API as well, so a
  busy repository no longer pages until `bytes_limit` before finding the head.

## Check-run digest across heads (`checks --text`)

```bash
python gh_identity.py checks OWNER/REPO SHA [SHA ...] --text
```

```text
e0bbec5fc298 failed 31 failure=2 success=29
      1 completed failure e2e (webkit)
      1 completed failure python
782babef2fed pending 31 in_progress=3 success=28
      3 in_progress - e2e
```

One header per SHA (state, count, `by_conclusion`), then only checks that need
attention (not `success` / `skipped` / `neutral`), collapsed `uniq -c`-style by
status, conclusion and name, in-progress first. Up to 20 SHAs; several SHAs
return `gh-identity-checks-list/1` whose `state` is the first non-green one.
The exit code stays a gate: `0` only when every SHA is green.

## Lists as lines and arbitrary reads (`prs` / `issues --text`, `get`)

```bash
python gh_identity.py prs OWNER/REPO --state open --text      # #N state [draft] head_ref title
python gh_identity.py issues OWNER/REPO --state all --text    # #N state [labels] title
python gh_identity.py get repos/OWNER/REPO/pulls -q state=open -q per_page=5 \
  --pick number --pick head.ref --pick title --text
python gh_identity.py get repos/OWNER/REPO/commits/SHA/check-runs -q per_page=100 \
  --pick status --pick conclusion --pick name --text
```

`get` is a read-only GET for endpoints without a dedicated command, the
equivalent of `gh api 'PATH?k=v' --jq ...`. Query options go through `-q KEY=VALUE`
(URL-encoded); a query string or `..` in the path, a leading `/`, or a path outside
`repos/` `users/` `orgs/` is invalid input. `--pick` keeps dotted fields of each
item (a `check_runs` / `workflow_runs` / `items` / `jobs` / `artifacts` wrapper is
unwrapped); `--text` prints one space-separated line per item, `-` for missing.
The global byte/time budgets apply.

## Compact PR status (`pr-status`)

```bash
python gh_identity.py pr-status OWNER/REPO NUMBER [--text] [--last 3] [--exclude-event EVENT ...]
python gh_identity.py pr-status OWNER/REPO 145 169 OTHER/REPO 12 --text   # several, across repositories
python gh_identity.py pr-status OWNER/REPO#169 OTHER/REPO#12 --text        # explicit form
```

Up to 20 targets. A bare number belongs to the last `OWNER/REPO` given. Each
number may be a PR (full status below) or an Issue (state, title, `updated_at`
and the latest comments). One target prints that item; several print
`gh-identity-status-list/1` with `items`, where a failing target becomes
`{"error": ...}` instead of hiding the others.
Every item carries its `labels` (sorted names), so a labelling scheme such as
`status:*` / `priority:*` / `type:*` can be read back across repositories.

One look at a PR's current head: PR state (`draft`, `merged`,
`mergeable_state`, head/base), the head's workflow runs (Copilot's `dynamic`
runs are counted in `excluded_count`, not listed; pass `--exclude-event` to
change), the check-run summary with only the checks that need attention
(not `success` / `skipped` / `neutral`), and the latest `--last` (0-20)
conversation comments and reviews as 240-character previews with URLs.
`--text` prints the same as short lines. This is an observation (exit `0`),
not a gate: use `checks` or `wait-checks` to gate.
## Waiting for checks with progress (`wait-checks`)

```bash
python gh_identity.py wait-checks OWNER/REPO SHA [--interval 60] [--wait-timeout 900] \
  [--min-checks N] [--ignore-check copilot-pull-request-reviewer]
```

Polls the check-runs of one SHA (the first poll is immediate, then every
`--interval` seconds, 5-600) until the state is `green` or `failed`, or until
`--wait-timeout` (max 3600). Each poll is its own bounded operation; the global
`--timeout` bounds one poll. Progress goes to stderr, one block per poll:

```text
[0s] pending in_progress=2 success=17
  waiting (2): Python pytest oracles, runtime-browser
[60s] pending in_progress=1 success=18
  Python pytest oracles: in_progress -> success
  waiting (1): runtime-browser
```

stdout is one JSON object (`gh-identity-wait-checks/1`) with the final check
summary plus `initial` and `final` snapshots, every per-check `transitions`
entry (`from` -> `to`, with `at_seconds`; a check that appears later starts
from `absent`), `ignored`, `failed_checks`, `polls` and `timed_out`.

- A completed failure ends the wait at once (`failed`): the SHA cannot turn green.
- `--ignore-check NAME` drops a check before judging (it is still listed in `ignored`).
- Use `--min-checks` with the expected number of checks, counting ignored ones:
  right after a push only a few checks may exist, and those alone can already be
  all green. Ignored checks that are present are subtracted before judging.
- Exit `0` only for `green`; `1` for `failed`, `pending` at timeout or incomplete; `2` for invalid input.

## Run artifacts: listing and one bounded member

```bash
python gh_identity.py artifacts OWNER/REPO RUN_ID
python gh_identity.py artifact-file OWNER/REPO ARTIFACT_ID MEMBER [--file-bytes 10000000]
```

- `artifacts` lists a run's artifacts (`artifact_id`, `name`, `size_in_bytes`,
  `expired`, `digest`, `head_sha`) and fails with `artifact_identity_mismatch`
  if a row belongs to another run.
- `artifact-file` downloads the artifact zip through the same bounded worker as
  `job-log` (allow-listed storage redirects, no credentials sent to storage,
  byte cap), then returns one exact member with `sha256`, `size`, the artifact's
  `run_id`/`head_sha`, and `text` when it is UTF-8. A member whose declared or
  actual size exceeds the cap is reported `truncated` and never expanded.
- Exit `0` only when the listing or member read is complete.

Use `--format base64` to pipe a new binary member to the parent's
`gh_ops.py commit-files --stdin-json`. Use `--format blob-sha` when the same bytes
are already in the destination branch tree. Both modes read the artifact ZIP once
to identify the member. The SHA mode emits just the destination path and Git blob
ID. With a previously recorded blob SHA you can pass that row to the parent
directly and skip the artifact download. An incomplete member produces no row.

```sh
python -S gh_identity.py artifact-file OWNER/REPO 123 evidence/output.pptx --format base64 --path docs/report.pptx |
  python -S gh_ops.py commit-files OWNER/REPO --branch reports --stdin-json --message "Publish report"
```

The example produces a plan. Append `--write` to the second command to apply it.


Example (verify a route receipt from a Refactor smoke run):

```bash
A=$(python gh_identity.py artifacts OWNER/REPO RUN_ID | python -c "import json,sys;print([a['artifact_id'] for a in json.load(sys.stdin)['artifacts'] if a['name']=='junit-flutter-refactor'][0])")
python gh_identity.py artifact-file OWNER/REPO "$A" route-verification.json | python -c "import json,sys;d=json.load(sys.stdin);print(d['head_sha'],d['sha256']);print(d['text'])"
```

## Repositories of any account (`repo`, `releases`, `capabilities --rate-limit`)

Facts to check before depending on a repository that is not yours. Read-only.

```bash
python gh_identity.py repo OWNER/REPO --text                  # licence (SPDX), stars, forks, language, last push
python gh_identity.py repo OWNER/REPO --include health --text # is it alive?
python gh_identity.py repo OWNER/REPO --include all           # every section, JSON
python gh_identity.py releases OWNER/REPO --limit 5 --text    # newest releases (assets) and tags
python gh_identity.py capabilities --rate-limit               # API quota: remaining, reset
```

```text
📦 up/lib  ⭐ 120  🍴 9  📄 MIT  🗣 Python  🕒 2026-11-07
💓 active · push 3d · release v1.4.0 40d · CI green · issues 3
🧩 Python 90.0% · Shell 10.0%
👥 2  alice(50)
📑 71%  contributing ✗ license ✓ readme ✓
🏷️ v1.4.0 (2026-10-01) · tags 1
```

`repo` reads one `GET repos/OWNER/REPO` and reports, besides the identity keys it always
had: `license` (SPDX id; `NOASSERTION` means GitHub found a licence file it could not
identify, `null` means none), `license_name`, `stars`, `forks`, `watchers`, `open_issues`
(GitHub counts open pull requests in it), `topics`, `language`, `description`, `homepage`,
`size_kb`, `created_at`, `updated_at`, `pushed_at`, `fork`, `parent`, `template`,
`disabled`, `owner_type`. A count GitHub did not send is `null`, never zero.

`--include SECTION` (repeatable, or `all`) adds sections that cost extra requests:

| Section | Adds | Requests |
| --- | --- | --- |
| `health` | `status` (`archived`, `disabled`, `stale`, `active`, `unknown`), days since the last push and the newest release, CI state of the default-branch head (`none` when it has no checks) | 4+ |
| `fork-diff` | commits the fork's default branch is ahead of / behind its parent's | 1 (0 when not a fork) |
| `languages` | bytes and percent per language | 1 |
| `contributors` | count (anonymous included, bounded to 500) and the top five accounts; anonymous names and e-mails are never printed | 1–5 |
| `community` | GitHub's community health percentage and which files exist (README, LICENSE, CONTRIBUTING, ...) | 1 |
| `releases` | same as the `releases` command | 2 |

`stale` means no push for more than `--stale-days` (default 365). A section that cannot be
read is `{"error": CODE}` and the command still succeeds, so one exhausted quota does not
hide the facts already read. `releases` reports `latest` as the newest published,
non-prerelease row among those fetched; `complete` is false when a list filled `--limit`.

`capabilities` stays offline by default. `--rate-limit` adds one read of `GET rate_limit`
(not charged against the quota): `limit`, `remaining`, `used`, `reset_at` and
`resets_in_seconds` for `core`, `search` and `graphql`, `exhausted` resources, and
`authenticated` (anonymous reads share 60 requests per hour). Use it to tell which half of
`permission_or_rate_limit` an error was.

From Python or Node, without the CLI: `repository("o/r", include=("health",))`,
`releases("o/r")`, `rate_limit()`, `capabilities(rate_limit=True)`, `render_repository(o)`.

## Optional public repository inventory (Issue #29)

```bash
python gh_identity.py repo-inventory myon-bioinformatics --fields name,size-kb
python gh_identity.py repo-inventory myon-bioinformatics --fields name,run-count --sort run-count --order desc --max-repos 20
python gh_identity.py repo-inventory SOME-ORG --fields name,stars,license --sort stars --order desc --include-archived
```

Fields and sort keys: `name`, `size-kb`, `run-count`, `updated-at`, `stars`, `forks`, `license` (SPDX id), `language`, `pushed-at`. `--kind auto|user|org` (default `auto`: a name that is not a user is read as an organisation); `repos` takes the same option. Archived repositories are left out unless `--include-archived`; every row carries `archived` and `fork`, and the result names the `kind` it read. `repos` and `owner-repositories` rows also carry `stars`, `forks`, `license`, `language`, `pushed_at` (same response, no extra request).

`repository_inventory(owner, fields=("name",), sort="name", order="asc", max_repos=30, max_pages=5, kind="auto", include_archived=False)` selects public repositories (non-archived by default). Size is GitHub's approximate repository metadata size in KiB, **not** source LOC. Run count is repository-wide Actions `total_count`, not workflow-specific. Run-count fan-out is opt-in; inaccessible values remain null with a reason, not zero. Limits are cumulative, and a partial inventory is not a complete ranking. Ascending and descending sorts place unavailable (null) metric values last; zero is a valid value, not missing. For `updated-at` and `pushed-at`, timezone-aware ISO timestamps are compared as UTC instants; missing or malformed timestamps sort last. Equal metric values use repository name ascending as a deterministic tie-breaker.

Reaching `max_repos` conservatively reports `truncated=true` and `sort_scope="partial"`, even when the available repository count happens to equal the limit; no extra request is made to prove exhaustion.

### PR review observations (Issue #20 slice)

```python
observation = GHI.review_observations("OWNER/REPO", 7, max_items=100, max_pages=10)
# Separate APIs use the same limits and transport/timeout parameters:
inline = GHI.inline_comments("OWNER/REPO", 7)
threads = GHI.review_threads("OWNER/REPO", 7)
changes = GHI.diff_pr_observations(previous_observation, observation)
```

```bash
python gh_identity.py review-observations OWNER/REPO 7 --limit 100 --page-limit 10
python gh_identity.py inline-comments OWNER/REPO 7
python gh_identity.py review-threads OWNER/REPO 7 --transport urllib
```

`review_observations` reuses `comments` and `reviews`, returning four separate
collections: `conversation`, `review_submission`, `inline_comment`, and
`review_thread`. Every component reports completeness independently. Inline
records preserve GitHub web URL, review/reply identity, diff hunk, path, current
and original line/commit positions. Threads preserve GraphQL node ID,
`is_resolved`, `is_outdated`, resolver, comment IDs, and the first observed
comment's GitHub URL. There is no fabricated standalone thread URL. Inline
`thread_id=null` means no mapping was observed, not that a finding is resolved.

REST comments/reviews support optional `max_items` and `max_pages`; legacy calls
without these options retain their operation-bounded pagination. New APIs use
100 items/10 pages **per collection**, and the same limits per thread's member
listing. The shared `operation()` deadline/page/item/byte budget bounds all
components and nested pages cumulatively. Reaching an explicit listing limit
returns `complete=false`, `truncated=true`, and `limit_reason`. A last full REST
page without Link headers needs a subsequent empty page to establish exhaustion.

Threads use authenticated GitHub GraphQL **queries** over HTTP POST, through the
existing gh-first/urllib transport. They perform no GraphQL mutation. Public REST
reads continue to work without gh; thread resolution generally requires a token.
GraphQL errors (even with partial data), 401/403/404, and malformed pagination
never mean an empty complete thread listing. Aggregate errors are recorded per
component and set `complete=false`; byte/time/global-budget failures raise.
Raw GraphQL messages are not echoed. CLI exit is 0 for complete, 1 for a returned
incomplete observation, and 2 for invalid input or a raised API/transport error.

`severity_labels` preserves explicit `Must`, `Blocking`, `Should`, `Non-blocking`, and
`Nit` labels at the start of a line, optionally in a bullet, Markdown heading,
or bold form, followed by a colon (`:` or `：`), a dash (`—`, `–`, or ` - `) or end
of line, so `**Should — re-pin first.**` counts. The exact labelled line and
`source=explicit_body_label` are retained. Fenced examples, ordinary prose,
summary counts such as `Blocking 0`, and review submission state do not assign
severity. Multiple labels are preserved without selecting a merge gate.
Records include a body SHA-256 and compact preview; full-body selection,
comment digest filtering and file persistence remain separate Issue #20 work.

`diff_pr_observations` is a pure comparison of saved review observations for the
same repository/PR. It reports added/removed/changed IDs separately by kind,
including thread resolution changes. Partial input cannot establish additions
when the old collection is incomplete, or removals when the new one is incomplete.
This is an observation diff, not a new patch-fetch API. Calls do not promise a
transactional snapshot of a concurrently changing PR; inline commit identities
remain separate from thread node IDs. None of the other Issue #20 checkboxes is
completed by this feature. Guarded workflow dispatch/other writes remain outside
this read-only slice (those writes were tracked in Issue #2, which is now closed).

Fixtures under `review_observations/responses` in `tests/fixtures.json` are synthetic offline contracts,
not live captures or validation of particular gh versions. The existing CI tests
these cases with pytest/JUnit on the latest stable Python (`3.x`).


## Read one comment body with short arguments

```bash
python gh_identity.py --transport urllib read-comment "https://github.com/myon-bioinformatics/mcp-toolcall-lab/pull/119#pullrequestreview-5495899602"
python gh_identity.py --transport urllib review myon-bioinformatics/mcp-toolcall-lab 119 5495899602
python gh_identity.py --transport urllib inline-comment myon-bioinformatics/mcp-toolcall-lab 4252282158
```

`read-comment URL` detects `pullrequestreview-`, `discussion_r`, and
`issuecomment-` anchors. `review` and `inline-comment` also accept their
corresponding URL. The default output is the full body, including line breaks;
no `--pick body --text` is needed. Add `--json` for identity metadata plus body.
Only HTTPS URLs on `github.com` with a recognized PR/Issue path and numeric
comment anchor are accepted; the URL is translated to a fixed GitHub REST
endpoint, never fetched as an arbitrary URL. Invalid targets fail before any
request. Missing/malformed bodies or mismatched response IDs fail closed.
Existing transport/authentication, byte and timeout budgets apply. These are
read-only commands; existing `comments`, `reviews`, `inline-comments`, and `get`
outputs are unchanged. Empty comment bodies print an empty line.

## Short Git status by default

```bash
python gh_identity.py git-status
python gh_identity.py git-status --root PATH
python gh_identity.py git-status --json
```

The CLI now defaults to short `XY path` lines (e.g. ` M file.py`,
`?? new.py`, or `R  old.py -> new.py`). A clean checkout prints nothing.
Whitespace/control characters in paths are quoted; bounded/truncated output
ends with `(truncated)`. This is rendered from the existing porcelain-v2 parser,
so the local inspection/config-isolation behavior is unchanged.
**CLI migration:** scripts that previously parsed `git-status` JSON must add
`--json`. The Python `git_status()` API and its structured return value are
unchanged.

`duplicate-files` rejects truncated trees and failed tree/lock reads, excluding
the entire affected repository from aggregation. JSON `complete` is false,
`errors` identifies failures, and counts cover `complete_repositories_only`.
Markdown explicitly warns that the report is incomplete. Both output formats
exit 1 on incomplete scans (exit 0 on complete scans); excluded nonpublic
repositories are outside the scan scope.

## Several clones at once (fleet)

```bash
python gh_identity.py fleet-status ../repo-a ../repo-b --text            # branch, upstream +ahead/-behind, changes
python gh_identity.py fleet-status ../repo-* --fix-tracking --write --text # set the missing upstream + fetch refspec
python gh_identity.py fleet-checks ../repo-* --steps --wait 900 --text   # CI of each HEAD: failed steps, annotations
python gh_identity.py fleet-pr ../repo-* --title "ci: ..." --body-file body.md --write --text
```

One row per clone. `fleet-status --fix-tracking` targets the shallow-clone case where a
pushed branch has no `branch.<b>.remote/merge` or fetch refspec, so tools report it as
unpushed; it plans the config (as `git-work` does) and applies it only with `--write`.
`fleet-checks` ignores `copilot-pull-request-reviewer` by default (`--ignore NAME` to
change), keeps failure/warning annotations and drops runner notices; exit 0 green,
1 failed, 3 still pending. With `--wait`, each poll runs in its own operation budget
(the global `--timeout` sets the per-poll limit; other limit flags such as
`--max-pages` are rejected with exit code 2). Without `--wait`, one shared scope
applies as for other commands. `fleet-pr` reports an open PR instead of opening a
second one and writes only with `--write`.

## CI of several PRs, no clone needed (pr-checks)

```bash
python gh_identity.py pr-checks --owner myon-bioinformatics \
  myon-bioinformatics#109 Aoi#67 flutter_navigation_basic#209 Ironmate#123 \
  --delay 120 --wait 1200 --interval 30 --text
```

```text
## myon-bioinformatics/Aoi #67 green total=20 2 skipped 18 success
## myon-bioinformatics/Ironmate #123 failed total=12 1 failure 11 success
completed failure test (3.12)
```

Resolves each PR's head SHA once, then polls the check-runs of every unsettled PR
together until all are settled (at least one check, all completed) or `--wait`
runs out. Check names matching `--ignore` (default `(?i)copilot`; `--ignore ''`
keeps all) are dropped before judging. One line per PR, then up to `--show`
(default 5) checks that are not success/skipped/neutral. `--delay` sleeps before
the first poll so freshly pushed CI can register. Targets: `OWNER/REPO#N`,
`OWNER/REPO N [N...]`, or `REPO#N` / `REPO N` with `--owner`. Exit 0 all green,
1 failed or error, 3 still pending. Every request is its own bounded operation
(global `--timeout` sets the per-request limit; other limit flags exit 2). Read-only.
This replaces the shell loop of `gh api .../pulls/N --jq .head.sha` plus
`.../check-runs` with `select(.name|test("copilot|Copilot")|not)`.

## Will these PRs merge together? (merge-preview)

```bash
python gh_identity.py merge-preview OWNER/REPO --all-open --text      # every open PR into the default branch
python gh_identity.py merge-preview OWNER/REPO --pr 104 --pr 106 --base main --text
```

Before stacking several PRs on one integration branch, this answers whether they
conflict, without merging or pushing anything: the base branch and each exact
PR `head_sha` reported by the GitHub API are fetched into a temporary partial clone.
Every fetched PR commit is checked against its API SHA before any comparison, and
all comparisons and temporary merge parents use those immutable SHAs, even if a PR
is updated or force-pushed during retrieval. The commits are combined with
`git merge-tree --write-tree` (Git 2.38+). It reports each PR `alone` against the
base, the `sequence` in the given order (a conflicting PR is listed with its files and
skipped, so later steps still report), and every `pair` of PR heads against their
merge base (`--no-pairs` to skip). Exit 0 when the whole sequence is clean, 1 for
conflicts, 2 for errors (JSON on stderr, no result on stdout). If a snapshot cannot
be fetched or verification reports `pr_head_sha_mismatch`, rerun to read fresh API
heads; it never falls back to a moving PR ref. The JSON schema and `write: false`
contract are unchanged.

## Before merging: what reviewers asked for (merge-readiness)

```bash
python gh_identity.py merge-readiness OWNER/REPO 39 --text
```

`merge-readiness` lists, for one PR, the explicit `Must`/`Blocking`/`Should`
findings in review bodies, conversation and inline comments, the latest
`CHANGES_REQUESTED` per reviewer, unresolved review threads, and whether the head
moved after the last human review (with the commit subjects since). Each finding
says whether it is newer than the head commit (no code change since), whether its
thread is resolved, and whether the same reviewer approved later. Verdict and exit:
`clear` 0, `blocked` 1 (a Must/Blocking finding or changes requested with no newer
code, or on an unresolved current thread), `attention` 3 (anything listed: confirm
before merging). It reads only. When GraphQL is unavailable (Claude Code sessions),
review threads come from the session's `pulls/N/ccr/review_threads` REST route;
anything still unobserved is named in the reasons.

## Trial before acting: merge-trial, git-activity

```bash
python gh_identity.py merge-trial . origin/main --text                  # would origin/main merge into HEAD here?
python gh_identity.py git-activity . --object e7ef1e6 --text            # object here? git still running? stale locks?
```

`merge-trial` is the read-only form of `git merge --no-commit --no-ff REF` followed by
`status` / `diff --diff-filter=U` / `diff --stat`: `git merge-tree --write-tree`
computes the merge in the object store, so the work tree, index and refs never
change and there is nothing to abort. It reports `clean`, `conflict` (with paths),
`already_merged` or `missing_object` (fetch first), plus per-file +/- counts. Exit 0
clean, 1 conflict, 3 missing object.

`git-activity` answers whether a clone is busy before retrying a fetch or deleting a
directory: HEAD, `cat-file -t` for each `--object` (or `missing`), lock files left in
`.git` with their age, and on Linux the running git processes whose working directory
is inside the clone, with arguments (credentials in URLs masked) and elapsed seconds.
Exit 0 idle, 3 busy.

Multi-file commits through the Git Data API are a write, so they live in the parent
`gh_ops.py` (`commit-files`), not here.

## Tests

One file per purpose; cross-repository observation is the largest.

| File | Covers |
| --- | --- |
| 🌐 `tests/test_fleet.py` | across repositories and accounts: the parent's shared checks (`vendor/fleet_check.py`: locks, pins, CI setup, benchmark, Node entry), fleet status, inventories, repository facts, vendor / pin / parent, subtree sync, trees, `repo-overview` |
| 🔀 `tests/test_pr.py` | pull requests: status, checks, reviews and comments, merge preview / readiness, labels, write receipts |
| ⚙️ `tests/test_actions.py` | Actions: runs, head gates, job logs, artifacts |
| 🌿 `tests/test_git.py` | local Git: inspection, position, switch, work, merge trials, transports |
| 📄 `tests/test_content.py` | REST bodies, recorded responses, search, HTML/DOM extraction, `html-roundtrip` |
| 🧱 `tests/test_core.py` | CLI, transports, limits, identity API, the ignore-filter benchmark; stdlib only (also run under `python -S`) |

`tests/conftest.py` holds the shared helpers (`ROOT`, `SHA`, `FIXTURES`, `_git`,
`_git_tester`); request doubles come from `gh_identity.request_stub({path: value}, calls)`.
`tests/fixtures.json` is the single data file (recorded and synthetic observations,
provenance under `_about`); HTML fixtures are built in Python. Select an area with
`-k`, e.g. `python -m pytest tests/test_fleet.py -k subtree`.

## Runtime and development Python policy

The standard-library runtime, including standalone and vendored copies, supports
Python 3.11+. CI uses Python 3.15 for pytest. A pull request that changes only
recognized test files runs those files. Implementation changes, shared fixtures,
unknown paths, and unreliable diffs trigger the full suite. Product changes on
pushes, scheduled runs, and manual runs also run the full suite. Whenever the
core tests are selected, CI runs them with `python -S` before pytest.
Development/test environments use Python 3.11+ and a committed uv lock.

```sh
uv sync --locked --python 3.11
uv run --locked python -m pytest
python -S -m unittest discover -s tests -p test_core.py -v
```

`pyproject.toml` is the canonical Python requirement and development dependency
definition: `project.requires-python = ">=3.11"` applies to source runtime support
as well as development. The runtime has no third-party dependencies, and
the `dev` dependency group lists the only test tool (pytest). A copied `.py` file does
not read this project metadata; consumers must select Python 3.11+ themselves.
This policy does not update consumers' vendored files or interpreter settings.
CI gets Python from setup-uv
v10.3.3 (`actions/setup-python` is not used) and uses the latest uv. Setup actions
using Node 24 require runner 2.327.1 or newer (GitHub-hosted runners are used).

## Comment files

```sh
python -S gh_identity.py comment OWNER/REPO 150 --body-file note.md --operation-key consolidate-149-150 --write
```

`comment --body-file` reuses existing mention handling, operation-key deduplication
and post/readback verification. The positional body remains supported; supply
exactly one of positional body and `--body-file`. File inputs need not be escaped
as JSON or shell strings.

PR title, base, state and body changes, including an exact `--body-file`
replacement and a one-time `--append-body-file` block, are a write. They live in
the parent repository `myon-bioinformatics/myon-bioinformatics` file `gh_ops.py`,
command `pr-edit` (parent pull request 138). The parent-owned `gh_ops.py fleet-apply`
coordinates several repositories, grouped file commits, existing-PR reuse,
explicit source merges and verified source closures. Standalone pushes remain in
parent `gh_ops.py git-push`.

## Node entry (Node 26+)

`node vendor/py_launch.cjs --env-var GH_IDENTITY_PYTHON -- gh_identity.py <args>` runs
`gh_identity.py` through the vendored shared launcher `vendor/py_launch.cjs` (pinned in
`vendor.lock.json`); there is no per-tool `.cjs` wrapper. Arguments, stdin/stdout/stderr and the
exit code are passed through unchanged; Python runs with `-S`. `GH_IDENTITY_PYTHON` picks
the interpreter, which must be Python 3.11+ for supported use. A Node older than 26 exits 2. The pinned shared
launcher still probes for Python 3.9+; that discovery threshold is not this tool's
support policy and does not read `pyproject.toml`. Launcher failures (no Python
meeting that probe, spawn error, signal) exit 2. The launcher and its vendor pin
are unchanged by this repository's Python policy.

## Focused test discovery

See [standard-library discovery commands](docs/unittest-discovery.md) for
validated `python -S -m unittest discover` recipes, filename/name filtering,
and the boundary with the full pytest suite.


## uv: install the single-file command

Runtime dependencies remain empty. From this repository root:

```sh
uv tool install .
ghi --help
```

Or use it once without registering a persistent command:

```sh
uvx --from 'git+https://github.com/myon-bioinformatics/gh_identity.git@main' ghi --help
```

For Python imports in another project, use `uv add /absolute/path/to/gh_identity` and
`uv run python -c 'import gh_identity'`. `uv tool install` uses a separate environment.
Use a reviewed full commit SHA instead of `main` when reproducibility is required.
Only `gh_identity.py` is installed; development dependency groups are not runtime requirements.
