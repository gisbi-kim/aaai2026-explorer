# AAAI-26 Explorer

The Fortieth AAAI Conference on Artificial Intelligence took place in Singapore on 20–27 January 2026. This index covers 4,417 published papers across 49 technical sections of the [AAAI Press proceedings, volume 40](https://aaai.org/proceeding/aaai-40-2026/).

| Track | Issues | Papers |
| --- | --- | ---: |
| Main Technical Track | 1–43 | 4,149 |
| AI Alignment | 44 | 106 |
| AI for Social Impact | 45 and the first section of 46 | 162 |
| Total | | 4,417 |

Volume 40 also contains 19 Senior Member Presentations in issue 46 and 484 other items in issues 47–48. The index excludes these sections, including IAAI, EAAI, journal presentations, demonstrations, student abstracts and consortia. The counts describe published records. The total does not establish how many submissions were accepted.

## Sources and matching

- [AAAI Press](https://aaai.org/proceeding/aaai-40-2026/) supplies the technical section names and their order. The `session` field identifies the proceedings section and `code` gives the volume and issue. The index makes no assumptions about presentation times, rooms or formats.
- [Crossref](https://api.crossref.org/journals/2374-3468/works?filter=from-pub-date:2026-01-01,until-pub-date:2026-12-31&select=title,DOI,issue,volume,page&rows=1) supplies the publisher's titles, author lists, article identifiers, DOIs and page ranges. The index follows publication order, including the two occurrences of the same author name in article 37523. Names are preserved as deposited. Each article links to its AAAI Press HTML landing page.
- [OpenAlex](https://api.openalex.org/works?filter=primary_location.source.issn:2374-3468,publication_year:2026&select=doi,title&per_page=1) supplies raw affiliation strings. Each match requires the same DOI, normalized title and full author list in order. Every indexed paper has a match. Separate lines become individual labels, deduplicated within a paper without regard to capitalization. Departments, labs and abbreviations remain as listed. A count of distinct labels can exceed the number of institutions.
- [AAAI's awards list](https://aaai.org/about-aaai/aaai-awards/aaai-conference-paper-awards-and-recognition/) matches 12 papers by normalized title. These include five Outstanding Paper Awards, three special-track Best Paper Awards and four Best Poster Awards.

The builder verifies page breaks for the three issues that span multiple sections. In issue 17, Data Mining & Knowledge Management I begins on page 14,441. In issue 43, Reasoning under Uncertainty begins on page 36,601 and Search and Optimization on page 36,785. Issue 46 ends its AI for Social Impact section on page 39,664. Senior Member Presentations begin on page 39,666.

The dataset contains only public metadata. It excludes abstracts, email addresses, full papers and PDF links. Some research groups use an @ sign in their official names.

## Rebuild

Run from this directory with Python 3.10 or later.

```sh
python -m pip install requests beautifulsoup4
python build.py
python build.py --check
```

The builder uses the public proceedings and awards pages and paginated public metadata from Crossref and OpenAlex. If AAAI's website temporarily rejects a request, the builder prints a warning and uses the section names or award titles recorded on 27 December 2026. It validates track counts, section boundaries, bylines, affiliations, awards, identifiers and URLs before writing `data.json`. If a source changes, inspect the affected records before updating the checks. The `--check` option validates an existing file offline.

## Using the explorer

[Open the explorer](https://gisbi-kim.github.io/aaai2026-explorer/) · [All conferences](https://gisbi-kim.github.io/conference-explorers/) · [Trends](https://gisbi-kim.github.io/aaai2026-explorer/#trends)

Use the search box to match every entered word across the public metadata. Choose a filter or select a name, section or chart bar to narrow the list. Copy link preserves the view and filters. Bookmarks are kept in this browser only. CSV exports all matching rows across pages.

The charts count distinct records per exact label. Names can have variants or refer to different people. Title terms are lowercased words with a common-word exclusion list. Counts reflect the indexed snapshot. They do not estimate acceptance rates.

The static frontend uses `index.html`, `style.css`, `app.js`, the APRL theme and mascot, and `data.json`. GitHub Pages serves the root of `main`. To verify a refresh, compare the total and section filters with the source, test search and bookmarks, and check that the row count of a filtered CSV matches the displayed total.
