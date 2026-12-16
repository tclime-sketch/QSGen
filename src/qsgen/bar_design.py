"""Original Material bar architectures; presets never replace widget content."""

BAR_FAMILIES={
    "primary":("clock","launcher","workspaces","activeWindow","calendar","focus","usercard"),
    "secondary":("battery","resources","storage","network","bluetooth","tray","session","controlcenter"),
    "tertiary":("weather","media","lyrics","visualizer","notes","todos","clipboard","volume","brightness"),
}
BAR_AXES={key:axis for axis,keys in BAR_FAMILIES.items() for key in keys}
ANGULAR = ("Square", "Chamfer", "Pointed", "Slanted")
BAR_SHAPES = ("Capsule", "Rounded", *ANGULAR, "Custom")


def bar_geometry(project):
    """Resolve the same physical dimensions for exported QML and both canvases."""
    design = BAR_COMPOSITIONS[project.barComposition]
    modern = project.barComposition != "Classic"
    minimal = design.get("minimal", False)
    shape = project.barMaterialShape
    sharp = shape in ANGULAR
    grouped = project.barStyle == "islands" or project.barStyle == "floating" and design["zones"]
    plate = project.barStyle == "flat" or project.barStyle == "floating" and (design["plate"] or not grouped)
    h = project.height
    header = 14 if grouped and design["headers"] and h >= 64 else 0
    # Equal baselines even when one slot contains a two-line clock. Extra
    # height belongs to the clock, not the top of the neighbouring controls.
    limit = max(20, h - 8 - 2*project.barVerticalPadding - header)
    button = min(48, limit) if modern else limit
    clock = min(68, limit) if modern and project.barClockPresentation != "Inline" else button
    depth = {"Pointed": 12, "Slanted": 10, "Chamfer": 7}.get(shape, 0)
    inset = max(depth + 2, min(10, project.widgetPadding)) if grouped else 0
    rounding = {"Custom": project.radius, "Capsule": h/2}.get(shape, min(project.materialRoundness, h*.36))
    return dict(grouped=grouped, plate=plate, sharp=sharp, minimal=minimal,
                header=header, inset=inset, padding=max(depth, project.padding),
                itemPadding=max(6, depth+2, project.widgetPadding),
                button=button, clock=clock, corner=0 if sharp else min(h/2, rounding),
                depth=depth, petals=design["petals"] and not sharp and shape != "Custom")


def item_corner(project, key, height):
    if project.barMaterialShape in ANGULAR:
        return 0
    if project.barMaterialShape == "Custom":
        return min(height/2, project.barPillRadius)
    if project.barMaterialShape == "Rounded":
        return min(height*.32, project.materialRoundness, project.barPillRadius)
    return min(height/2, project.barPillRadius)


def compact_label(project, widget):
    """Only familiar, default buttons can trade a caption for room in a tight zone."""
    props = widget.props
    if props["width"] or props["icon"] or not props["showIcon"]:
        return False
    if widget.id == "workspaces":
        return project.compositor == "generic Wayland"
    return (widget.id, props.get("label")) in (("launcher", "Apps"), ("controlcenter", "Center"))


def edge_path(shape, zone=""):
    """Vertices (width factor, height factor, x inset, y inset) in cut-depth units."""
    if shape == "Chamfer":
        return [(0,0,1,0),(1,0,-1,0),(1,0,0,1),(1,1,0,-1),
                (1,1,-1,0),(0,1,1,0),(0,1,0,-1),(0,0,0,1)]
    if shape == "Pointed":
        left, right = int(zone != "left"), int(zone != "right")
        return [(0,0,left,0),(1,0,-right,0),(1,.5,0,0),
                (1,1,-right,0),(0,1,left,0),(0,.5,0,0)]
    if shape == "Slanted":
        return [(0,0,1,0),(1,0,0,0),(1,1,-1,0),(0,1,0,0)]
    return []


