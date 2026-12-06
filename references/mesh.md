# Official controlled vocabulary

Sources checked 2026-11-08; recheck when updating or when endpoints differ.

- NLM RDF: https://id.nlm.nih.gov/mesh/
- API specification: https://id.nlm.nih.gov/mesh/swagger/swagger.json
- Descriptor search: `/lookup/descriptor?label=Heat%20Stroke&match=exact&limit=50`.
- Entry term discovery: `/lookup/term?label=...&match=exact`; terms T... are not descriptors D.... Resolve through official RDF relationships/Browser before compilation.
- Details: `/lookup/details?descriptor=D018883&includes=terms,seealso`.
- Descriptor RDF JSON: `https://id.nlm.nih.gov/mesh/D018883.json`. Scope note belongs to concepts; follow `concept` and `preferredConcept` JSON, do not invent it from the heading label.
- Tree and broader links are returned as URIs. Inspect narrower records through Browser/SPARQL when explosion would affect scope. Helper records tree/broader/seealso but does not automatically enumerate every descendant.
- MeSH Browser: https://meshb.nlm.nih.gov/ ; downloads: https://www.nlm.nih.gov/databases/download/mesh.html

`lookup/years` records service availability, not proof that every live JSON endpoint is pinned to that annual release. Helper labels its vocabulary as live current RDF, with retrieval dates and raw cached responses; for a strictly frozen year use a versioned official XML/RDF snapshot and record file hash/year. `lastUpdated` is a record date, not the vocabulary version. Do not equate local computer year with MeSH edition.

The included client paces requests at 2/s, caches successful payloads for 24h and retries transient failures twice. Offline permits stale cache with original dates; online never silently falls back to stale data. Keep each workflow sequential, since several separate processes would each have their own rate budget. No API key is required or written. For large workloads adapt contact/tool parameters and NCBI policy: https://www.ncbi.nlm.nih.gov/books/NBK25497/ .

Emtree is separate, changes during a year and may require subscription. Official guidance: https://www.elsevier.support/embase/answer/what-is-emtree-and-how-do-i-use-it . Record exact preferred term, official evidence URL/export and verification date. Labels alone in an input file are not evidence.
