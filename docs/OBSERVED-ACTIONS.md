# Observed Actions Discovery Protocol (v0.7 pilot)

## Epistemic states

- `discovered`: A GDELT headline/URL is a search lead **only**. No verified publisher paragraph; may be syndicated or an unrelated match.
- `unreviewed`: The Atlas retrieved the publisher's public page and a short paragraph that explicitly mentions the organization and an action word. It is a *publisher's reported account*, not an established action.
- `report_reviewed`: An operator checked the cited publisher attribution and context. **Not** independent verification of the underlying event, allegation or causal attribution.
- `rejected`: Removed from the active projection, retained in immutable-style audit history. The local hash chain is not an independently witnessed PPIP implementation.

A headline with an allegation is *not* a legal finding. Different URLs with the same normalized headline are collapsed as a single public lead; reporting copied across outlets does not constitute independent corroboration. Wikidata/Wikipedia context links are not claims of corporate conduct. The current model has no event-date extraction: GDELT `seendate` describes an indexing/coverage time, not the actual event date.

## Discovery and source safeguards

1. Queue a job by `(company_id, ISO week)`; a current-week duplicate increases priority but does not rerun. Existing records are bootstrapped on startup and rechecked when the week rolls over; current source acquisition and browser Catnap run independently.
2. Query GDELT DOC 2.0 `mode=artlist`, JSON, max 18 leads from the past 3 months. Each match must include the organization's distinctive legal-name stem in the **headline**. Fetch at most 8 distinct-headline original publisher pages. This deliberately favors precision over recall.
3. Fetch via `SafeFetcher`: HTTPS-only, public DNS with pinned TLS connections, robots permission, no automatic redirects, max 4 MB, network timeouts, and a shared request-start pacing lock. Any failed source is kept as an unverified lead with a diagnostic.
4. Parse bounded paragraphs and require both a distinctive organization mention and an action-related verb. Preserve publisher URL, original article-document SHA-256, exact paragraph and passage digest in a separate reporting table. The original fetched page is stored privately under `observation-blobs/` with restrictive permissions. Do not republish full articles.
5. Query Wikidata and English Wikipedia search APIs for plausible name-matched contextual entity links. Do **not** infer parent/subsidiary ownership, verified identity or behavior from these matches.
6. Expose preview data as explicitly provisional. No observations are added to the declared principle table, no hypocrisy/corruption scores, no automatically generated reliable event dates. The third building face and amber projection are for inspecting *reported coverage only*.
7. An operator may mark source attribution as checked or reject an item with a reason. Decisions generate local ledger events; active geometry changes without silently destroying history.

## APIs

- `POST /api/observations/start` JSON: `{"company_id":"...", "priority":3, "retry":true}`. `retry` requests one bounded retry of an incomplete/failed current-week run (maximum two attempts). Creates or reprioritizes the current ISO week's task; no Catnap consent required.
- `GET /api/observations/jobs?company_id=...` shows status (`queued`, `running`, `completed`, `partial`, `failed`), counts and errors.
- `GET /api/observations?company_id=...` returns de-duplicated public leads and a bounded preview of original-publisher passages.
- `GET /api/admin/observations` (operator bearer token) returns full private review inventory, or filter by `?company_id=...`.
- `POST /api/admin/observations/review` JSON: `{"lead_id":1,"decision":"report_reviewed","note":"20+ character verification rationale"}` or decision `rejected`. Reviews source reporting, **not event truth**.

Run the coordinator using `CCA_CONTACT_EMAIL` and the existing `python -m polyhedra.webapp` entrypoint. Disable using `--disable-observations`. Host policy `public` is default; `restricted` needs GDELT/Wikipedia/Wikidata and explicit publisher hosts. All endpoints remain subject to deployment security review, rate limiting and source licensing.

## Known gaps and research roadmap

- Broader longitudinal coverage of historical news; article / publisher rate limits and 404s; better retrieval of PDFs/filings and official regulatory decisions.
- Identity disambiguation for aliases, subsidiaries, non-English languages and ticker changes.
- Independent-source clustering, claim verification against primary regulatory records, timeline/event dating, contradictory-source preservation and severity classification.
- Robust embedding spaces, comparable axes across organizations, full PPIP witnessed provenance and public deliberation for contested assessments.

None of those are claimed to be implemented in this version.
