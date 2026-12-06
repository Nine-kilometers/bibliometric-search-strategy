# Supported syntax and limits

Checked against official support sources 2026-11-08; validate target platforms on each study.

|Platform|Controlled heading|Free text|Proximity/manual extension|
|---|---|---|---|
|PubMed|`"Heat Stroke"[Mesh]`, `[Mesh:noexp]`|`"heat stroke"[tiab]`|PubMed proximity has its own field syntax; do not copy NEAR|
|WoS Core Collection|No MeSH field|`TS=("heat stroke" OR heatstroke)`|`NEAR/n`; TS includes title, abstract, author keywords and Keywords Plus|
|Scopus Advanced|No MeSH field|`TITLE-ABS-KEY("heat stroke" OR heatstroke)`|`W/n`, ordered `PRE/n`; braces are exact and not equivalent to loose quotes|
|Embase.com|`'verified preferred term'/exp` or `/de`|`'fluid therapy':ti,ab,kw` (double quotes also accepted)|`NEAR/n`, `NEXT/n`; check current support|
|Ovid Embase|`exp verified preferred term/` or `term/`|`(fluid therap*).ti,ab,kf.`|`adjN`; syntax and distance not mechanically identical to other platforms|
|Cochrane Search Manager|`[mh "Heat Stroke"]`, `[mh ^"Heat Stroke"]` for no explosion|`"heat stroke":ti,ab,kw`|`NEAR/n`, `NEXT`; specify CDSR/CENTRAL and available content|

Compiler uses double-quoted free phrases and `*`; Ovid phrases are grouped before `.ti,ab,kf.` and still need platform testing, especially wildcard punctuation. The 2026-12-06 check corrected Ovid keyword searching: `.kf.` is word indexed, `.kw.` is phrase indexed; see [emtree.md](emtree.md) for sources and evidence gates. No advanced proximity or arbitrary strategy parser is bundled. Generated Cochrane compact `[mh]` allows a horizontal complete expression; the equivalent verbose `MeSH descriptor: [Heading] explode all trees` belongs on its own Search Manager line and cannot simply be embedded into a one-line Boolean sentence. If compact syntax is rejected, deliver executable numbered descriptor/free-text lines and a horizontal final line referencing them; explain the platform constraint rather than claiming a fictitious universal one-line syntax.

Quoted/truncated/field-tagged PubMed terms change automatic term mapping. Inspect ESearch querytranslation, warninglist and errorlist for phrase fallback, ignored words or invalid fields. Local bracket checks are only a lint layer. Cross-platform strategies share conceptual intent; indexed fields and coverage differ, so counts need not match.

Official sources:
- https://pubmed.ncbi.nlm.nih.gov/help/
- https://webofscience.help.clarivate.com/Content/search-operators.html
- https://webofscience.help.clarivate.com/Content/wos-core-collection/woscc-search-field-tags.htm
- https://www.elsevier.support/scopus/answer/how-can-i-best-use-the-advanced-search
- https://www.elsevier.support/embase/answer/how-do-i-search-in-embase
- https://www.elsevier.support/embase/answer/can-i-use-boolean-operators-wildcards-and-proximity-operators-in-embase
- https://ospguides.ovid.com/OSPguides/embase.htm
- https://www.cochranelibrary.com/advanced-search/search-manager
- https://www.cochranelibrary.com/cdsr/doi/10.1002/14651858.CD012835/pdf/full (published examples; distinguish examples from platform specification)
