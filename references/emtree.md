# Emtree verification and Embase execution

Checked 2026-12-06. Treat vocabulary evidence, platform syntax and actual execution as three separate results.

## Obtain the record

Prefer an already authorized Embase.com or Ovid Embase session. Inspect Emtree/Thesaurus for the candidate, then open the preferred record. Save the record/export or a readable screenshot with source locator and date. Inspect synonyms, scope (if provided), hierarchy and narrower terms; explicitly record unavailable fields. A synonym is not automatically a preferred heading. A successful `/exp` search can map a synonym and therefore does not establish preferred identity.

Try both full concept names and attested abbreviations when discovering candidates. Never conclude that PIRA or another emerging heading is absent from an inaccessible thesaurus. Distinguish successful lookup with no match, ambiguous mapping, login/access failure and unavailable automation. Stop repeated identical failing access attempts; continue public documentation and published-appendix checks without promoting those to current vocabulary verification.

Evidence states:

|State|Meaning|Recommended handling|
|---|---|---|
|VERIFIED|Inspected official preferred record/export, dated with saved evidence and conceptual review|May enter controlled-heading compiler|
|CORROBORATED|Inspected original published search contains the heading|May supply a separately labelled provisional heading-inclusive query; not eligible for verified compiler|
|UNVERIFIED|Candidate, inaccessible record, ambiguous or insufficient evidence|Keep candidate and access gap; do not invent a heading|
|NO_MATCH_OBSERVED|Successful documented vocabulary lookup found no match within the recorded lookup scope/date|Keep free text; do not infer permanent global absence|

Do not use journal prestige to upgrade vocabulary authority. Official general documentation establishes syntax, not the existence of a particular heading.

## Evidence schema

Each concept's `emtree` entry needs the following fields to pass the supplied-evidence gate:

```json
{
  "label": "<preferred heading>",
  "record_label": "<label actually displayed>",
  "authority": "Emtree",
  "status": "VERIFIED",
  "evidence_kind": "official-record",
  "source": "https://www.embase.com/<observed record locator>",
  "location": "<record ID, breadcrumb or export row>",
  "edition": "<displayed edition, or explicitly dated live access snapshot>",
  "verified_at": "2026-12-06T12:00:00+08:00",
  "preferred": true,
  "explode": true,
  "capture_file": "sources/emtree-record.png",
  "capture_sha256": "<SHA256 of saved evidence>",
  "scope_note": "<actual note, or not provided>",
  "narrower_terms": ["<actual terms, or record separately as unavailable>"],
  "review": {
    "reviewer": "<actual observer>",
    "concept_fit": true,
    "explosion_rationale": "<why the inspected narrower terms fit the study>"
  }
}
```

Use `official-export` for an actual official vocabulary export. An excerpt copied from a paper remains `published-strategy` even if it quotes Emtree. Capture paths resolve relative to the spec file for `run` and `audit-emtree`; direct `compile_spec` callers set `_evidence_root`. Hashes detect changed evidence; they cannot authenticate the origin or replace semantic review. Test fixtures must never be presented as real verified records. Recheck old records for a new study and retain their original dates; no arbitrary age cutoff substitutes for a vocabulary edition check.

## Syntax and execution

- Embase.com: `'preferred heading'/exp` or `/de`; free text `('term A' OR 'term B'):ti,ab,kw`. Avoid implicit Broad mapping when the intended query is explicitly fielded.
- Ovid Embase: `exp preferred heading/` or `preferred heading/`; free text `(term A or term B).ti,ab,kf.`. The compiler quotes individual phrases and groups them before the field suffix. Confirm the selected database is Embase, not Ovid MEDLINE or a multi-file search.
- Do not OR generic progression/disability headings into a specifically relapse-independent concept without a justified restriction. Adding a broad heading may undo the entire topical boundary.
- Record selected source/collection and the literature results count. New Embase interfaces may display literature and clinical trials in separate tabs. Do not treat their combined totals as a publication corpus. Decide conference/preprint eligibility explicitly for the study; do not silently exclude MEDLINE duplicates during initial discovery.
- Execute disease, process and combined blocks; inspect translated/displayed query, errors, counts, known-record retrieval and a relevance sample. Compare the heading-inclusive strategy with its free-text version in the same platform. Check added records before broadening further.

Save an execution receipt containing `status: EXECUTED`, `platform`, `collection`, `executed_at` (timezone), `observer`, exact `query`, `query_sha256`, integer `count`, `capture_file`, `capture_sha256`, `warnings`, `errors`. `scripts/emtree.py:audit_execution` checks binding to the delivered query/platform and artifact; it does not run a database or certify supplied counts. Failed queries keep count null. If the displayed query is rewritten, preserve both and inspect the change before accepting a receipt.

The official Elsevier article API requires an API key and appropriate entitlement. Its documented article search/retrieval endpoints are not a public Emtree lookup API; do not invent a vocabulary endpoint, send keys through search engines, or treat article indexing as a full thesaurus record. A new API integration must follow the documented API CommandLanguage rather than assuming the web UI string works unchanged.

## Sources inspected

- [Elsevier search help](https://www.elsevier.support/embase/answer/how-do-i-search-in-embase): phrase quoting, mapping and display-full-query.
- [Elsevier field codes](https://www.elsevier.support/embase/answer/what-field-codes-can-i-use-in-embase): field syntax and exploded headings.
- [Elsevier Indexing Guide 2026](https://supportcontent.elsevier.com/RightNow%20Next%20Gen/Embase/Embase_Indexing_guide_2026.pdf): vocabulary and indexing scope, not individual heading verification.
- [Toronto Ovid Embase guide](https://guides.library.utoronto.ca/c.php?g=577919&p=4123588) and [Radboud guide](https://libguides.ru.nl/EmbaseEN/SearchbyWord): kf word index vs kw phrase index. Ovid's official database guide was inaccessible during this check; these are explicit secondary platform sources.
- [Embase API reference](https://dev.elsevier.com/documentation/EmbaseAPI.wadl): required key, article endpoints and query language.
- [2025 ICER SPMS report](https://icer.org/wp-content/uploads/2025/05/ICER_SPMS_Evidence-Report_For-Publication_052925.pdf), Table D1.3, PDF page72: published `multiple sclerosis` exploded heading; historical corroboration only. Do not transfer its intervention, language or document-type restrictions to a PIRA bibliometric corpus.
