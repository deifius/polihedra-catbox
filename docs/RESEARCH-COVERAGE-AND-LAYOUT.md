# Source-depth parity, organizational coverage, and honest layouts — v0.7.1

## Trace: the Vaisala prototype

The legacy `data/vaisala_propositions.csv` contains exactly **50** records (V001–V050), each a manually prepared *analyst paraphrase* with source URL and a warning that exact passage verification is recommended. They are **not** an independently verified set of 50 statements. No observed behavioral findings are established by these records.

| URL/source category | Baseline paraphrases |
| --- | ---: |
| Investor strategy and long-term targets | 17 |
| Corporate values | 8 |
| Company overview | 7 |
| Sustainable business practices | 7 |
| Standards and policies | 6 |
| Sustainability overview | 4 |
| 2025 annual report (PDF reference) | 1 |
| **Total** | **50** |

The ten labeled domains comprise Integrity (7), Growth (7), Innovation (6), People (6), Environment (6), Purpose (4), Customer (4), Quality (4), Society (3), and Governance (3).

These counts are an **acquisition-breadth reference only**, not a standard for verified claims, a quota, or a proxy for organizational size or quality. The source URL is not a guarantee that an analyst paraphrase accurately quotes it. The built-in lexical artifact is a proof of concept, not a validated corporate moral signature.

## Comparable breadth for other organizations

- On starting v0.7.1 with a configured operator contact address, acquisition is enabled and the server schedules research for previously nominated companies with no source job. It also **requeues older completed v0.7 jobs once** to seek greater breadth, preserving prior sources, claims, and geometry. Pending/running jobs are not reset.
- A new nomination triggers a source-acquisition job when the coordinator is enabled, without Catnap.
- If an official public site is not supplied, the coordinator attempts **one unambiguous Wikidata website lead**. It requires an exact normalized organization-name match, one candidate entity, and ticker agreement where a ticker is supplied. Such a website is *not* independently verified. If no lead is found, the operator may provide a public source URL in Investigate → Direct.
- When an HTML seed is fetched successfully, a **single-hop, same-host, non-query, bounded expansion** examines links for seven topics: values/mission, strategy/investors, sustainability, governance/ethics, people, policies/quality, and company overview. **At most six extra pages** are fetched, never an arbitrary crawl. Public HTTPS, pinned-IP TLS, fail-closed robots policy, source-size limit, content-type restrictions, and redirect denial remain in force.
- SEC company indexes and bounded filing discovery are separate acquisition leads. SEC metadata is *not* a corporate declaration, and a large filing may still fail due to the document limit. This release does not parse PDFs or generate inferred paraphrases from an LLM.
- Passages are stored with source URLs and SHA-256 content hashes and appear in the city as **provisional** until reviewed. Exact snippets and deduplication do not imply factual accuracy, complete domain coverage, or comparable quality.

## Operator diagnostics

**Investigate → Direct** shows live stage summaries; the **Catnap Commons → Shared Research Pipeline** lists queued/running/completed acquisition and reporting jobs, their stage summaries, and whether each coordinator is enabled. At the Observatory, **Research Coverage** reports source URLs, raw classified propositions, reviewed proposition count, provisional exact excerpts and distinct classified domains alongside the Vaisala pilot reference.

When sources remain insufficient, the right remediation is a better permissible first-party seed, not a claim that the organization has fewer principles. When reports cannot be fetched, the Observed Actions Engine preserves its separate failure reason and does not invent observed behavior.

## Source-backed topology guarantees

- **Semantic:** A reproducible *cross-organization lexical* layout based on available declaration tokens and term frequencies. Firms without comparable sourced text occupy a separate holding ring. Lexical similarity is not moral alignment.
- **Geographic:** Clearly labeled **jurisdiction category clusters**, *not* inferred geocodes or headquarters locations. These should later be replaced by independently verified headquarter/operations coordinates.
- **Relational:** Only explicitly verified inter-organizational edges may form connected clusters. Without links, organizations are arranged as **isolated nodes**, not as an invented ownership/supply-chain graph.
- **Building height:** Neutral **equal height** by default; visitors may explicitly select the old evidence-volume encoding. Height never conveys corporate ethics, quality or financial scale.

The source-backed city **does not yet have verified geographic positions or an entity-relationship archive**. These category/lexical layouts are honest interim navigation aids, not the full higher-dimensional VSM graph originally envisioned.
