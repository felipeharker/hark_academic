# Models

A Rhino model of each academic project, built to one standard so that the
drawings, diagrams, maps and renders made from them later look like one
family. The models are working files: they live in `source/<slug>/`, which
git ignores, and nothing on the site links them. This page is the standard
and the record of what each model holds. The scripts that set the standard
down and build the models are in [`tools/rhino/`](tools/rhino/). The first
graphics made from them, five diagram plates per project, follow the
standard in [Diagrams](#diagrams).

The level of detail is the portfolio's: enough to show the idea of each
project clearly — massing, structure, facades, landscape, the strategies the
boards argue for — and no more. A model is a source of graphics, not a set
of construction documents.

## The models

| Project | File, in `source/<slug>/` | Objects | Size | What it is |
|---|---|---|---|---|
| Living Outside the Box | `living-outside-the-box-model.3dm` | 36,389 | 100 MB | v0.5.0's model (August 2026), brought to the standard; the geometry is untouched |
| Dead Mall Fall | `dead-mall-fall-model.3dm` | 2,820 | 17 MB | New. The Northgreens master plan as urban massing |
| Collingsworth Marketplace | `collingsworth-marketplace-model.3dm` | 2,056 | 13 MB | New. The three blocks along the Collingsworth St promenade, building by building |

`living_outside_the_box_v0.5.0.3dm` stays beside its successor, unchanged.
Each model's **Notes** panel says what it shows, what was measured and what
was estimated; the summaries are below.

## The standard: hark-model 1.0

### Units, origin, location

- **Inches**, absolute tolerance 0.01, angle tolerance 1°.
- **North is +Y.** z = 0 is grade at the site.
- **The origin is a point that means something:** the centre of the
  promenade (Collingsworth), the crossing of the two promenades in the
  central park (Dead Mall Fall); v0.5.0's own origin (Living Outside the Box).
- **The Earth anchor point** is set to the site's latitude and longitude, and
  the **sun** to it, on 21 April at 3 pm local, so a sun study or a map
  starts from the right place. The background is white and the ground plane
  catches shadows only.

### Layers

Seven top-level layers, always present, in this order. A sublayer exists only
when it holds something. Colour, material, print width and print colour are
set by layer, and every object is by layer. Every layer stores its purpose
as layer user text, `HARK_PURPOSE`.

| Layer | Holds |
|---|---|
| `00_REFERENCE` | Board images placed to scale (`Underlay`) and linework read off the boards (`Trace`). Hidden and locked; never rendered. |
| `10_CONTEXT` | The city as found: `Ground`, `Terrain`, `Street`, `Block`, `Building`, `Highway`, `Water`. Plain and light. |
| `20_ARCHITECTURE` | What was designed, by element: `Massing`, `Slab-Floor`, `Slab-Roof`, `Roof`, `Wall`, `Wall-Brick`, `Wall-Metal`, `Structure`, `Glazing`, `Glazing-Mullion`, `Window-Sash`, `Door`, `Railing`, `Railing-Glass`, `Vent-Grate`, `Circulation`, `Canopy`, `Solar-PV`, `Skylight`, `Fit-Out`, `Core`. |
| `30_LANDSCAPE` | What was designed outside: `Hardscape`, `Hardscape-Accent`, `Street`, `Lawn`, `Planting`, `Water`, `Tree` (with `Canopy`, `Canopy-Dark` and `Trunk` inside the tree blocks), `Lighting`, `Site-Furniture`. |
| `40_ENTOURAGE` | Scale: `People`, `Vehicle`. Off in diagram views. |
| `50_DIAGRAM` | Overlays for diagrams, one sublayer set per diagram: programme, districts, networks, and Living Outside the Box's five diagram sets. Off by default. |
| `60_ANNOTATION` | `North`, `Label` (text dots naming each part), `Section` (clipping planes at the boards' sections). Labels and sections are off by default. |

Elements are named by what they are, never by project, so a material, a line
weight or a script written for one model works on all three.

### Materials

One physically based palette, made once per model and shared by every layer
that uses it: `MAT-CONTEXT`, `MAT-GROUND`, `MAT-ASPHALT`, `MAT-CONC-LT`,
`MAT-CONC-GREY`, `MAT-CONC-DARK`, `MAT-PAVING`, `MAT-BRICK`,
`MAT-METAL-CLAD`, `MAT-METAL-ANTHRACITE`, `MAT-METAL-DARK`,
`MAT-GLASS-CLEAR`, `MAT-GLASS-TINT`, `MAT-WOOD-OAK`, `MAT-PV`,
`MAT-TERRAIN`, `MAT-LAWN`, `MAT-PLANTING`, `MAT-FOLIAGE`,
`MAT-FOLIAGE-DARK`, `MAT-BARK`, `MAT-WATER`, `MAT-FIGURE`, `MAT-DGM-CUT`,
`MAT-DGM-GHOST`, and the diagram palette `MAT-DGM-1` to `MAT-DGM-6` (blue,
orange, crimson, green, purple, ochre: the same order in every model).
Display colours follow the materials, so Shaded reads like Rendered. Values
are in `MATERIALS` in `tools/rhino/hark_model_standard.py`.

### Blocks

One library, identical in every model, inserted at its base on the ground:
`BLK-TREE-CANOPY` (24 ft canopy at scale 1, scaled to the plan's canopy),
`BLK-TREE-COLUMNAR`, `BLK-TREE-PALM`, `BLK-LAMP-STREET`, `BLK-LAMP-PED`,
`BLK-BOLLARD`, `BLK-BENCH`, `BLK-TABLE-SET`, `BLK-UMBRELLA`,
`BLK-BUS-SHELTER`, `BLK-SIGN-TOTEM`, `BLK-PERSON`, `BLK-CAR`, `BLK-BUS`.
A project may add its own (`BLK-MARKET-STALL`). Unused blocks are purged.

### Views and layer states

Every model has the same named views: `PLAN`, `AXO-SE`, `AXO-SW`, `AXO-NE`,
`AXO-NW` (true isometric), `PERSP-AERIAL`, `PERSP-EYE`, and its own after
them: elevations and sections at the boards' (`ELEV-…`, `SECTION-…`), a
second perspective (`PERSP-…`), each diagram's view (`DGM-…`).

Every model has the layer states `MODEL` (the default: everything but the
reference, the diagrams, the labels and the section planes), `MODEL-LABELLED`
and its own `DIAGRAM-…` states; a model with an underlay has `UNDERLAY` too,
which shows the board under the model with the ground switched off.

### Metadata

Document User Text: `HARK_STANDARD`, `HARK_PROJECT`, `HARK_SLUG`,
`HARK_ABBR`, `HARK_LOCATION`, `HARK_LATLON`, `HARK_SOURCES`,
`HARK_MODEL_VERSION`, `HARK_UPDATED`, `HARK_UNITS`. Objects carry names a
reader can search for ("03 WorkLodge", "Residential A12") and user text
where it helps (block, district, storeys, height).

### The check

`audit()` in the standard reports anything off it: an object on a top-level
layer or not by layer, an invalid object, a layer outside the seven, an
empty sublayer, an unused palette material or block. Every model passes it
with nothing to report.

## What each model holds

### Living Outside the Box

Caixa Social: the boxes, their walls, windows, doors and vents, the
cantilevered slabs, terraces and railings, the walkways every three levels,
the glazed cores, and the terrain. v0.5.0's geometry is untouched; it now
sits on the standard's layers, its 45 render materials (copies of 11
finishes) are the palette's 11, its empty layers are gone, and its five
diagram sets — wall types, module, unit section, cluster, circulation — are
under `50_DIAGRAM`, each with its view and layer state. Its groups, names,
annotation styles and generator data (Document User Text `lotb.v03.*`,
`lotb.v04.*`) are kept. North is assumed to be +Y; the location is
approximate.

### Dead Mall Fall

Northgreens, the neighbourhood the studio proposed in place of Greenspoint
Mall: perimeter blocks of courtyard housing over glazed ground floors, six
towers, Green Central Haven with its lakes and paths, Park Avenue and the
central axis as promenades, Gardens Park, Greens Playground, Oasis Park, the
sports park, the Marshlands along the bayou, the Energy Centre's sheds with
PV, street trees on every block, and I-45, Beltway 8 and the context around
them. Diagrams: districts (residential, Greens Commerce, Energy Centre,
towers) and the street network; section planes at the boards' four street
sections.

The master plan exists on the boards only as a picture, with some vector
linework (curbs, paths, lakes) on board 6. The scale, 2.85 ft per plan pixel,
comes from the site's 208.8 acres (board 1) and the sports park's regulation
pitches, which agree within 5 percent. 35 building envelopes come from the
plan's roofs and 21 were read by hand where trees cover them. Heights follow
the boards' "low-rise, mid-rise, towers": rings of 5–7 storeys, bars of 4–5,
towers of 16, the Energy Centre two. Tower positions are approximate.

### Collingsworth Marketplace

The Work + Social, Dine + Rec and Shopping blocks, each building named as on
board 2: the reused warehouse (Collingsworth Market) with its trusses, overhead
doors, clerestories, skylights and PV, the open shed, the stage, the
artisan market's string lights, Northside Springs, the dog park, the
promenade's paving, planting and cypress, the street and pedestrian lights
the plan draws on every block, and the neighbouring blocks. Diagram: the
three blocks in board 2's colours; section planes at the boards' cuts.

The neighbourhood plan on board 1 is vector and was read exactly (288 pt =
256 ft). Heights and facades come from the elevations and sections (the
warehouse: eaves 22 ft, ridge 39 ft; WorkLodge 58 ft in three storeys). The
Shopping block's heights are estimated from the axon.

## Rebuilding

Each new model is built by script, so it can be rebuilt after a change to
the standard or the data. With Python 3, PyMuPDF, numpy and Pillow:

```bash
python tools/rhino/extract_cmp.py
```

```bash
python tools/rhino/extract_dmf.py
```

read the board-set PDFs into `source/<slug>/build/` (data and underlay).
Then, in Rhino 8's script editor (Python 3), with `doc` the active document:

```python
HARK_ACADEMIC = r"...\hark_academic"                           # this repository, on your disk
T = HARK_ACADEMIC + r"\tools\rhino"
exec(open(T + r"\hark_model_standard.py", encoding="utf-8").read())
exec(open(T + r"\build_cmp.py", encoding="utf-8").read())    # or build_dmf.py
print(build(doc))                                              # the check: [] is clean
save_model(doc, SRC_CMP + r"\collingsworth-marketplace-model.3dm")   # SRC_DMF for Dead Mall Fall
```

`restructure_lotb.py` does the same for Living Outside the Box from v0.5.0
(`restructure(doc)`, then `save_model(doc, TARGET, hero="PERSP-AERIAL",
mode="Rendered")`: its terrain is a mesh, and Rendered does not draw its
wires).

## A model for a new project

Start from `setup(doc, project)` in the standard: the layers, palette,
blocks, metadata, location and sun come with it. Model on the standard's
layers, add the standard views and layer states, record what was measured
and what was estimated in the Notes, and save to
`source/<slug>/<slug>-model.3dm` once `audit(doc)` reports nothing.

## Diagrams

Five plates per project, made from its model, the same five in the same
order and drawn the same way, so the three projects read as one set:

| Plate | Shows | Projection | Footer |
|---|---|---|---|
| `01` Site Plan | the project in its setting, the parts named | plan, north up | north arrow, graphic scale |
| `02` Axonometric | the whole, in three dimensions, the parts named | isometric from the south-east | north arrow, "not to scale" |
| `03` the project's organisation | programme, districts, or houses, in the diagram palette | the axonometric, or the plan | as its projection |
| `04` Movement | how people move through it: streets, paths, walkways, lifts | the plan, or the axonometric | as its projection |
| `05` Section | a cut through its heart | section, the direction named | graphic scale |

They are working files for now, in `source/<slug>/diagrams/`: the
3000 x 2000 master (`<abbr>-NN-<key>.png`), a 2000 x 1333 JPEG for the web
(`<abbr>-NN-<key>.jpg`) and the raw captures they were made from
(`capture/`). `source/diagrams-contact-sheet.png` puts all of them side by
side for review. No page shows them yet.

### The plate

- **3:2, white, 120 px margins** on the 3000 px master.
- **Head:** the project in brackets, in IBM Plex Mono capitals; the title in
  Inter, Title Case; one sentence under it saying what the drawing argues;
  the place and the projection at the right, in mono capitals ("SECTION,
  LOOKING WEST"); an ink rule.
- **Foot:** a hairline; at the left the north arrow (plans and
  axonometrics) and the graphic scale (plans and sections: 0, u, 2u, 4u
  feet, u the first of 5, 10, 20, 25, 50, 100, 200, 250… long enough to read),
  or "NOT TO SCALE"; at the right the legend, one swatch per colour that is
  on the plate, and nothing else.
- **Callouts:** two to six. An ink dot on the thing, a straight leader, a
  short horizontal shoulder, and the label in Inter with a white halo,
  sentence case, a few words. Labels sit outside the drawing where there is
  room and never run past the margins.
- **Type** is the site's: Inter and IBM Plex Mono, read from
  `source/fonts/` (third-party, so not committed; Segoe UI and Consolas
  stand in without them).

### The drawing

- **One display mode, `HARK-DIAGRAM`:** flat colour lit from the camera,
  edges in a darker shade of each object's colour, no isocurves, tangent
  edges or mesh wires, white background. Every capture is 5600 px wide, so
  line weights match from plate to plate.
- **Colour, two passes:** each view is captured once in colour and once with
  every object white (`HARK-DIAGRAM-LUMA`). The plate divides one by the
  other, so every fill comes out at its own colour from any angle; an
  axonometric keeps 15 percent of the shading so its faces read, and a plan
  keeps none.
- **The drawing palette:** new and reused buildings white, neighbours
  ghosted (236, 236, 234), landscape light green, water and glazing light
  blue, paving and terrain off-white (`DRAWING` in `diagram_capture.py`).
- **Emphasis** uses the standard's diagram palette, `DGM 1` to `6` (blue,
  orange, crimson, green, purple, ochre), in that order; on an emphasis
  diagram everything else is ghosted. Networks a model draws too thin to
  read (Dead Mall Fall's streets and trails) are drawn on the plate as
  smooth lines in the same colours.
- **Sections** are cut by a clipping plane made for the capture (or the
  model's own at the boards' section). Rhino keeps what lies on the side the
  plane's normal points to, so the camera stands on the other side, looking
  along the normal. The cut is drawn in one poché, (40, 40, 40) — the
  legend's "Cut" — and a slice of 40 to 110 feet beyond it in elevation.
  Living Outside the Box's terrain is drawn as a block of hillside (trimmed,
  with sides and a base) so its axonometrics stand on ground and its
  section fills the ground in grey, with contours every 10 feet.

### Making them again

The model is changed in memory only, put back after each plate, and never
saved. In Rhino 8's script editor (Python 3), with the project's model open:

```python
HARK_ACADEMIC = r"...\hark_academic"                             # this repository, on your disk
T = HARK_ACADEMIC + r"\tools\rhino"
for f in ("hark_model_standard.py", "diagram_capture.py", "diagram_specs.py"):
    exec(open(T + "\\" + f, encoding="utf-8").read())
run_project(doc, "cmp", SPECS["cmp"],                              # "dmf", "lotb" likewise
            HARK_ACADEMIC + r"\source\collingsworth-marketplace\diagrams\capture")
```

Then, with Python 3, numpy and Pillow:

```bash
python tools/rhino/compose_plates.py cmp dmf lotb
```

What each plate shows — view, layers, colours, callouts, legend — is plain
data in `tools/rhino/diagram_specs.py`; a change to a plate is a change
there, and a new project is a new entry with the same five plates.
