"""Trusted desktop style catalog; IDs never become arbitrary template paths."""
import json
from importlib.resources import files

from .document_faces import FOLIOS
from .expressive_pack import FAMILIES, TIDELINES
from .face_nodes import box
from .readouts import PLATES

DESKTOP_STYLES = {
    key: {style["id"]: style for style in styles}
    for key, styles in json.loads(
        files("qsgen").joinpath("schemas/desktop-styles.json").read_text()
    ).items()
}
DESKTOP_APPEARANCES = json.loads(
    files("qsgen").joinpath("schemas/desktop-appearances.json").read_text()
)
DESKTOP_IDENTITIES = json.loads(files("qsgen").joinpath("schemas/desktop-identities.json").read_text())


def register_tidelines():
    # Derive saved-project metadata from the actual layout rather than
    # maintaining a second set of coordinates in the legacy JSON catalog.
    radii=(18,42,16,12,48,20,24,52,36,32,14,22,44,28,40,10,46,8,56,26)
    start=tuple(FAMILIES).index(next(iter(TIDELINES)))
    for i,(key,radius) in enumerate(zip(TIDELINES,radii,strict=True),start):
        title,wave=TIDELINES[key]
        _,_,bounds,_,caption,badge,rail=PLATES[i]
        calendar,notes,tasks=FOLIOS[i][-3:]
        DESKTOP_APPEARANCES[key]=dict(label=title,description=f"Tidelines · {title} · {wave.title()}",
            radius=radius,opacity=100,borderWidth=0,background="card",border="outline",header="none",
            decoration="none",gradient=0,insetRadius=18,weight=600)
        DESKTOP_IDENTITIES[key]=dict(font="Roboto Flex",scene="material",primary=box(*bounds),
            secondary=box(*caption),mark=box(*badge[2:]),align="center",scale=1,tracking=0,
            meter=rail[0],wave=wave,notes=notes,tasks=tasks,calendar=calendar)


register_tidelines()
DESKTOP_APPEARANCES["nocturne"] = dict(
    label="Nocturne", description="Nocturne · QSGen controls",
    radius=38, opacity=98, borderWidth=0, background="card", border="outline", header="none",
    decoration="none", gradient=0, insetRadius=18, weight=650)
DESKTOP_IDENTITIES["nocturne"] = dict(
    font="Roboto Flex", scene="material", primary=box(0, 0, 100, 73), secondary=box(37, 73, 98, 100),
    mark=box(2, 73, 37, 100), align="center", scale=1, tracking=0, meter="arc",
    wave="afterhours", notes="plain", tasks="quiet", calendar="quiet")
if DESKTOP_IDENTITIES.keys() != DESKTOP_APPEARANCES.keys():
    raise ValueError("Every appearance must have an independently specified design identity")
for key, identity in DESKTOP_IDENTITIES.items():
    DESKTOP_APPEARANCES[key].update(identity)


def style_template(widget_id, style_id):
    if widget_id not in DESKTOP_STYLES or style_id not in DESKTOP_STYLES[widget_id]:
        raise ValueError("Unknown desktop widget style")
    return f"desktop/{widget_id}/{style_id}.qml.j2"
