# moonhoa.com

The official portal of the Moon Homeowners Association. A parody.

Built with [Hugo](https://gohugo.io/) and deployed to GitHub Pages by `.github/workflows/site.yml`.

## Work on it

```sh
hugo server                                   # preview at http://localhost:1313
hugo --minify && python3 scripts/check_site.py public
```

## Where things live

| To change | Edit |
|---|---|
| Publish a notice | add a file to `content/notices/` (`urgent: true` pins it to the home page; `pinUntil: YYYY-MM-DD` unpins it on that date) |
| Rules, community, board pages | `content/*.md` |
| Letter generator violations | `data/violations.yaml` (each gets a `/served/<id>/` share page and preview image at build time) |
| Letter pages for an occasion (`/letter/valentine/`) | `content/occasions/`; `preset:` is the violation chosen |
| Share buttons | `assets/js/share.js`, `layouts/_partials/share.html` (letter, certificate, dues, appeal and quiz pages) |
| New Resident Quiz questions | `data/quiz.yaml` |
| Appeal outcomes | `assets/js/appeal.js` |
| Link preview images | `ogImage:` in front matter picks `static/og/<name>.png`; source is `scripts/og-cards.html`. Pages without one get their title drawn on `assets/og/page-base.png` |
| Notice for a later day | give it a future `date`; the nightly rebuild publishes it |
| Look and feel | `assets/css/main.css`, `layouts/` |
| Charter | `content/charter.md`, then regenerate `static/lunar-residential-charter.pdf` by printing `/charter/` to PDF |
| Charter Volumes II to XII | `content/volumes/` (`spine:` is the short title on the bookshelf; order and thickness are worked out at build time) |
| Printable forms | `data/forms.yaml`, then `scripts/forms/build.py`; listed at `/forms/` |
| Appendix Q (847 pages) | `scripts/appendix-q/build.py` |

Every change goes through a pull request. Commit as `Moon HOA Board <board@moonhoa.com>`. Once the checks pass, fast-forward `main` to the branch (`git push origin HEAD:main`). Do not use GitHub's merge button, which stamps a personal account on the commit.
