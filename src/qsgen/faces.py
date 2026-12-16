"""Build only the current collection. No legacy compositions or skin pass."""
from .desktop_styles import DESKTOP_APPEARANCES, DESKTOP_STYLES
from .expressive_pack import FAMILIES
from .material_faces import make_face

if tuple(FAMILIES) != tuple(DESKTOP_APPEARANCES):
    raise ValueError("The collection must cover each stored appearance in order")

WIDGET_FACES = {
    role: {key: make_face(role,index,name,wave)
           for index,(key,(name,wave)) in enumerate(FAMILIES.items())}
    for role in DESKTOP_STYLES
}
