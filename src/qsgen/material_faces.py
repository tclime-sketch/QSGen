"""Map Cut Paper artboards to semantic Material ink and motion."""
from .document_faces import document
from .intrinsic_motion import SPIN_SHAPES
from .lyric_faces import LYRIC_MODES as LYRIC_MODES
from .lyric_faces import LYRIC_NAMES, lyric_composition
from .media_faces import player
from .nocturne import NAMES, artboard
from .readouts import hero_area as hero_area
from .readouts import readout

ON={name+suffix:"on"+name.capitalize()+suffix for name in ("primary","secondary","tertiary")
    for suffix in ("","Container","Fixed","FixedDim")}
ON["inverseSurface"]="inverseOnSurface"
START=(1,.24,.24,1)
END=(.24,1,1,.24)


def finish(nodes):
    surfaces=[]
    for n in nodes:
        if n["type"] not in ("form","squircle"):
            continue
        n["delay"]=len(surfaces)*.68
        surfaces.append(n)
        if n.get("shape") in SPIN_SHAPES:
            n["circle"]=True
        if n["type"]=="squircle":
            # Short ends open together; tall columns fold across their waist.
            n.setdefault("corners",(1,1,1,1))
            n["rhythm"]="exchange" if n["w"]>n["h"]*1.6 else "fold" if n["h"]>n["w"] else "cascade"
    for n in nodes:
        if n["type"] in ("form","squircle"):
            continue
        x,y=n["x"]+n["w"]/2,n["y"]+n["h"]/2
        role=next((s["materialRole"] for s in reversed(surfaces)
                   if s["x"]<=x<=s["x"]+s["w"] and s["y"]<=y<=s["y"]+s["h"]),None)
        n.setdefault("inkRole",ON.get(role,"onSurface"))
        if n["type"]=="text":
            n["tracking"]=-.016 if n["size"]>=30 else .012
        if n["type"]=="button":
            n.setdefault("corners",{"previous":START,"next":END,"previousMonth":START,
                                     "nextMonth":END,"today":(.32,)*4,"toggle":START,
                                     "reset":END,"save":(1,.35,1,.35)}.get(n["action"],(1,)*4))
            if not surfaces:
                n["breathing"]=True
        if n["type"]=="gauge":
            n["meterRole"]=ON[role] if role in ("primary","secondary","tertiary","inverseSurface") else (
                "tertiary" if role=="tertiaryContainer" or n.get("memory") else "primary")


def make_face(role,index,name,wave):
    if role=="lyrics":
        layers=lyric_composition(index)
        title=LYRIC_NAMES[index]
    elif name=="Nocturne":
        title=name+" "+NAMES[role]
        layers=artboard(role)
    else:
        title=name+" "+{"usercard":"greeting","visualizer":"spectrum","todos":"tasks"}.get(role,role)
        if role=="visualizer":
            layers=[]
        elif role in ("calendar","notes","todos"):
            layers=document(role,index)
        elif role=="media":
            layers=player(index)
        else:
            layers=readout(role,index)
    finish(layers)
    parts=[]
    for n in layers:
        feature=n.get("reading") or n.get("mode") or n.get("shape") or n.get("kind")
        if feature and feature not in parts:
            parts.append(feature)
    description=(" · ".join(parts).replace("mediaArt","artwork").replace("lyricArt","album cover")
                 .replace("monthBands","month bands").replace("weekColumn","week column")
                 .replace("weekOrbit","week orbit").replace("monthRail","month rail"))
    if role=="visualizer":
        description=wave.title()+" · Live spectrum"
    return dict(name=title,world="Material 3 Expressive",font="Roboto Flex",paper="#e8def8",
                ink="#1d192b",accent="#6750a4",layers=layers,wave=wave if role=="visualizer" else "",
                description=description or "Connected panels")
