# Shared Atlas v0.4 — operations, governance, and limitations

This release implements a **single-server shared research commons**. All browsers connected to the *same* Python server and persistent SQLite database see the same organization directory, public proposition archive, publication metadata, research preferences, and task inbox. Each browser independently controls its Gibson camera, axes, city layout, synthetic/source-backed mode, and whether it authorizes Catnap. Preferences for the view are kept in that browser's `localStorage` only; Catnap authorization is session-only and defaults **off**.

This is **not federation**: two Atlas installations with different SQLite databases do not synchronize. SQLite should reside on a durable disk belonging to one coordinator process. Do not mount SQLite on an arbitrary multi-host shared filesystem, and do not launch independent writers against replicated copies. Back up the `.sqlite3` database consistently (e.g. Python `sqlite3.Connection.backup` or SQLite backup tooling), including the reviewed publication metadata and event log. The `artifacts/` directory must also be retained when using local lexical artifact files.

## Start

For local development (no admin API):

```bash
python -m polyhedra.webapp --host 127.0.0.1 --port 8766
```

**v0.6.1:** The **OPERATOR DESK** tab now exposes source inventories, excerpt disposition, evidence review, identity verification, proposal review and explicit publication using these same protected endpoints. See [`OPERATOR-REVIEW-DESK.md`](OPERATOR-REVIEW-DESK.md). The API commands below remain available for scripted administrative use.

To enable privileged review/publication endpoints for the operator, create a secret **outside the repository**:

```bash
umask 077
python -c 'import secrets; print(secrets.token_urlsafe(48))' > "$HOME/.cca-admin-token"
python -m polyhedra.webapp --host 127.0.0.1 --port 8766 \
  --db ./data/commons.sqlite3 --admin-token-file "$HOME/.cca-admin-token"
```

For shared access, put the server behind an HTTPS reverse proxy and expose only approved public paths. Keep the admin token in a restricted file and require HTTPS before sending it over the network. `--host 0.0.0.0` binds to all interfaces; **do not expose this prototype directly to the public internet**. Add an authentication/abuse-control layer, WAF/reverse-proxy rate limiting, logging and alerts, backups, identity proofing, source verification, and a security audit first. The Python HTTP server has best-effort per-IP POST limits, body size checks, a strict static allowlist, JSON content checks, token-gated admin actions, and CSP, but those are not sufficient production protections.

## API quick reference

| Method | Route | Visibility / behavior |
|---|---|---|
| GET | `/api/status` | Shared revision and counters (no private draft text) |
| GET | `/api/atlas?limit=150&offset=0&search=` | Revision-labeled, stable ordered pages of public city records; max 150/page |
| GET | `/api/companies?limit=75&offset=0&search=` | Lightweight public company directory pages |
| GET | `/api/company/{id}` | Public propositions, sources, version metadata, frozen version membership |
| GET | `/api/queue` | Shared ranked priorities; nominations are not necessarily compute eligible |
| GET | `/api/catnap/submissions` | Metadata for validated submissions; not public findings |
| GET | `/api/ledger` | Local append-only hash-chain event metadata and validity |
| POST | `/api/nominate` | Nominate a legal organization, not identity verification |
| POST | `/api/preference` | Rank a research focus, does not authorize computation |
| POST | `/api/research/suggest` | Put HTTPS-sourced declaration in **private** pending inbox |
| POST | `/api/catnap/claim` | Atomically lease a source-digest-specific analysis task |
| POST | `/api/catnap/release` | Release owned lease by random token (or let it expire) |
| POST | `/api/catnap/submit` | Independently recalculate browser TF-IDF output and store unreviewed result |
| GET | `/api/admin/research/suggestions` | Protected source-suggestion review inbox |
| GET | `/api/admin/research/proposals` | Protected version-proposal review inbox |
| POST | `/api/admin/company/verify` | Operator attests that a nominated legal identity was checked |
| POST | `/api/admin/research/evidence-review` | Operator accepts or rejects a submitted sourced proposition |
| POST | `/api/admin/research/propose` | Freeze a candidate source digest and propose an archive version |
| POST | `/api/admin/research/review` | Approve or reject proposal with rationale |
| POST | `/api/admin/research/publish` | Publish **only an approved, unchanged-source** proposal |
| POST | `/api/admin/catnap/review` | Accept/reject algorithmic submission; never publishes a company finding |

Every admin endpoint requires `Authorization: Bearer <token>` when the token file is configured; without an admin token they remain inaccessible. Ordinary browser clients are not asked to store the token. No login/accounts or contributor identities exist in this release.

### Publishing a new organization's public declarations

1. **Nominate** a company using the Catnap Commons, saving the returned `company_id`.
2. **Contribute source statements** using the “Suggest source evidence” form; include one attributable public HTTPS source per source-linked proposition. Suggestions do not become public statements, research evidence, or geometry when submitted.
3. **Review** the private suggestions using an admin token. The operator must check source authenticity, legal entity, exact passage/meaning, copyright constraints, timeliness, and whether the claim is an appropriate company declaration. A token-bearing action records *operator review*, not independent scientific verification.
4. **Verify the legal identity** from independent public material using the protected identity endpoint, including a review rationale.
5. **Approve individual suggestions** with explicit rationale; rejected suggestions stay private. Approved suggestions remain private until included in a separately approved publication. Review `GET /api/admin/research/suggestions` to find IDs.
6. **Propose a version** using the protected endpoint. This records a content digest over the public corpus plus approved, still-unpublished suggestions. The proposal itself is private.
7. **Review the proposed version** and **publish** using separate token-gated actions. If the source set changes between these steps, the publish path aborts and requires a fresh proposal.
8. Visitors will discover the new public propositions and `operator_reviewed_published` status on their next 10-second refresh (or page reload). The publication records its exact proposition IDs in `version_propositions`, so later publications cannot silently add propositions to an earlier version.

