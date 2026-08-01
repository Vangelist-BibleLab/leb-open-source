# Attribution snippets & usage tracking

Copy-pasteable attribution for the Lexham English Bible (LEB), per the terms
in [`LICENSE-DATA.md`](../LICENSE-DATA.md). Choose the short form or long
form based on how much LEB text your project displays.

## When to use which form

- **Short form**: your app/work quotes **fewer than 100 verses** of the LEB
  in total, and is not an "electronic use" that renders the full Bible
  (e.g. a blog post quoting a few verses).
- **Long form**: your app/work quotes **100 or more verses**, OR is an
  electronic Bible-reading product/app (like a Bible reading PWA) that
  renders LEB text generally — this is effectively always the long form
  for a Bible app.

When in doubt, use the long form — it's always compliant, just more verbose.

## Short form

Plain text:
```
(LEB)
```

Usage example: `"For God so loved the world..." (LEB)`

## Long form (required for Bible apps / 100+ verses)

Plain text:
```
Scripture quotations marked (LEB) are from the Lexham English Bible. Copyright 2012 Logos Bible Software. Lexham is a registered trademark of Logos Bible Software.
```

Markdown, with required hyperlinks:
```markdown
Scripture quotations marked (LEB) are from the [Lexham English Bible](https://www.lexhamenglishbible.com). Copyright 2012 [Logos Bible Software](https://www.logos.com). Lexham is a registered trademark of Logos Bible Software.
```

HTML, with required hyperlinks:
```html
<p>
  Scripture quotations marked (LEB) are from the
  <a href="https://www.lexhamenglishbible.com" target="_blank" rel="noopener">Lexham English Bible</a>.
  Copyright 2012 <a href="https://www.logos.com" target="_blank" rel="noopener">Logos Bible Software</a>.
  Lexham is a registered trademark of Logos Bible Software.
</p>
```

React/JSX component:
```jsx
export function LebAttribution() {
  return (
    <p className="text-xs text-muted-foreground">
      Scripture quotations marked (LEB) are from the{" "}
      <a href="https://www.lexhamenglishbible.com" target="_blank" rel="noopener noreferrer">
        Lexham English Bible
      </a>
      . Copyright 2012{" "}
      <a href="https://www.logos.com" target="_blank" rel="noopener noreferrer">
        Logos Bible Software
      </a>
      . Lexham is a registered trademark of Logos Bible Software.
    </p>
  );
}
```

If **all** quotations displayed are LEB (unmarked, e.g. a single-translation
reader view), you may drop "marked (LEB) are" from the statement:

```
Scripture quotations are from the Lexham English Bible. Copyright 2012 Logos Bible Software. Lexham is a registered trademark of Logos Bible Software.
```

## Where to put it in a reader app

- **Verse-level**: if you show a translation picker or parallel view (LEB
  alongside CSB/NIV/NKJV), tag each verse block with the short form `(LEB)`
  inline, and link to a full "Sources & Licenses" page for the long form.
- **App-level**: put the long-form statement (with hyperlinks) on an
  About / Sources / Licenses screen that's reachable from the main
  navigation — this satisfies the "electronic use" hyperlink requirement
  without repeating the full statement on every verse.
- **Per-translation metadata**: this project stores the copyright string on
  every verse object's `copyright` field (see `output/leb/api_bible_schema/`)
  so your app can render it dynamically per translation, exactly the way
  API.Bible's own `copyright` field works for CSB/NIV/NKJV.

## Usage tracking (for the 1,000-verse / commercial-bundling threshold)

You must report annually to Logos/Lexham Press if you:
- give away the LEB bundled with a commercial product, or
- sell a work containing 1,000+ LEB verses.

A simple way to self-monitor: since this pipeline outputs the full LEB
(31,083 verses) any time your product is commercial and includes the full
text, you're already over the threshold and reporting applies. Track:

1. Whether your product/app is sold or monetized (subscriptions, one-time
   purchase, ads, etc.) — if yes, and it includes LEB text, reporting applies
   at any usage over 1,000 verses (which a full Bible reader always exceeds).
2. Units sold, distributed, or downloaded per year.

Keep this simple counter in your own analytics and report it to Logos Bible
Software / Lexham Press annually per the license terms. This repository
does not automate that reporting since it depends on your product's own
distribution/sales data — see [lexhamenglishbible.com](https://www.lexhamenglishbible.com)
for current contact details to file the report.
