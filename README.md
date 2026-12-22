# hark_academic

The academic architecture and urban design projects of Felipe E. Harker:
three projects from the Bachelor of Architecture at the University of
Houston, a page each. Served at **https://academic.felipeharker.org/**. Each
project also has a tile of its own on the portfolio's front page,
[felipeharker.org](https://felipeharker.org/), which links its page here.

One of four sites built to the same standard, each in its own repository:

| Site | Address | Repository |
|---|---|---|
| Portfolio, and the standards | https://felipeharker.org/ | [`hark_web`](https://github.com/felipeharker/hark_web) |
| Academic | https://academic.felipeharker.org/ | `hark_academic`, this one |
| Birding | https://birds.felipeharker.org/ | [`hark_birding`](https://github.com/felipeharker/hark_birding) |
| Resume | https://resume.felipeharker.org/ | [`hark_resume`](https://github.com/felipeharker/hark_resume) |

The design standard — the one shared stylesheet, its docs and its specimen
page — lives in `hark_web` and is served at
https://felipeharker.org/standards/. Every page here links
`https://felipeharker.org/standards/hark.css`; there is no copy of it here.
Every page also links the standard's one script,
`https://felipeharker.org/standards/hark.js`, which sets the page in the
design — sans or serif — the reader chose on felipeharker.org's front page.

## Layout

```
hark_academic/
  README.md
  AGENTS.md                   rules for coding agents (CLAUDE.md points here)
  MODELS.md                   the Rhino model standard, what each model holds, and the diagrams made from them
  wrangler.jsonc              the Cloudflare Worker that publishes site/
  render.yaml                 the Render service, recorded
  tools/
    site.mjs                  this site's address, and its running head's links
    serve.mjs                 serve site/ locally
    check.mjs                 check pages, links and published files
    rhino/                    the model standard as code, the scripts that build the models,
                              and the diagram plates' (diagram_specs, diagram_capture, compose_plates)
  source/                     working files, git-ignored (see its README)
  site/                       published, and nothing else
    index.html                one row per project
    _redirects                read by Cloudflare, not served: a folder's index page
    projects/<slug>.html      one page per project
    robots.txt                allow all; names the sitemap
    sitemap.xml               every page's address
    assets/
      og.jpg                  the front page's share card, 1200 x 630
      covers/<slug>.jpg       3:2 covers, 1500 x 1000 or smaller
      projects/<slug>/        the board images
```

## Projects

| Page | Images | Working files in `source/` |
|---|---|---|
| `projects/living-outside-the-box.html` | `lotb-01` … `lotb-13` | the board-set PDF; the Rhino model (100 MB), and v0.5.0 it was made from (144 MB) |
| `projects/dead-mall-fall.html` | `dmf-01` … `dmf-05`, `dmf-banner` | the board-set PDF; the Rhino model (17 MB) |
| `projects/collingsworth-marketplace.html` | `cmp-01` … `cmp-07` | the board-set PDF; the Rhino model (13 MB) |

The board-set PDFs are not published for now, and the pages do not link
them (`hark_web`, `planning/decisions.md`). The models share one standard —
layers, materials, blocks, views — for the drawings, diagrams and renders
made from them, and each project has five diagram plates drawn from its
model to one standard, kept in `source/` for now:
[`MODELS.md`](MODELS.md).

## Covers

One file per project, `site/assets/covers/<slug>.jpg`, named after its page.
For now no page shows them: every tile, here and on the portfolio's front
page, is a `.work-cover-placeholder` (`hark_web`, `planning/decisions.md`).
The files stay, so bringing a cover back is the `<img>` alone —
`assets/covers/<slug>.jpg` here,
`https://academic.felipeharker.org/assets/covers/<slug>.jpg` on the front
page.

## Sharing and search

Every page's `<head>` carries its canonical address and the card a link to
it shows when it is shared — Open Graph and Twitter meta, every address
absolute, its title and description the page's own. A project page's card is
its cover; the front page's is `assets/og.jpg`, a plain typographic card
(1200 x 630: the masthead's kicker, title and subtitle on white in the
standard's type). `robots.txt` allows everything and names `sitemap.xml`,
which lists every page.

## Running and checking

Node 20.9 or newer, nothing else.

```bash
node tools/serve.mjs
```

serves the site at http://localhost:8000/, straight from `site/`. The
stylesheet comes from felipeharker.org, and the site links lead to the live
sites. Before a commit:

```bash
node tools/check.mjs
```

## Adding a project

1. **The page.** Copy `site/projects/living-outside-the-box.html` to
   `site/projects/<slug>.html`. Replace the title, kicker, subtitle,
   dateline, description and every section. Keep the running head and the
   colophon as they are — Portfolio, then Academic with
   `aria-current="page"` — and add no back link: the running head is the
   way up. In the
   `<head>`, point the canonical link, `og:url` and `og:image` at the new
   page and its cover, repeat its title and description in `og:title` and
   `og:description`, and add its address to `site/sitemap.xml`.
2. **The images.** Board images go in `site/assets/projects/<slug>/`, named
   with a short abbreviation of the project and two digits in page order —
   `lotb-03.jpg` — as JPEG, 2000 px on the long edge or smaller. Each `<img>`
   gets an `alt`, and `loading="lazy"` unless it is the lead plate.
3. **The cover.** Crop the strongest image to 3:2, 1500 x 1000 or smaller, as
   `site/assets/covers/<slug>.jpg`. For now every tile shows a
   `.work-cover-placeholder` instead, so the new tiles do too, naming the
   project; the file waits for covers to return.
4. **The tile.** Copy one `<li class="work">` in `site/index.html` and fill in
   the title, one-sentence summary, the stack (place / kind of work) and both
   links. Update the abstract above the list if it counts the projects.
5. **The portfolio tile.** Every academic project has a tile of its own on
   felipeharker.org's front page too, in `hark_web`: copy one academic
   `<li class="work">` in `web/portfolio/site/index.html`, with the same
   title, summary and stack, `Academic` as its kind, and links to its page,
   `https://academic.felipeharker.org/projects/<slug>.html`. When covers
   return, its cover is `https://academic.felipeharker.org/assets/covers/<slug>.jpg`,
   never a copy.
6. **Working files.** Models and the board-set PDF go in `source/<slug>/`.
   Git ignores them; back them up separately. A model is built to the
   standard in [`MODELS.md`](MODELS.md) and saved as
   `source/<slug>/<slug>-model.3dm`.
7. **Check.** `node tools/serve.mjs` and look at the front page and the new
   page; then `node tools/check.mjs`.

There is no stylesheet of its own: everything on these pages is the shared
standard.

## Deploying

Cloudflare publishes `site/` as it is, from `main`: the Worker `hark-academic`,
static files with no script, set up in [`wrangler.jsonc`](wrangler.jsonc).
Workers Builds runs `node tools/check.mjs` on every push to `main`, and
deploys with `npx wrangler deploy` only if the check passes. Every file
answers at its own path; `site/_redirects`, which Cloudflare reads and does
not serve, has a folder's `index.html` answer at the folder.

The site is moving from Render. Until academic.felipeharker.org is pointed at the
Worker, Render still publishes the same folder and answers at that
address, as the rest of this section describes; `render.yaml` goes when the
Render service does.

A Render static site, `hark-academic`, deployed from `main` on every push:
no build step, publish directory `site`. The settings are recorded in
[`render.yaml`](render.yaml).

Its address is academic.felipeharker.org, the service's custom domain: a
Porkbun CNAME to hark-academic.onrender.com, an address Render no longer
serves (Render Subdomain: Disabled), so the site has one address. The old address, felipeharker.org/academic/, redirects
here, path and all, from `hark-site`, the portfolio's Render service.