API examples, using an operator token **only on an HTTPS-protected instance** (for local loopback, HTTP is acceptable):

```bash
BASE=http://127.0.0.1:8766
TOKEN="$(cat "$HOME/.cca-admin-token")"

# Reviewer inbox (full pending source text is deliberately not public)
curl -fsS -H "Authorization: Bearer $TOKEN" "$BASE/api/admin/research/suggestions"

# Attest organization identity (replace ORG_ID)
curl -fsS "$BASE/api/admin/company/verify" \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  --data '{"company_id":"ORG_ID","note":"Checked against the relevant public legal entity registry and issuer website."}'

# Approve evidence suggestion (replace 123)
curl -fsS "$BASE/api/admin/research/evidence-review" \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  --data '{"suggestion_id":123,"decision":"approve","note":"Confirmed original passage, attribution, date and meaning against public source."}'

# Propose a source-only publication. Capture proposal_id from response.
curl -fsS "$BASE/api/admin/research/propose" \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  --data '{"company_id":"ORG_ID","version":"0.4-initial","synopsis":"An operator-reviewed declaration-only profile with public source references; no behavioral findings have been established."}'

# Review then publish. Replace 456 with actual proposal_id.
curl -fsS "$BASE/api/admin/research/review" \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  --data '{"proposal_id":456,"decision":"approve","note":"Reviewed legal identity, source scope, quotation rights, and proposition-to-source mapping."}'
curl -fsS "$BASE/api/admin/research/publish" \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  --data '{"proposal_id":456}'
```

## Multiuser Catnap work scheduling

The shared coordinator deduplicates tasks by **organization + research focus + source SHA-256 digest + algorithm**. When a contributor has *separately opted in to both local Catnap computation and sharing results*, the browser requests an exclusive 120-second lease with an unpredictable token. A second browser seeking that same task does not receive it until the lease expires or the first contributor releases it. A completed validated result marks that exact input/task combination finished. New reviewed, published evidence changes the source digest, creating fresh research work.

The worker remains a CPU-based local browser worker. It does not mine GPUs, create reliable nice/thermal limits, run when the tab is hidden, compensate contributors, or independently witness them. Lease ownership is not a registered human identity, cryptographic contribution attestation, credit, reward, or financial entitlement. A user can still choose unshared/local-only work; that mode cannot guarantee global deduplication. A legacy direct result submission without a lease is allowed for v0.3 compatibility, but never becomes published research without subsequent operator processes.

## Synchronization and UX

- Browsers poll lightweight `/api/status` about every ten seconds. When revision advances, the client re-fetches the archive in pages of up to 150, preserving the visitor's chosen *mode, layout, axes and current selected organization*. There is no push/WebSocket infrastructure yet.
- The WebGL scene loads at most 1,800 companies per browser to avoid unbounded GPU use. More organizations still exist in the server archive; searching the Archive view queries beyond the city cap. Large matching lists are paged and display a bounded number of cards.
- Archive filters distinguish `operator_reviewed_published`, `preliminary_unreviewed` (the bundled Vaisala source-only baseline), and `not_published` (nominations).
- Browser view settings are local, never shared. Catnap consent and worker leases are not persisted in the browser's localStorage.

## Integrity, scientific scope and future work

Only the public **declarations** corpus is ingestible through this collaborative pilot. There is no reviewed observed-behavior corpus, no true claimed-vs-observed polyhedra, no causal capture model, no validated hypocrisy/corruption scores, no temporal observation time axis, no contribution compensation, and no multi-server federation. The simulated Gibson City remains explicit fiction. The old lexical point cloud is not a moral model.

Local SQLite event hashes make mutation detectable **within the trust boundary of one server**. They are not independent witnesses, signatures, or a complete PPIP implementation. The operator can still rewrite the database, and there is no identity sovereignty/dispute adjudication in v0.4. No Catnap contribution credits or entitlements are generated by these endpoints. Use signed, externally witnessed records before claiming PPIP or economic rights compliance.

On migration from v0.3, the new `version_propositions` table is backfilled from the then-available proposition corpus **only for versions that previously had no frozen membership records**. An old v0.3 archive does not carry historically precise version membership; a first-migration backfill cannot recreate information absent in the old database. v0.4 publications record exact membership from the point of publication forward.

Future scaling priorities: per-tenant identity/quotas and rights to appeal, source verification with multiple reviewers, safer indexing/search and GPU instancing, a real distributed coordinator protocol, independently witnessed PPIP, publicly verifiable mirrored archive snapshots, and federation with explicit source and publication policy.


## v0.6.2 automatic provisional layer

Public, robot-policy-compliant source excerpts extracted by server acquisition are visible in the **provisional** city tier before an operator acts. They remain labeled **unreviewed / unclassified** with original source links. Rejection or a reviewed evidence rejection removes them from the active provisional view, but not the append-only source/model history. A separate, always-running geometry coordinator computes source-text lexical geometry for both provisional material and reviewed declarations; publication is no longer a prerequisite for the city to develop a provisional form. Reviewer identity verification, evidence attribution and explicitly approved publications still control the **reviewed** tier. The local chain is not independently witnessed PPIP, and neither tier is a behavioral corruption or hypocrisy verdict.
