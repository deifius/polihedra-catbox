# Cybernetic Coherence Atlas v0.7.2 — Evidence Recovery & Growing Gibson

Incremental update from v0.7.1. The operating principle is unchanged: public, attributed source material may become **provisional**, but neither unreviewed reporting nor declaration text is a verified behavioral finding.

## Acquisition recovery (Amazon 10-K regression)

- Extractor v3 handles nested `div`/`span`, tables and SEC/iXBRL-like block layouts in addition to ordinary `p` and `li` paragraphs. Long blocks split at complete sentence boundaries; unsupported oversized passages are not silently truncated.
- A **server-side archive replay worker** automatically reprocesses existing acquired blobs under `acquisition-blobs/<sha256>.bin` in bounded batches. Replay works with network acquisition disabled and checks each blob's SHA-256 before parsing.
- `extraction_runs` records extractor version and reasons for zero yield; the protected Operator Desk source cards disclose the diagnostics.
- Replaying never changes approved/rejected review states or publishes an excerpt. Only newly found candidates enter the provisional source layer. The provenance ledger records recovered passages as new append-only events.
- Repeated SEC index and filing downloads remain as per-job provenance records, but source coverage and provisional passages are deduplicated by content digest across an organization. Job cards distinguish job-local passages and company-wide unique passages.

## Reported Actions recovery

- Report extraction also handles nested block HTML, and cautiously allows article-body descriptions that use “the company” when a matching publisher headline names the subject. This remains **publisher-attributed reporting**, not established conduct.
- Publisher pages with no qualifying passage retain an explicit extraction diagnostic instead of silently disappearing.
- Six original-publisher pages may be checked per job (previously four), still bounded by the safe fetcher and the weekly retry policy.
- Reporting statuses now expose the next scheduled UTC cycle and distinguish retry exhaustion from unavailable material.

## Gibson cockpit

- Clickable contextual buttons beside actionable statuses open the right Operator Desk review stage, acquisition inputs, or reported-coverage diagnostics with the organization preselected. Target selection is preserved through operator unlocking without exposing a token in a URL.
- Research pipeline cards have direct inspect/provide-source links. Jobs with zero local excerpts but usable company-wide material say so instead of misleadingly implying that research is absent.
- **Research Growth** building height uses a saturating curve over distinct substantive sources and attributed passages. A first qualifying source produces an obvious height increase; later increments taper. Changes animate on archive refresh. Neutral **Equal Height** remains available.
- Tower height is explicitly **research activity**, not organizational size, ethical standing, or factual accuracy.

## Upgrade / rollback

Back up `commons.sqlite3`, any adjacent `-wal`/`-shm` files (with the old service stopped), and the `acquisition-blobs` / `observation-blobs` directories. Extract this release to a separate code directory. Start it with `--db` pointing at the **existing absolute database path**, not a fresh file. All schema changes are additive; source replay runs on startup. Prior v0.7.1 binaries should not be used to write to the newly upgraded database without restoring a backup.

```bash
python -m polyhedra.webapp --host 127.0.0.1 --port 8766 \
  --db "$OLD_DB" --admin-token-file ~/.cca-admin-token
```

Set `CCA_CONTACT_EMAIL` for live SEC and publisher fetching; archived-blob reprocessing itself does not require it.

## Limitations

- The new SEC HTML parser was tested on controlled SEC-style nested HTML, **not** on the live Amazon filing in this execution environment. Inspect `Operator Desk → Acquired Sources` for the per-document outcome on your saved 2025 Amazon 10-K.
- Source discovery still depends on robots/HTTPS/size checks and public publisher access. Some filings or JavaScript-rendered websites will remain unsupported.
- More recovered text is not necessarily more reliable evidence; human review and distinct declarations/observations remain separate.
- This is a local pilot and has not undergone a production security audit or live GPU-browser pixel test.
