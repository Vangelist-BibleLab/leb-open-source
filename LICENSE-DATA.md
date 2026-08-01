# License for the Bible Text (Lexham English Bible)

**This file governs the Bible *text/data* in this repository. It is separate
from and does not override the [MIT license](./LICENSE) that covers the
*code* (parsers, scripts, schema, indexing tools).**

The Lexham English Bible (LEB) text is copyrighted by Logos Bible Software
and is **not open source** — it is used here under the free, generous
license terms Logos Bible Software grants for the LEB. Read this file in
full before using the `data/` or `output/` contents of this repository in
your own project.

## Source

- Translation: **The Lexham English Bible (LEB)**, Version 20230701, Fourth Edition
- Copyright: © 2010, 2012 Logos Bible Software
- Publisher: Logos Bible Software, 1313 Commercial St., Bellingham, WA 98225 — [logos.com](https://www.logos.com)
- Source text used for this pipeline: [BibleCorps/ENG-B-LEB2012-cc-USFM](https://github.com/BibleCorps/ENG-B-LEB2012-cc-USFM) (USFM format), pinned at commit `dbb3ba6099e7e87ebf07fc75496bb7014bc73a0b`
- Canonical LEB homepage: [lexhamenglishbible.com](https://www.lexhamenglishbible.com)

## Full license text (verbatim, from the LEB front matter)

> **The Lexham English Bible**
> Copyright 2010, 2012 Logos Bible Software
>
> You can give away the Lexham English Bible, but you can't sell it on its
> own. If the LEB comprises less than 25% of the content of a larger work,
> you can sell it as part of that work.
>
> If you give away the LEB for use with a commercial product, or sell a
> work containing more than 1,000 verses from the LEB, you must annually
> report the number of units sold, distributed, and/or downloaded.
>
> You must always attribute quotations of the LEB.
>
> If you quote less than 100 verses of the LEB in a single work you can
> attribute it by simply adding **(LEB)** after the quotation. Longer
> quotations, or use of 100 or more verses in a single work, must be
> accompanied by the following statement:
>
> *"Scripture quotations marked (LEB) are from the Lexham English Bible.
> Copyright 2012 Logos Bible Software. Lexham is a registered trademark of
> Logos Bible Software."*
>
> In electronic use, link "LEB" and "Lexham English Bible" to
> lexhamenglishbible.com, and "Logos Bible Software" to logos.com. If all
> quotations are unmarked and from the LEB, you may remove "marked (LEB)
> are" from the statement.
>
> In support of non-English Bible translation, non-profit organizations may
> use 50% as the maximum portion the LEB may comprise of a work offered for
> sale. (This specifically allows the creation and commercial sale of
> diglot Bibles.)
>
> **Trademark**: Lexham is a registered trademark of Logos Bible Software.
> You may use LEB or Lexham English Bible to refer to the Lexham English
> Bible, but may not use the Lexham trademark as any part of the name of a
> larger work quoting or containing it.

## Plain-language summary (not a substitute for the text above)

| Question | Answer |
|---|---|
| Can I use the LEB for free, commercially or non-commercially? | Yes. |
| Can I sell the LEB text by itself? | No. |
| Can I sell a product that includes the LEB? | Yes, as long as the LEB is less than 25% of that product's content (50% for non-profit, non-English Bible translation work, e.g. diglot Bibles). |
| Do I have to report usage to Logos/Lexham Press? | Only if you (a) give away the LEB bundled with a commercial product, or (b) sell a work containing 1,000+ LEB verses. In either case, report units sold/distributed/downloaded annually. |
| How do I attribute a short quotation (<100 verses in one work)? | Add `(LEB)` right after the quotation. |
| How do I attribute a long quotation (100+ verses, or any electronic use)? | Use the full statement above, in full. |
| Do I need to hyperlink anything? | Yes, in electronic use: link "LEB"/"Lexham English Bible" to `https://www.lexhamenglishbible.com` and "Logos Bible Software" to `https://www.logos.com`. |
| Can I call my project "Lexham [something]" or use the Lexham logo/trademark in my project's name? | No. You can say your project *uses* the LEB or *Lexham English Bible*, but the Lexham trademark cannot be part of the name of your larger work. |

**This project's own name avoids the Lexham trademark for that reason** —
it's the "LEB Open Source Project" (referring to the translation by its
common abbreviation, not incorporating the registered "Lexham" mark into
the project's own branding). If you fork this for your own product, name
it accordingly.

## Usage tracking

If your project might cross the 1,000-verse or commercial-bundling
threshold, track your usage. See [`docs/ATTRIBUTION.md`](docs/ATTRIBUTION.md)
for copy-pasteable attribution snippets and a simple usage-counting
approach.

## No warranty on text accuracy

This pipeline includes automated structural validation (see
`output/leb/validation_report.json`) and spot-checks against the source,
but you are responsible for your own verification before shipping the text
in a production application, especially for liturgical, print, or
scholarly use. Report suspected transcription issues via a GitHub issue.
