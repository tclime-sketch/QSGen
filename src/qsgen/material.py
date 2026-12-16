"""Contrast-checked Material 3 color roles and face finishing."""
import copy
from functools import lru_cache

from . import hct
from .bar_design import MATERIAL_BAR_PRESETS, MINIMAL_EMPHASIS, PRESET_ALIASES

GLOBAL_FACES = {
    "clock": {"classic":"soft-square","analog":"extra-rounded","split":"brutalist"},
    "calendar": {"classic":"square","minimal":"ghost","tiles":"square-outline"},
    "notes": {"classic":"square","ruled":"ledger","sticky":"extra-rounded"},
    "todos": {"classic":"square","compact":"borderless","board":"square-outline"},
    "resources": {"classic":"square","meters":"rounded","terminal":"pill"},
    "media": {"classic":"square","compact":"pill","poster":"extra-rounded"},
    "lyrics": {"classic":"square","spotlight":"borderless","quote":"editorial"},
    "focus": {"classic":"rounded","ring":"extra-rounded","minimal":"ghost"},
    "weather": {"classic":"square","badge":"extra-rounded","banner":"pill"},
    "battery": {"classic":"square","ring":"extra-rounded","cells":"soft-square"},
    "storage": {"classic":"square","ring":"extra-rounded","blocks":"soft-square"},
    "usercard": {"classic":"square","greeting":"ghost","compact":"pill"},
}


def resolved_face(widget):
    """Render Global/custom in the same design system without rewriting its ID."""
    return widget.appearance if widget.appearance!="global" else GLOBAL_FACES.get(widget.id,{}).get(widget.style,"square")


def material_bar_values(preset):
    """Geometry and Material roles shared by both bar preset pickers."""
    preset = PRESET_ALIASES.get(preset, preset)
    if preset not in MATERIAL_BAR_PRESETS:
        raise ValueError("Unknown Material bar preset")
    names = ("barComposition", "barStyle", "barMaterialSurface", "barMaterialShape",
             "barItemTreatment", "spacing", "barWidthPercent", "height", "barClockPresentation")
    minimal = preset in MINIMAL_EMPHASIS
    return dict(zip(names, MATERIAL_BAR_PRESETS[preset], strict=True),
                radius=28, barPillRadius=28, margin=0 if preset=="Gridline" else 8 if minimal else 12,
                padding=8 if minimal else 12, widgetPadding=9 if minimal else 12,
                barVerticalPadding=0 if minimal else 4,
                barEmphasis=MINIMAL_EMPHASIS.get(preset,"Clock and launcher"))


def apply_material_bar(project,preset):
    """Explicit geometry/material preset; content/order/overrides are not replaced."""
    for key, value in material_bar_values(preset).items():
        setattr(project, key, value)
    project.desktopDesignLanguage="Material 3 Expressive"


def rgb(hex_color):
    value = hex_color.lstrip("#")[-6:]
    return tuple(int(value[i:i+2],16)/255 for i in (0,2,4))


def linear(value):
    return value/12.92 if value<=.04045 else ((value+.055)/1.055)**2.4


def luminance(color):
    r,g,b = (linear(v) for v in rgb(color))
    return .2126*r+.7152*g+.0722*b


def contrast(a,b):
    x,y = sorted((luminance(a),luminance(b)))
    return (y+.05)/(x+.05)


def material_tokens(project, *, dark=None, seed=None):
    seed = seed or (project.colors["accent"] if project.materialUsePalette else project.materialSeed)
    if dark is None:
        dark = project.materialTone=="Dark" or project.materialTone=="Auto" and luminance(project.colors["background"])<.45
    return _roles(seed,project.materialScheme,dark).copy()


@lru_cache(maxsize=256)
def _roles(seed,scheme,dark):
    axes=hct.palettes(hct.hue(tuple(map(linear,rgb(seed)))),scheme)
    def tone(axis,day,night):
        return hct.color(*axes[axis],night if dark else day)
    roles=dict(surface=tone(3,98,6),surfaceContainerLowest=tone(3,100,4),
               surfaceContainerLow=tone(3,96,10),surfaceContainer=tone(3,94,12),
               surfaceContainerHigh=tone(3,92,17),surfaceContainerHighest=tone(3,90,22),
               onSurface=tone(3,10,90),onSurfaceVariant=tone(4,30,80),
               outline=tone(4,50,60),outlineVariant=tone(4,80,30),
               inverseSurface=tone(3,20,90),inverseOnSurface=tone(3,95,20))
    pairs=[]
    for axis,name in enumerate(("primary","secondary","tertiary")):
        on="on"+name.capitalize()
        for suffix,base,content in (("",(40,80),(100,20)),("Container",(90,30),(10,90)),
                                    ("Fixed",(90,90),(10,10)),("FixedDim",(80,80),(10,10))):
            roles[name+suffix]=tone(axis,*base)
            roles[on+suffix]=tone(axis,*content)
            pairs.append((name+suffix,on+suffix))
    roles.update(error="#ffb4ab" if dark else "#ba1a1a",onError="#690005" if dark else "#ffffff")
    pairs += [("surfaceContainer","onSurface"),("surfaceContainerHigh","onSurface"),
              ("surfaceContainerHighest","onSurfaceVariant"),("inverseSurface","inverseOnSurface"),("error","onError")]
    for background,foreground in pairs:
        if contrast(roles[background],roles[foreground])<4.5:
            roles[foreground]=max(("#171717","#ffffff"),key=lambda color:contrast(roles[background],color))
    roles["dark"]=dark
    return roles


def expressive_faces(catalog,roundness=32):
    """Apply the adjustable corner token to already-authored Material layouts."""
    result=copy.deepcopy(catalog)
    for faces in result.values():
        for face in faces.values():
            for node in face["layers"]:
                if node["type"]=="squircle":
                    node["radius"]=roundness*node.get("cornerScale",1)
    return result
