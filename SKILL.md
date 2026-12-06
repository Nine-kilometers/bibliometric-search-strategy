---
name: bibliometric-search-strategy
description: Develop and validate evidence-linked medical and life-science bibliometric search strategies from a Chinese or English topic, including official MeSH lookup, literature-derived free terms, PubMed, WoS, Scopus, Embase and Cochrane strategies, recall tests and reproducible reports. Use for bibliometric search design or revision, not systematic-review screening or meta-analysis computation.
---

# Medical bibliometric search strategy

Deliver a usable search and documented evidence, not only instructions. Follow the stages below without imposing a PICO framework or requiring user approval of routine reversible steps. Preserve user edits; use a new run/version directory. Do not modify existing R bibliometric tools, caches or checkpoints.

## 1. Define scope

Translate the topic and identify essential concepts, usually one to three. Distinguish core, related and excluded concepts. Balance coverage with topical focus: require the actual disease and essential process/context, include evidenced synonyms, and leave residual borderline records for later topic screening. Do not chase a low hit count, impose a strict precision threshold, or broaden with every loosely related concept. Keep useful scope variants optional and change the recommended search only for demonstrated semantic/syntax errors or important omissions. Explain meaningful boundary alternatives briefly, choose a defensible working scope and proceed unless a critical ambiguity controls the study question. A subtype may need a structured OR between explicit subtype phrases and a broader disease AND contextual modifier. Do not AND outcomes, comparator, setting or design merely because a previous systematic review did so. Do not add `bibliometric*` to the subject corpus query.

Read [workflow.md](references/workflow.md) for evidence schemas, iteration and delivery requirements, and [database-syntax.md](references/database-syntax.md) before compilation. The scripts use Python 3.10+ and only its standard library. On Windows use `py -3` when `python` is an app-store alias. Resolve paths against this skill's directory; do not assume the current working directory is the skill directory.

## 2. Verify controlled vocabulary

Use NLM official data: `py -3 scripts/bss.py --cache <run>/cache mesh "<canonical candidate>" --out <run>/mesh.json`. Read scope notes, entry terms, tree numbers, broader/related headings and historical indexing. Lookup is exact for canonical headings: if it fails, use NLM Browser/lookup term search to discover the descriptor, then verify its canonical label. A successful PubMed query or a term's presence in an article is not vocabulary verification. Read [mesh.md](references/mesh.md) for endpoints and version limitations.

Entry terms are candidates, not mandatory free words. Decide explosion from the scope and narrower headings; inspect NLM trees when necessary. For Embase read [emtree.md](references/emtree.md): independently inspect the actual Emtree record or official export, save its evidence, and review preferred identity, scope and explosion. Never relabel MeSH as Emtree. A published heading is CORROBORATED, not current VERIFIED. When useful supply a clearly labelled provisional heading-inclusive version alongside the free-text version; continue accessible verification and identify the concrete remaining access step. Failed access is not evidence that a term does not exist.

## 3. Search published evidence and build candidates

Actually search for relevant Cochrane reviews, transparent systematic reviews/meta-analyses, society guidelines/definitions, representative primary studies and prior bibliometrics. Start with:

`py -3 scripts/bss.py --cache <run>/cache discover "<PubMed discovery query>" --out <run>/discovery.json --limit 20`

Use a browser/search tool to obtain full Methods and supplements when available. Discovery filters identify term sources only; never transfer these filters into the subject corpus. Journal prestige alone does not establish search quality. Log unsuccessful source access and distinguish full-text/search-appendix evidence from abstract/title evidence. Search for Cochrane sources even when none proves suitable. Do not claim a failed full-text request was a completed review.

For every candidate store source category A Entry Terms, B systematic review/meta-analysis, C guideline/consensus, D primary title/abstract/keywords, E evidenced spelling/word-form/abbreviation, F AI-only. Preserve URL/DOI/PMID, title, year, journal, precise location and reason. Classify INCLUDE / OPTIONAL / EXCLUDE / UNVERIFIED. AI-only terms stay UNVERIFIED until externally checked. Review mined n-grams semantically; do not auto-include frequent terms. Keep meaningful rare terms. Assess acronym ambiguity, historical names and wildcard expansion.

## 4. Compile database-specific strategies

Create an editable JSON spec following [workflow.md](references/workflow.md) and bundled [EHS example](examples/ehs.json) / [pancreatitis example](examples/pancreatitis.json). Use structured AND/OR expressions rather than pasted Boolean in term strings. Free-text nodes may be nested to preserve logic. Add controlled headings separately; PubMed headings appear first in each concept block.

