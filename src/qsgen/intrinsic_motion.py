"""Shape-specific motion; content transforms stay neutral for readable controls."""
import math

MOTION_PATTERNS=("Shape flow","Soft bounce","Gentle sway","Surge","Double step")
LEGACY_PATTERNS={"Traveling accents":"Shape flow","Constellation":"Soft bounce","Ribbon":"Gentle sway"}
SPIN_SHAPES={"bloom":6,"clover":4,"scallop":10,"flower":8,"sun":12}
SURFACES=("squircle","capsule","softbook","block","paper","outline")


def motion_pattern(value):
    return LEGACY_PATTERNS.get(value,value)


def tempo(phase,pattern):
    if pattern=="Soft bounce":
        return phase-.52*math.sin(phase)
    if pattern=="Gentle sway":
        return phase+.32*math.sin(phase*2)
    if pattern=="Surge":
        return phase+.88*(1-math.cos(phase))
    if pattern=="Double step":
        return phase*2-.68*math.sin(phase*2)+.32*math.sin(phase)
    return phase


def body_pose(phase,pattern="Shape flow",strength=1):
    # Keep saved legacy pattern IDs readable, without reintroducing a shared
    # whole-widget bounce/sway. The renderer dispatches by the authored shape.
    strength=max(0,min(1,strength))
    phase=phase%math.tau
    wave=(1-math.cos(tempo(phase,pattern)))/2
    return dict(scale=1.,x=0.,y=0.,rotation=0.,morph=wave*strength)


def bar_pose(phase,strength=1,pattern="Shape flow"):
    strength=max(0,min(1,strength))
    phase=tempo(phase%math.tau,pattern)
    return dict(scale=1.,y=0.,rotation=0.,tide=.5-.36*math.cos(phase)*strength,
                bend=math.sin(phase)*strength)


def bar_moving(project):
    return (project.motion!="Off" and project.materialMotion>0 and project.barMotion
            and project.barAmbientMotion and project.materialAmbientStrength>0)


def desktop_motion(project, role):
    """Lyric artwork is static; playback drives the words and progress separately."""
    return role not in ("lyrics", "visualizer") and project.motion!="Off" and project.materialMotion>0


def shape_pose(node,phase,strength=1,spin_phase=None,pattern="Shape flow"):
    strength=max(0,min(1,strength))
    lobes=SPIN_SHAPES.get(node.get("shape"),0)
    beat=tempo(phase-node.get("delay",0),pattern)
    rhythm=node.get("rhythm","flow")
    # Slide the paper beneath a fixed reading. The two axes are in quadrature
    # so a panel never pauses or pulses its corners at the ends of its travel.
    x,y=math.cos(beat),math.sin(beat)
    if rhythm=="fold":
        x,y=y,-x
    elif rhythm=="cascade":
        x=-x
    return dict(spin=(phase/4 if spin_phase is None else spin_phase) if lobes and strength>0 else 0.,rotating=bool(lobes and strength>0),
                morph=0. if lobes else (1-math.cos(beat))/2*strength,
                glideX=x*strength,glideY=y*strength)


def animated_shape(node):
    return node.get("type")=="form" or node.get("type") in SURFACES and min(node.get("w",0),node.get("h",0))>.035