def rail_profile(project,zone):
    """Profiles for the outer strip and its three group surfaces."""
    if project.barMaterialShape=="Custom" or project.barComposition=="Classic":
        return (1,1,1,1)
    if project.barComposition in TIDE_RAILS:
        plate,center,side=TIDE_RAILS[project.barComposition]
        return {"plate":plate,"center":center,"left":side,"right":(side[1],side[0],side[3],side[2])}[zone]
    if zone=="plate":
        return {"Command deck":(1,.32,1,.32),"Color ribbon":(.25,.25,1,1),
                "Studio shelf":(1,1,.28,.28),"Breeze rail":(.33,1,.33,1)}.get(
                    project.barComposition,(1,1,.35,.35) if project.barItemTreatment=="Connected" else (.35,1,1,.35))
    if zone=="center":
        return {"Orbit hub":(1,1,1,1),"Split dock":(.25,1,.25,1),
                "Petal clusters":(1,.3,1,.3),"Studio shelf":(.3,.3,1,1)}.get(project.barComposition,(1,1,.28,.28))
    side={"Command deck":(1,.2,.2,1),"Split dock":(.22,1,1,.22),
          "Orbit hub":(1,.3,1,.3),"Color ribbon":(1,.3,.3,1),
          "Petal clusters":(.35,1,.35,1),"Studio shelf":(.25,.25,1,1)}.get(project.barComposition,(1,.26,.26,1))
    return side if zone=="left" else (side[1],side[0],side[3],side[2])


def item_profile(project,key,first,last):
    """Return corner factors, clockwise from top left, for the actual group."""
    if project.barMaterialShape=="Custom":
        return (1,1,1,1)
    if project.barComposition=="Classic" and project.barItemTreatment!="Connected":
        return (1,1,1,1)
    if project.barComposition=="Tidal steps":
        return (1 if first else .16,.16,1 if last else .16,.16)
    if project.barComposition=="Jetty":
        return (.18,.18,1,1)
    if project.barComposition=="Swell":
        return (1,1,1,1)
    if project.barComposition=="Signal flags":
        return (.18,1,.18,1) if BAR_AXES[key]=="secondary" else (1,.18,1,.18)
    if project.barItemTreatment=="Connected" or project.barComposition=="Color ribbon":
        left=1 if first else .18
        right=1 if last else .18
        return (left,right,right,left)
    if key=="clock":
        return (1,1,.28,.28) if project.barClockPresentation=="Stacked" else (1,.45,1,.45)
    if key in ("launcher","controlcenter","session"):
        return (1,.23,1,.23)
    if key in ("notes","todos","calendar","clipboard"):
        return (.23,1,.23,1)
    if key in ("activeWindow","media","lyrics"):
        return (1,.48,.48,1)
    return (.28,.28,1,1) if BAR_AXES[key]=="secondary" else (1,1,.28,.28)


def item_role(project,key,style="Inherit"):
    if style=="Filled":
        return BAR_AXES[key]
    if style=="Tonal":
        return BAR_AXES[key]+"Container"
    if style in ("Plain","Outline"):
        return ""
    design=BAR_COMPOSITIONS[project.barComposition]
    treatment=project.barItemTreatment
    if (key=="clock" and "Clock" in project.barEmphasis
            or key=="launcher" and "launcher" in project.barEmphasis.lower()):
        return "primary"
    axis=BAR_AXES[key]
    if treatment=="Filled":
        return axis
    if treatment=="None":
        return "surfaceContainer" if project.barStyle=="pills" else ""
    if design.get("minimal"):
        return "surfaceContainerHigh"
    if treatment=="Tonal" and project.barComposition!="Classic":
        if project.barStyle!="pills" and design["zones"]:
            return ""
        return axis+"Container"
    if project.barComposition=="Command deck":
        return "surfaceContainerLowest"
    return axis+"Container" if key not in ("tray","activeWindow","workspaces") else "surfaceContainerHigh"


def item_ink(role):
    if not role or role.startswith("surface"):
        return "onSurface"
    return "on"+role[0].upper()+role[1:]

