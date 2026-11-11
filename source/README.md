# Working files

Models, board-set PDFs and other sources for the academic projects, one
folder per project slug. Nothing here is published, and git ignores
everything in this folder except this README: these files are large, change
outside the site, and some are over GitHub's 100 MB limit.

    living-outside-the-box/    board-set PDF; living-outside-the-box-model.3dm (the model, to the
                               standard); living_outside_the_box_v0.5.0.3dm (the model it was made from)
    dead-mall-fall/            board-set PDF; dead-mall-fall-model.3dm; build/ (plan data and underlay)
    collingsworth-marketplace/ board-set PDF; collingsworth-marketplace-model.3dm; build/ (plan data and underlay)
    <slug>/diagrams/           the five diagram plates (PNG master, JPEG), and capture/, the raw views
    diagrams-contact-sheet.png every plate side by side, for review
    fonts/                     Inter and IBM Plex Mono (third-party), the plates' type

The models are built to one standard, and the diagrams drawn from them to
another, both described in `../MODELS.md`; the scripts that make them, and
remake `build/`, are in `../tools/rhino/`.

Back this folder up separately: git does not.