`py -3 scripts/bss.py --cache <run>/cache run <run>/spec.json --out <run>/v1`

The compiler produces one-line copyable PubMed, TS= WoS Core Collection, TITLE-ABS-KEY Scopus, Embase.com, Ovid Embase and Cochrane Search Manager `[mh]` strategies. It supports Boolean groups, quoted phrases and sufficiently long `*` stems, not arbitrary pasted syntax or proximity conversion. For proximity, manually implement platform-specific NEAR/n, W/n, PRE/n or adjN and validate live. Record the precise platform and avoid assuming different fields retrieve identical records. Ovid Embase uses `.ti,ab,kf.` for word-indexed author keywords; `.kw.` searches complete keyword phrases. A PubMed phrase-index warning must not silently remove an evidenced phrase from other databases: use documented platform-specific decisions/expressions. Run `audit-emtree <spec> --out <audit.json>` before accepting supplied Emtree evidence; the audit checks evidence integrity and declared review, not source authenticity or live retrieval.

No default date, language, species or design limits. Treat Article/Review selection as a later analysis eligibility decision; preserve Early Access. User-requested limits must be explicit and recorded; edit full queries as a new version if outside the compiler subset. Never silently discard user edits or unsupported syntax.

## 5. Test, diagnose and revise

Read [review.md](references/review.md). Check Boolean structure, fields, vocabulary, concept coverage and platform syntax. Run module counts, full counts, representative known-record recall, result relevance review and version comparisons. The helper runs PubMed E-utilities tests, captures query translation/warnings and fetches 20 results; it does not infer relevance or certify a database parser. Read sampled titles/abstracts and record relevant / unrelated / unclear decisions with reasons in `relevance-review.json`. Include independent discovery/older/recent seeds where possible and verify their relevance before counting recall. Describe seed selection and denominator; development seed retrieval is not population sensitivity or independent validation.

Find published complete search strategies for comparison, especially when the user asks. Prefer recent (normally last five years, broaden with explanation if needed) transparent strategies in reputable field journals or professional-society guidelines, with librarian input/peer review and accessible full appendices. Journal prestige alone is insufficient; do not invent impact factors or quartiles. Older or flawed searches may be error fixtures but cannot substitute for the requested main benchmark. Save their original text/location, distinguish faithful platform adaptation from a broader concept-only reconstruction, and compare version counts, set differences, term coverage and seed misses. An adapted PubMed comparison cannot validate historical WoS counts. Frequency and incremental counts inform judgement; zero marginal yield alone is not a reason to remove a term.

Investigate misses (indexing, missing words, excessive AND, fields, historical terminology), change one justified issue at a time and rerun. E-utilities warnings/errors or phrase-index fallback require inspection; HTTP 200 or nonzero counts do not mean validation passed. Do not label a revised strategy independently validated against the same development seeds. Keep complete raw evidence and version history.

Execute other databases through available authorized connectors/browser sessions or record user-provided exports as externally observed. Record count, executed exact query, collection/platform, timestamp and provenance. Without actual access label “未实际验证”, leave count null and report the concrete remaining work. Do not bypass logins or fabricate counts. Offline mode `--offline` uses cached evidence only, marks stale responses, and leaves cache misses unverified. Do not call cached historical counts current.

## 6. Deliver

At least deliver A topic/scope, B candidate and controlled-term tables with sources/decisions/reasons, C reference evidence table, D complete horizontal strategies for all five databases (two Embase platforms where useful), E validation, misses, changes and untested items, F concise English Methods reflecting only executed work. The script's Markdown report is a scaffold: finish semantic review, reference checks, source comparison and Methods before delivery. Preserve JSON logs, candidate lists, exact queries and raw source extracts. A user's Word request additionally uses the document skill and their font/table requirements; Markdown is the normal output otherwise.

Before releasing edits run `py -3 -m unittest discover -s tests -v` and skill-creator's `quick_validate.py <skill-dir>` when available (on Windows invoke the latter with `py -3 -X utf8` to avoid locale decoding errors). Regression tests plus real endpoint/case runs are needed; static skill validation alone does not establish operational completeness. See [source-audit.md](references/source-audit.md) for upstream scope/license decisions and [acceptance.md](references/acceptance.md) for the installed version's actual test evidence.
