"""Shared, unit-square clock artwork. No independent x/y normalization."""
import math

from .material_shapes import smooth

# Keyed by the existing appearance IDs so old projects get the corrected dial.
PROFILES = {
    "extra-rounded": ("Marigold", 14, .076, "Quarter numerals"),
    "frosted": ("Pinwheel", 5, .091, "Batons"),
    "editorial": ("Water lily", 7, .085, "All numerals"),
    "cut-corner": ("Aster", 20, .053, "Minute ticks"),
    "tide-bellflower": ("Bellflower", 6, .096, "Batons"),
    "tide-sunburst": ("Sunburst", 24, .061, "Quarter numerals"),
    "tide-dahlia": ("Dahlia", 12, .09, "All numerals"),
    "tide-camellia": ("Camellia", 9, .078, "Minute ticks"),
}
FORMATS = {
    "24 hour": "HH:mm", "24 hour · seconds": "HH:mm:ss",
    "12 hour": "h:mm AP", "12 hour · seconds": "h:mm:ss AP",
    "Lowercase": "h:mm ap", "Compact": "HHmm", "Dotted": "HH.mm",
    "With weekday": "ddd HH:mm", "With date": "d MMM · HH:mm",
}
# Petal light, petal shade, dial, ink, minute hand, second hand.
PALETTES = {
    "Iris ink": ("#e0c3ff", "#9482fb", "#292042", "#fff4ff", "#d0baff", "#ff9479"),
    "Citrus cream": ("#ffe985", "#ff9849", "#fff5d5", "#402819", "#96500c", "#ce3519"),
    "Sea glass": ("#a5f8e6", "#46b6d7", "#103b46", "#edfffa", "#82ecd5", "#ffbb74"),
    "Cherry soda": ("#ffb8cf", "#ed4268", "#540f2c", "#fff3f6", "#ffacc7", "#ffe185"),
    "Night garden": ("#d5fa79", "#4eba8b", "#142e28", "#f2ffdc", "#bef77b", "#ff9277"),
    "Blue porcelain": ("#9cdcff", "#5476e6", "#ecf4ff", "#142f60", "#2c58bf", "#cc452f"),
    "Rose quartz": ("#ffe0ec", "#d791c7", "#fff1f6", "#51263e", "#8e3b68", "#bd2540"),
    "Monochrome": ("#f4f4ef", "#898b90", "#202126", "#fafaf7", "#c5c6cf", "#ffffff"),
}


def palette(name, tokens):
    if name == "Material":
        return (tokens["primary"], tokens["primaryContainer"], tokens["surfaceContainer"],
                tokens["onSurface"], tokens["primary"], tokens["error"])
    return PALETTES[name]


def petal_path(lobes, depth):
    points = []
    for i in range(lobes * 12):
        angle = math.tau * i / (lobes * 12)
        # A soft crest and a tighter valley, with identical radii at every tip.
        valley = (1 - math.cos(angle * lobes)) / 2
        radius = .488 - depth * valley ** {5:1.75,6:2.7,7:.9,9:1.35,12:.65,14:2.2,20:1.25,24:.75}[lobes]
        if lobes==5:
            angle+=.17*valley
        elif lobes==9:
            angle-=.088*valley
        elif lobes==12:
            radius+=.018*valley*math.sin(6*angle)
        points.append((.5 + radius * math.sin(angle), .5 - radius * math.cos(angle)))
    return smooth(points)


DIALS = {
    key: dict(name=name, markers=markers, lobes=lobes, path=petal_path(lobes, depth),
              openPath=petal_path(lobes, depth * .23))
    for key, (name, lobes, depth, markers) in PROFILES.items()
}
