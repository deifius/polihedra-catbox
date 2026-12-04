# Cybernetic Coherence Atlas v0.6.3 — Skyline Labels & Public HTTPS Sources

## Included
- Name labels are now street-level callouts rather than banners over floating polyhedra, with viewport-aware positioning and collision avoidance.
- Source acquisition now accepts eligible public HTTPS hosts without requiring `--allowed-source-host www.microsoft.com` at startup. The fetching logic still rejects IP literal/private/rfc1918 targets, rejects uncertain robots policy, enforces TLS with a pinned public IP, rejects redirects, and caps document size and request cadence.
- Optional exact-host policy for controlled networks: `--source-host-policy restricted --allowed-source-host www.microsoft.com`.
- No changes to authorization: `CCA_CONTACT_EMAIL` is still required for network acquisition; Catnap remains opt-in, human review remains separate from provisional visibility, and behavioral findings are not generated.

## Current scope
Only SEC matching and one explicitly supplied public HTTPS seed URL are automatically acquired. This is **not** a search engine and it does not yet query Wikipedia/Wikidata, news aggregators, court records, or enforcement databases to infer behavior. See `docs/ACQUISITION-ENGINE.md` for the planned observed-action stream.

## Upgrade
Back up `commons.sqlite3` and adjacent `acquisition-blobs`, keep the same absolute `--db` path, restart using the new repo, then hard refresh the browser. This is backward-compatible and does not erase existing research.
