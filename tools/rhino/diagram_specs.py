# -*- coding: utf-8 -*-
"""
The diagram set: five plates per project, the same five in the same order,
drawn the same way. Plain data, read by diagram_capture.py inside Rhino (the
views, layers, colours, anchors) and by compose_plates.py outside it (titles,
callouts, legends, scales). Points are in feet in the model's coordinates.

  01 Site Plan       plan, north arrow and graphic scale
  02 Axonometric     from the south-east, the parts named
  03 Organization    what the project is made of, in the diagram palette
  04 Movement        how people move through it
  05 Section         a cut through its heart: the cut in poché, a slice beyond, graphic scale
"""

# --- the plate's colours: the drawing palette (diagram_capture.DRAWING) and
# the standard's diagram palette, MAT-DGM-1..6, the same in every model -----
DGM = {1: (59, 110, 180), 2: (236, 120, 72), 3: (164, 32, 52), 4: (92, 150, 80), 5: (128, 96, 168), 6: (222, 178, 52)}


def tint(rgb, k):
    """rgb mixed with white: k = 0 is white, 1 is the colour."""
    return tuple(int(round(255 - (255 - c) * k)) for c in rgb)


# the legend keys every site plan and axonometric shares
NEW = ("New and reused buildings", (255, 255, 255))
CONTEXT = ("Neighbouring buildings", (236, 236, 234))
GREEN = ("Lawn, planting and trees", (206, 222, 186))
PAVING = ("Paving and plazas", (240, 238, 234))
WATER = ("Water", (196, 218, 230))
PV = ("Photovoltaics", (92, 104, 126))
BRICK = ("Brick", (226, 190, 172))

ENTOURAGE_OFF = ["40_ENTOURAGE"]
LIGHTS_OFF = ["30_LANDSCAPE::Lighting"]


LOTB_PATCH = (900, 1560, 1670, 2000)       # the block of hillside the axonometrics stand on, feet


def ft(x, y, z=0.0):
    return (x * 12.0, y * 12.0, z * 12.0)


def bft(u, v, z=0.0):
    """Dead Mall Fall: a master-plan pixel to model inches."""
    return ((u - 1010) * 2.85 * 12.0, -(v - 715) * 2.85 * 12.0, z * 12.0)


LOTB_FRAME = (ft(900, 1560, 68), ft(1670, 2000, 352))

