# Cybernetic Coherence Atlas v0.4.0 — Shared Gibson Commons

A source-backed, collaboratively populated Gibson City. Built on the v0.3.0 repository, preserving the existing lexical worker, WebGL rendering, synthetic city and local research data.

**Shared one-server archive:** multiple browser clients share the same organization directory, public proposition archive, published version history, preferences and Catnap task queue. Each visitor controls their own view. Incremental browser refresh uses a shared revision counter and ten-second polling; directory/Atlas queries are paginated.

**Reviewed evidence pipeline:** a public suggestion does not become a public corporate claim. An operator reviews the suggestion, verifies company identity and proposes/reviews/publishes an exact source-digest-locked declaration-only version. Public statuses distinguish unreviewed preliminary profiles from reviewed publications. Older v0.4 versions preserve their original proposition membership.

**Coordinated Catnap:** explicitly opted-in browser workers can reserve a source-specific task with an expiring lease. Completed results must match the Python verification algorithm, remain in an unreviewed compute inbox, and do not create ethical findings, credits, or economic entitlements.

**Validation:** 31 Python regression/integration tests pass. The Node WebGL engine smoke and UI/API mock DOM smoke pass. No pixel-level / full-browser GPU visual test was possible on the build host because Chromium navigation was blocked by its administrator policy.

**Scientific/security caveat:** The included real archive is still a source-only Vaisala pilot with no independently observed behavior. There are no hypocrisy, corruption, or capture findings. v0.4 is a single-instance collaborative pilot, not an independently witnessed PPIP system, federated network, or production-secure public deployment.

Start locally: `python -m polyhedra.webapp --host 127.0.0.1 --port 8766`.

See `docs/SHARED-COMMONS.md` for the operator workflow, HTTPS/token requirements and migration notes.