# Outer plate, center piece and left bank (reflected on the right).
TIDE_RAILS={
    "Tidal steps":((1,.2,1,.2),(.2,1,.2,1),(1,.18,.18,.18)),
    "Lagoon":((1,1,1,1),(1,1,1,1),(.26,1,1,.26)),
    "Jetty":((.25,.25,1,1),(.18,.18,1,1),(.18,.18,1,1)),
    "Signal flags":((.2,1,.2,1),(1,.2,1,.2),(.2,1,.2,1)),
    "Swell":((1,1,1,1),(1,1,1,1),(1,1,1,1)),
    "Lantern pier":((1,1,.18,.18),(1,1,.18,.18),(1,.22,.22,.22)),
    "Causeway":((.15,1,1,.15),(.22,.22,.22,.22),(.19,.19,1,1)),
    "Bay windows":((.25,.25,1,1),(.35,.35,1,1),(1,1,.22,.22)),
}

BAR_COMPOSITIONS={
    "Classic": dict(plate=True,zones=False,roles=["base","base","base"],headers=False,petals=False),
    "Command deck": dict(plate=True,zones=True,roles=["surfaceContainerHigh","primaryContainer","surfaceContainerHigh"],headers=False,petals=False),
    "Split dock": dict(plate=False,zones=True,roles=["primaryContainer","surfaceContainerHigh","tertiaryContainer"],headers=False,petals=False),
    "Orbit hub": dict(plate=False,zones=True,roles=["secondaryContainer","tertiaryContainer","secondaryContainer"],headers=False,petals=False),
    "Color ribbon": dict(plate=True,zones=True,roles=["tertiaryContainer","base","primaryContainer"],headers=False,petals=False),
    "Petal clusters": dict(plate=False,zones=True,roles=["base","primaryContainer","base"],headers=False,petals=True),
    "Studio shelf": dict(plate=False,zones=True,roles=["primaryContainer","secondaryContainer","tertiaryContainer"],headers=True,petals=False),
    "Quiet line": dict(plate=False,zones=False,roles=["base","base","base"],headers=False,petals=False),
    "Breeze rail": dict(plate=True,zones=False,roles=["base","base","base"],headers=False,petals=False),
    "Tidal steps": dict(plate=True,zones=True,roles=["primaryContainer","base","secondaryContainer"],headers=False,petals=False,flow="fold"),
    "Lagoon": dict(plate=False,zones=True,roles=["tertiaryContainer","primaryContainer","tertiaryContainer"],headers=False,petals=True,flow="rise"),
    "Jetty": dict(plate=True,zones=False,roles=["base"]*3,headers=False,petals=False,flow="rise"),
    "Signal flags": dict(plate=False,zones=False,roles=["base"]*3,headers=False,petals=False,flow="fold"),
    "Swell": dict(plate=False,zones=False,roles=["base"]*3,headers=False,petals=True,flow="split"),
    "Lantern pier": dict(plate=True,zones=True,roles=["surfaceContainerHigh","tertiaryContainer","surfaceContainerHigh"],headers=True,petals=True,flow="rise"),
    "Causeway": dict(plate=True,zones=True,roles=["secondaryContainer","surfaceContainerHigh","primaryContainer"],headers=False,petals=False,flow="split"),
    "Bay windows": dict(plate=False,zones=True,roles=["tertiaryContainer","secondaryContainer","primaryContainer"],headers=True,petals=False,flow="fold"),
    "Gridline": dict(plate=True,zones=False,roles=["base"]*3,headers=False,petals=False,minimal=True,dividers=True),
    "Carbon": dict(plate=False,zones=True,roles=["base"]*3,headers=False,petals=False,minimal=True,dividers=True),
    "Keyline": dict(plate=False,zones=False,roles=["base"]*3,headers=False,petals=False,minimal=True),
    "Miter": dict(plate=True,zones=False,roles=["base"]*3,headers=False,petals=False,minimal=True,flow="fold"),
    "Arrowhead": dict(plate=False,zones=True,roles=["base","primaryContainer","base"],headers=False,petals=False,minimal=True),
    "Vector": dict(plate=False,zones=False,roles=["base"]*3,headers=False,petals=False,minimal=True,flow="fold"),
}