SPECS = {
    # ======================================================================
    "cmp": dict(
        name="Collingsworth Marketplace", slug="collingsworth-marketplace",
        place="Near Northside, Houston, TX",
        plates=[
            dict(id="01", key="site-plan", kind="plan", title="Site Plan",
                 subtitle="Three blocks along the Collingsworth St promenade, between Irvington and the neighbourhood",
                 camera=dict(top=True), frame=(ft(-470, -165), ft(445, 150, 1)),
                 off=ENTOURAGE_OFF + LIGHTS_OFF,
                 callouts=[("Collingsworth Market", ft(-4, 71.4, 39), (60, -150)),
                           ("Shared Outdoor Dining", ft(-201, 71.4, 39), (-40, -170)),
                           ("Boomtown Coffee Co.", ft(-366, 71, 28), (-60, -150)),
                           ("Northside Springs", ft(185, 94, 0), (40, -170)),
                           ("Artisan Market", ft(-64, -48, 0), (-140, 230)),
                           ("Bosewell Greens + Stage", ft(78, -83, 33), (60, 200)),
                           ("WorkLodge", ft(-266, -82, 58), (-30, 220)),
                           ("Moore St. Dog Park", ft(-396, -80, 0), (-60, 250)),
                           ("Collingsworth St promenade", ft(300, -4, 0), (40, 260))],
                 legend=[NEW, CONTEXT, BRICK, PV, GREEN, PAVING]),
            dict(id="02", key="axonometric", kind="axon", title="Axonometric",
                 subtitle="The reused warehouse at the centre, offices and dining to the west, shops to the east",
                 view="AXO-SE", frame=(ft(-430, -130), ft(415, 120, 45)), off=ENTOURAGE_OFF,
                 hide_lights_outside=(ft(-425, -125), ft(415, 115)),
                 callouts=[("Collingsworth Market: the warehouse, reused", ft(-60, 90, 39), (-260, -230)),
                           ("PV on the south slope", ft(40, 50, 33), (200, -260)),
                           ("String lights over the artisan market", ft(-88, -29, 18), (-330, 120)),
                           ("Stage under a PV canopy", ft(78, -83, 33), (160, 170)),
                           ("WorkLodge, three storeys", ft(-266, -82, 58), (-260, -60)),
                           ("Kaboom Books", ft(203, -80, 30), (120, 210)),
                           ("Bike Barn", ft(367, -80, 25), (160, 120))],
                 legend=[NEW, CONTEXT, BRICK, PV, GREEN, PAVING]),
            dict(id="03", key="program", kind="axon", title="Program",
                 subtitle="Each block serves one part of the day: work, dining and recreation, shopping",
                 view="AXO-SE", frame=(ft(-430, -130), ft(415, 120, 45)), off=ENTOURAGE_OFF + LIGHTS_OFF,
                 emphasis=[dict(color=DGM[1], match=dict(user=("BLOCK", "Work + Social"), layer="20_ARCHITECTURE")),
                           dict(color=DGM[2], match=dict(user=("BLOCK", "Dine + Rec"), layer="20_ARCHITECTURE")),
                           dict(color=DGM[3], match=dict(user=("BLOCK", "Shopping"), layer="20_ARCHITECTURE"))],
                 on=["50_DIAGRAM::Program"],
                 layer_colors={"50_DIAGRAM::Program::Work-Social": tint(DGM[1], 0.28),
                               "50_DIAGRAM::Program::Dine-Rec": tint(DGM[2], 0.28),
                               "50_DIAGRAM::Program::Shopping": tint(DGM[3], 0.24)},
                 callouts=[("01 Boomtown Coffee Co.", ft(-366, 71, 28), (-200, -170)),
                           ("03 WorkLodge", ft(-266, -82, 58), (-260, -40)),
                           ("05 Moore St. Dog Park", ft(-396, -80, 0), (-180, 150)),
                           ("01 Collingsworth Market", ft(-4, 71.4, 39), (-120, -230)),
                           ("02 Bosewell Greens + Stage", ft(78, -83, 33), (120, 190)),
                           ("03 Artisan Market", ft(-64, -48, 0), (-160, 220)),
                           ("01 Northside Springs", ft(185, 94, 0), (100, -200)),
                           ("05 Kaboom Books", ft(203, -80, 30), (150, 200)),
                           ("07 Bike Barn", ft(367, -80, 25), (150, 110))],
                 legend=[("Working + socializing", DGM[1]), ("Dining + recreation", DGM[2]), ("Shopping", DGM[3])]),
            dict(id="04", key="movement", kind="plan", title="Movement and Light",
                 subtitle="Streets given back to people on foot and bicycle, lit along every block",
                 camera=dict(top=True), frame=(ft(-470, -165), ft(445, 150, 1)), off=ENTOURAGE_OFF + LIGHTS_OFF,
                 emphasis=[dict(color=tint(DGM[4], 0.42), match=dict(layer="30_LANDSCAPE::Hardscape")),
                           dict(color=tint(DGM[4], 0.62), match=dict(layer="30_LANDSCAPE::Hardscape-Accent")),
                           dict(color=tint(DGM[4], 0.42), match=dict(layer="10_CONTEXT::Block"))],
                 layer_colors={"10_CONTEXT::Street": (200, 200, 198)},
                 dots=dict(layer="30_LANDSCAPE::Lighting", color=DGM[2], r=9),
                 callouts=[("The promenade: walk, sit, eat", ft(-300, -4, 0), (-60, 240)),
                           ("Managed-access street, open to people", ft(-148, -60, 0), (-80, 270)),
                           ("Boulevard with transit", ft(-470, 150, 0), (120, -150)),
                           ("A light every 40 feet on every block", ft(0, 132, 0), (120, -140))],
                 legend=[("Pedestrian and cycling realm", tint(DGM[4], 0.42)), ("Promenade", tint(DGM[4], 0.62)),
                         ("Streets", (200, 200, 198)), ("Street and pedestrian lights", DGM[2], "dot")]),
            dict(id="05", key="section", kind="section", title="Section through the Marketplace",
                 subtitle="The reused warehouse: daylight from above, air through it, power from its roof",
                 clip="SECTION - Detail 01 Marketplace (board 4)", section_width_ft=128, section_height=(-3, 46),
                 section_depth_ft=90, off=LIGHTS_OFF,
                 # looking west: south is on the left
                 callouts=[("Operable skylights, facing north", ft(0, 92, 33), (160, -190)),
                           ("PV racks on the south slope", ft(0, 50, 35), (-160, -190)),
                           ("Steel trusses, kept", ft(0, 80, 28), (520, -60)),
                           ("Operable clerestories", ft(0, 106.4, 16.5), (260, 40)),
                           ("Overhead doors, open in good weather", ft(0, 36.4, 6), (-180, 150)),
                           ("Market stalls", ft(0, 82, 6), (280, 210))],
                 legend=[("Cut", (40, 40, 40)), NEW, ("Glazing", (204, 218, 226))]),
        ]),
    # ======================================================================
    "dmf": dict(
        name="Dead Mall Fall", slug="dead-mall-fall",
        place="Greenspoint, Houston, TX",
        plates=[
            dict(id="01", key="site-plan", kind="plan", title="Site Plan",
                 subtitle="Northgreens: a neighbourhood of perimeter blocks around a central park, in place of Greenspoint Mall",
                 camera=dict(top=True), frame=(bft(400, 160), bft(2060, 1440, 1)), off=ENTOURAGE_OFF,
                 callouts=[("Green Central Haven", bft(1150, 700), (40, -260)),
                           ("Park Avenue", bft(780, 778), (-120, 260)),
                           ("Gardens Park", bft(690, 830), (-200, 140)),
                           ("Greens Playground", bft(1500, 590), (120, -180)),
                           ("Oasis Park", bft(1450, 1010), (180, 60)),
                           ("Sports park", bft(1880, 1150), (80, -260)),
                           ("The Marshlands", bft(560, 1190), (-120, 200)),
                           ("Energy Centre", bft(1590, 1255), (60, 160)),
                           ("I-45", bft(420, 500), (-60, -120)),
                           ("Beltway 8", bft(1000, 1400), (-60, 80))],
                 legend=[NEW, CONTEXT, PV, GREEN, PAVING, WATER]),
            dict(id="02", key="axonometric", kind="axon", title="Axonometric",
                 subtitle="Courtyard blocks of five to seven storeys, towers at the park, the Energy Centre by the beltway",
                 view="AXO-SE", frame=(bft(430, 170), bft(2040, 1410, 190)), off=ENTOURAGE_OFF,
                 callouts=[("Green Central Haven", bft(1150, 700), (-40, -330)),
                           ("Courtyard housing over shops", bft(790, 600, 74), (-300, -160)),
                           ("Towers of 16 storeys", dict(name_prefix="Tower A12", where="top"), (200, -230)),
                           ("Energy Centre: PV over workshops", bft(1590, 1255, 34), (160, 160)),
                           ("The Marshlands", bft(560, 1190), (-200, 160)),
                           ("Sports park", bft(1880, 1150), (200, 120))],
                 legend=[NEW, CONTEXT, PV, GREEN, PAVING, WATER]),
            dict(id="03", key="program", kind="axon", title="Districts",
                 subtitle="Homes for 14,800 people, shops along Park Avenue, an energy and research centre",
                 view="AXO-SE", frame=(bft(430, 170), bft(2040, 1410, 190)), off=ENTOURAGE_OFF,
                 emphasis=[dict(color=DGM[6], match=dict(user=("DISTRICT", "Residential"), layer="20_ARCHITECTURE::Massing")),
                           dict(color=DGM[3], match=dict(user=("DISTRICT", "Greens Commerce"), layer="20_ARCHITECTURE::Massing")),
                           dict(color=DGM[5], match=dict(user=("DISTRICT", "Energy Centre"), layer="20_ARCHITECTURE")),
                           dict(color=DGM[1], match=dict(user=("DISTRICT", "Tower"), layer="20_ARCHITECTURE::Massing"))],
                 callouts=[("Residential: 4,638 homes", bft(790, 600, 74), (-300, -160)),
                           ("Greens Commerce on Park Avenue", bft(860, 755, 60), (-280, 160)),
                           ("Towers", dict(name_prefix="Tower A12", where="top"), (200, -230)),
                           ("Energy Centre: workshops, R&D, PV", bft(1590, 1255, 34), (160, 160))],
                 legend=[("Residential", DGM[6]), ("Greens Commerce", DGM[3]), ("Energy Centre", DGM[5]), ("Towers", DGM[1])]),
            dict(id="04", key="movement", kind="plan", title="Streets and Trails",
                 subtitle="A boulevard for transit, two promenades for walking and shopping, a trail along the marsh",
                 camera=dict(top=True), frame=(bft(400, 160), bft(2060, 1440, 1)), off=ENTOURAGE_OFF,
                 lines=[dict(color=DGM[3], pts=[bft(*q) for q in [(440, 372), (620, 288), (750, 196), (1000, 172), (1352, 184)]]),
                        dict(color=DGM[2], pts=[bft(*q) for q in [(556, 834), (1010, 715), (1398, 628)]]),
                        dict(color=DGM[2], pts=[bft(*q) for q in [(984, 372), (1010, 715), (1050, 905)]]),
                        dict(color=DGM[4], pts=[bft(*q) for q in [(452, 395), (470, 700), (500, 950), (560, 1170), (680, 1265),
                                                                   (860, 1300), (1000, 1312), (1300, 1312)]])],
                 callouts=[("Boulevard", bft(900, 178), (-80, -140)),
                           ("Park Avenue", bft(780, 775), (-140, 240)),
                           ("The central axis", bft(995, 520), (60, -230)),
                           ("Walk and bike trail", bft(560, 1170), (-120, 200))],
                 legend=[("Boulevard, with transit", DGM[3]), ("Commercial promenades", DGM[2]), ("Walk and bike trail", DGM[4])]),
            dict(id="05", key="section", kind="section", title="Section through Park Avenue",
                 subtitle="Courtyard blocks with shops on the ground floor face the tree-lined promenade",
                 # where the avenue runs open between two blocks (A24, A28);
                 # elsewhere the model's avenue passes through the blocks
                 clip_auto=dict(origin=ft(938, 210), normal=(-0.9673, -0.2535, 0)),     # looking west
                 section_width_ft=500, section_height=(-6, 86), section_depth_ft=110, off=LIGHTS_OFF,
                 callouts=[("Courtyard blocks, five and six storeys", dict(clip_rel=(232, 73)), (-180, -150)),
                           ("Shops on the ground floor", dict(clip_rel=(-57, 9)), (-140, 300)),
                           ("Courtyard garden", dict(clip_rel=(-142, 1)), (-60, 150)),
                           ("Park Avenue: a 48-foot promenade between rows of trees", dict(clip_rel=(3, 1)), (60, 190))],
                 legend=[("Cut", (40, 40, 40)), NEW, ("Glazing", (204, 218, 226)), GREEN]),
        ]),
    # ======================================================================
    "lotb": dict(
        name="Living Outside the Box", slug="living-outside-the-box",
        place="Lagoa, Rio de Janeiro, Brazil",
        plates=[
            dict(id="01", key="site-plan", kind="plan", title="Site Plan",
                 subtitle="Caixa Social on the hillside below Parque Lage: 143 houses in three clusters, joined by walkways",
                 camera=dict(top=True), frame=(ft(900, 1560), ft(1680, 2000, 1)), off=ENTOURAGE_OFF,
                 contours=dict(interval_ft=10),
                 callouts=[("Core with lifts", dict(name_prefix="CORE-03.HOISTWAY", where="top"), (80, -190)),
                           ("Walkway, every three levels", dict(name_prefix="WALK-03.DECK-2", where="on"), (-160, -200)),
                           ("Terraces: one for every house", dict(name_has="TERRACE", near=ft(1300, 1700, 300), where="center"), (140, 200)),
                           ("Contours at 10 feet", dict(at=ft(980, 1600, 200)), (-40, 160))],
                 legend=[NEW, ("Glazing", (204, 218, 226)), ("Walkways and terraces", (232, 232, 230)), ("Terrain", (240, 238, 232))]),
            dict(id="02", key="axonometric", kind="axon", title="Axonometric",
                 subtitle="One pre-fabricated concrete box, repeated: rooms, houses, clusters, a community",
                 view="AXO-SE", frame=LOTB_FRAME, terrain_patch=LOTB_PATCH, contours=dict(interval_ft=10), off=ENTOURAGE_OFF,
                 callouts=[("Glazed cores with lifts", dict(name_prefix="CORE-03.HOISTWAY", where="top"), (-200, -200)),
                           ("Walkways every three levels", dict(name_prefix="WALK-03.DECK-1", where="on"), (-260, 80)),
                           ("Cantilevered boxes", dict(name_has="SLAB-F", near=ft(1500, 1650, 230), where="center"), (200, 180)),
                           ("Terraces on the roofs below", dict(name_has="TERRACE", near=ft(1300, 1700, 300), where="center"), (200, -150))],
                 legend=[NEW, ("Glazing", (204, 218, 226)), ("Walkways and terraces", (232, 232, 230)), ("Terrain", (240, 238, 232))]),
            dict(id="03", key="program", kind="axon", title="Box, House, Cluster",
                 subtitle="A box makes a room, two boxes make a house: every house in its own colour",
                 view="AXO-SE", frame=LOTB_FRAME, terrain_patch=LOTB_PATCH, contours=dict(interval_ft=10), off=ENTOURAGE_OFF,
                 cycle=dict(key="lotb.unit", colors=[tint(DGM[1], 0.75), tint(DGM[2], 0.75), tint(DGM[6], 0.8),
                                                     tint(DGM[4], 0.75), tint(DGM[5], 0.7)],
                            layers=["20_ARCHITECTURE::Wall", "20_ARCHITECTURE::Slab-Roof", "20_ARCHITECTURE::Slab-Floor"]),
                 callouts=[("One house: two boxes", dict(name_has="SLAB-R", near=ft(1250, 1660, 320), where="top"), (-220, -200)),
                           ("143 houses: 136 of two boxes, 7 of one", dict(at=ft(1600, 1700, 240)), (140, 160))],
                 legend=[("Each house in one colour", tint(DGM[1], 0.75)), ("", tint(DGM[2], 0.75)), ("", tint(DGM[6], 0.8)),
                         ("", tint(DGM[4], 0.75)), ("", tint(DGM[5], 0.7))]),
            dict(id="04", key="movement", kind="axon", title="Circulation and Outdoor Space",
                 subtitle="Lifts in glazed cores, walkways every three levels, a terrace for every house",
                 view="AXO-SE", frame=LOTB_FRAME, terrain_patch=LOTB_PATCH, contours=dict(interval_ft=10), off=ENTOURAGE_OFF,
                 emphasis=[dict(color=DGM[2], match=dict(layer="20_ARCHITECTURE::Core")),
                           dict(color=DGM[1], match=dict(layer="20_ARCHITECTURE::Circulation")),
                           dict(color=DGM[1], match=dict(user=("lotb.element", "Walkway"))),
                           dict(color=tint(DGM[4], 0.7), match=dict(user=("lotb.element", "Railing-Glass"))),
                           dict(color=tint(DGM[4], 0.7), match=dict(user=("lotb.element", "Railing-Post")))],
                 callouts=[("Cores with lifts", dict(name_prefix="CORE-03.HOISTWAY", where="top"), (-200, -200)),
                           ("Walkways: the public outdoor space", dict(name_prefix="WALK-03.DECK-1", where="on"), (-260, 80)),
                           ("Terraces: the private outdoor space", dict(name_has="TERRACE", near=ft(1300, 1700, 300), where="center"), (200, -150))],
                 legend=[("Cores and lifts", DGM[2]), ("Walkways", DGM[1]), ("Terraces", tint(DGM[4], 0.7))]),
            dict(id="05", key="section", kind="section", title="Section through a Cluster",
                 subtitle="Houses stepping up the hill, walkways every third level, a core with a lift",
                 # north-south through core 02, where the hill rises most;
                 # looking west, so the hill climbs to the right
                 clip_auto=dict(origin=ft(1045, 1780), normal=(-1, 0, 0)), terrain_patch=LOTB_PATCH,
                 section_width_ft=470, section_height=(130, 362), section_depth_ft=40,
                 off=["30_LANDSCAPE"] + ENTOURAGE_OFF,
                 # clip_rel: (feet north of the cut's middle, height in feet)
                 callouts=[("Core with a lift", dict(name_prefix="CORE-02.HOISTWAY", where="top"), (160, -170)),
                           ("Walkway, every third level", dict(clip_rel=(100, 293)), (160, -190)),
                           ("Concrete boxes, cut", dict(clip_rel=(-133, 266)), (-220, -170)),
                           ("The hill, rising to the north", dict(clip_rel=(200, 262)), (80, 220))],
                 legend=[("Cut", (40, 40, 40)), NEW, ("Glazing", (204, 218, 226)), ("Ground", (239, 239, 239))]),
        ]),
}
