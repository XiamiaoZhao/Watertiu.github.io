# Xiamiao Zhao — Academic Homepage

赵夏淼的学术主页，展示组合数学与图论研究、论文及学术经历。

Website: https://xiamiaozhao.github.io/Watertiu.github.io/

## Content

- Chinese / English language switching (English by default)
- Research interests, education, research visit, honors, and academic contact
- Personal portrait and a concise introduction
- Eight published papers and 32 preprints / manuscripts (one marked withdrawn)
- Paper filters, short research overviews, journal / arXiv links, and BibTeX citations
- Responsive layout, keyboard navigation, and print styles
- A bilingual CV studio for mathematics faculty applications and LLM research internships
- Fresh profile/publication data on each PDF export, with published papers only
- Optional application details saved in the current browser, with JSON backup and restore

## Updating the website

Public biographical data, education, visits, honors, CV summaries, and verified contributions are in `assets/profile.json`. The homepage and PDF studio both read this file. Update `expectedGraduation` there to change the default graduation date; keep dates out of summary prose to avoid stale duplicate dates. The current June 2028 graduation date and Python skill were confirmed by the owner on November 25, 2026.

Paper records are in `assets/publications.json`; the downloadable bibliography is `publications.bib`. A PDF export always fetches both JSON files again with `cache: no-store` and includes only `status: "published"` records. Future publication years are retained when they belong to an already published journal volume. `contributions[].publicationId` links the CV's research experience to a published paper. The scButterfly contribution is limited to participation in results analysis.
Keep the static paper list in `index.html` in sync when editing paper data so it remains available without JavaScript and can be indexed by search engines.

The CV studio is in `assets/resume-ui.js`, with styles in `assets/resume.css`; `assets/resume-pdf.js` creates selectable-text, A4 PDFs directly in the browser. Chinese fonts and PDF libraries load only when a PDF is requested. Public profile data belongs in `profile.json`; personal application additions stay in the browser's `xz-resume-supplements-v1` localStorage item and are never uploaded by the studio. Use its backup/import controls to move those additions to another device. Empty supplementary sections are omitted. Dependencies and font licenses are recorded in `assets/vendor/THIRD-PARTY-NOTICES.txt`.

The workflow in `.github/workflows/static.yml` publishes to GitHub Pages when the `main` branch changes. In repository **Settings → Pages**, the publishing source should be **GitHub Actions**.

## Content sources

Education, research visit and honors were supplied in the owner's 2026 scholarship application. The portrait was supplied by the owner. Academic contact is from the author's public arXiv paper [2608.04615](https://arxiv.org/abs/2608.04615). Paper metadata was checked against the full Google Scholar profile, arXiv author records, and journal / DOI metadata on January 1, 2027.

All 41 records on the owner’s [Google Scholar profile](https://scholar.google.com/citations?user=CRjqCMsAAAAJ&pagesize=100) are represented by 39 distinct works. One additional work, arXiv:2612.44353, is listed from the arXiv author record. The homepage therefore contains 40 works: eight published papers and 32 preprints / manuscripts, including one withdrawn record. The duplicate Scholar records for the edge-pancyclic paper and arXiv:2608.17134 are merged. Each Scholar record remains associated with its work in `assets/publications.json`.

The two Berge-matching journal articles are distinct works: DOI `10.1016/j.disc.2026.115403` has Yichen Wang as first author; DOI `10.1016/j.disc.2026.115540` has Xiamiao Zhao as first author and cites the former article. arXiv:2510.05422v1 is an earlier combined manuscript; its later version corresponds to the first article. The second article therefore uses a version-specific `relatedPreprint` link rather than the first article’s canonical arXiv identity. Do not merge these two published works by their shared earlier arXiv number.

arXiv:2601.09500 is explicitly marked withdrawn following the author’s notice dated February 28, 2026; its latest PDF link is suppressed. Its result is covered by Dániel Gerbner’s DOI `10.1016/j.ejc.2024.104071`, which is a reference, not a Zhao-authored publication. arXiv:2607.04357 is covered by the already listed arXiv:2607.10779; the latter retains its current arXiv v2 title, *Counting Cycles in Graphs with Bounded Circumference*. The Scholar-listed manuscript *Cycles are Turán-Good* retains its public PDF link and unspecified year.

The January check read all 41 Scholar rows and all 36 arXiv author records. Seven new preprints were added: arXiv:2612.44353, 2612.32993, 2612.24129, 2612.35800 and 2612.25514, plus Hexagon:2612.00389 and 2612.00292. The two Hexagon papers have distinct statements and author lists from the bipartite leading-coefficient paper; they are retained separately. The introduction and reference [12] of [arXiv:2612.24129](https://arxiv.org/html/2612.24129v1) explicitly cite Hexagon:2612.00389 as the earlier finite-family result. Primary-source posting dates supply their 2026 years, including the Scholar row without a year. No new formal journal publication was confirmed; the eight published records and the published-only PDF selection are unchanged. Crossref posted-content records are not treated as journal publications.

The original `2.html` page remains available.