MATERIAL_BAR_PRESETS={
    # composition, legacy surface shape, color, corners, item treatment, gap, width, height, clock
    "Folded console": ("Command deck","floating","Surface","Capsule","Connected",3,98,68,"Stacked"),
    "Bookends": ("Split dock","islands","Tonal","Capsule","None",4,90,60,"Inline"),
    "Observatory": ("Orbit hub","islands","Surface","Capsule","Tonal",4,98,80,"Orbit"),
    "Color blocks": ("Color ribbon","floating","Secondary","Rounded","Filled",3,100,62,"Inline"),
    "Flower market": ("Petal clusters","islands","Tonal","Capsule","Connected",4,95,70,"Stacked"),
    "Index cards": ("Studio shelf","islands","Tonal","Rounded","None",5,96,92,"Stacked"),
    "Loose tiles": ("Quiet line","pills","Surface","Rounded","Connected",3,92,60,"Stacked"),
    "Single fold": ("Breeze rail","floating","Tertiary","Capsule","None",8,97,54,"Inline"),
    "Paper tape": ("Classic","floating","Primary","Capsule","Tonal",4,98,56,"Inline"),
    "Keyboard": ("Classic","floating","Tonal","Rounded","Connected",3,94,56,"Stacked"),
    "Envelopes": ("Classic","islands","Secondary","Rounded","None",6,96,56,"Inline"),
    "Bonbons": ("Classic","pills","Tertiary","Capsule","Filled",8,94,56,"Inline"),
    "Stair rail": ("Tidal steps","floating","Tonal","Rounded","Connected",2,99,64,"Inline"),
    "Lagoon": ("Lagoon","islands","Surface","Capsule","None",8,96,74,"Orbit"),
    "Boardwalk": ("Jetty","floating","Surface","Rounded","Tonal",4,96,58,"Stacked"),
    "Semaphore": ("Signal flags","pills","Primary","Capsule","Filled",6,94,66,"Inline"),
    "Sea foam": ("Swell","pills","Secondary","Capsule","Tonal",9,98,78,"Orbit"),
    "Lanterns": ("Lantern pier","floating","Tonal","Rounded","Tonal",4,100,96,"Stacked"),
    "Breakwater": ("Causeway","floating","Tertiary","Rounded","None",5,94,54,"Inline"),
    "Fanlights": ("Bay windows","islands","Surface","Capsule","Filled",3,98,88,"Orbit"),
    "Gridline": ("Gridline","flat","Surface","Square","None",8,100,36,"Inline"),
    "Carbon": ("Carbon","islands","Tonal","Square","None",8,98,42,"Inline"),
    "Keyline": ("Keyline","pills","Tonal","Square","Connected",2,96,40,"Inline"),
    "Miter": ("Miter","floating","Surface","Chamfer","Tonal",4,98,48,"Inline"),
    "Arrowhead": ("Arrowhead","islands","Surface","Pointed","None",2,97,46,"Inline"),
    "Vector": ("Vector","pills","Tonal","Slanted","Connected",2,99,44,"Inline"),
}

MINIMAL_EMPHASIS = {"Gridline":"None", "Carbon":"Clock", "Keyline":"Launcher",
                    "Miter":"Clock and launcher", "Arrowhead":"None", "Vector":"Clock"}

BAR_PRESET_ORDER = tuple(sorted(MATERIAL_BAR_PRESETS, key=lambda name: name not in MINIMAL_EMPHASIS))

PRESET_ALIASES={spec[0]:name for name,spec in MATERIAL_BAR_PRESETS.items() if spec[0] not in ("Classic",name)}
PRESET_ALIASES.update({"Pixel rail":"Paper tape","Connected chips":"Keyboard",
                       "Floating islands":"Envelopes","Expressive pills":"Bonbons"})
