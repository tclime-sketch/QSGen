"""Compile audio-responsive paths once for both QPainter and Qt Quick.

Each knot carries a bin number, rest position and displacement at full volume.
Coordinates are relative to the center, in half-width/half-height units.
"""
import math
from functools import lru_cache

from .expressive_pack import FAMILIES

RADIAL={"dahlia","windmill","corona","needles","lotus","aster","fountain",
        "crescent","bells","rays","iris","rosette","fanlight","camellia"}


@lru_cache(maxsize=64)
def spectrum(name):
    paths=[]
    def point(i,x,y,dx=0,dy=0):
        return [i,*(round(v,5) for v in (x,y,dx,dy))]
    def path(*knots,closed=False):
        paths.append([closed,*knots])
    if name == "afterhours":
        # A dense equalizer: interpolate two intermediate reeds per real bin.
        for j in range(70):
            i, part = divmod(j, 3)
            x = -.98 + 1.96*j/69
            # Segments touch at the floor; tip height comes only from audio.
            path(point(i, x, .94), point(i, x, .94, 0, -1.88*(1-part/6)))
    elif name in RADIAL:
        for i in range(24):
            angle=math.tau*i/24-math.pi/2
            if name=="fountain":
                angle=math.pi*(1.06+i*.88/23)
            elif name=="fanlight":
                angle=math.pi*(1+i/23)
            elif name=="crescent":
                angle=math.pi*(.32+i*1.36/23)
            def polar(radius,travel=0,offset=0):
                a=angle+offset
                x,y=math.cos(a),math.sin(a)
                return point(i,x*radius,y*radius+(.40 if name=="fountain" else 0),x*travel,y*travel)
            if name=="crescent":
                span=.1+.9*math.sin(i*math.pi/23)
                path(polar(.71-.32*span,-.20*span),polar(.74,.20*span))
            elif name=="bells":
                path(polar(.18),polar(.28,.40,-.11),polar(.28,.40,.11),closed=True)
                path(polar(.36,.40),polar(.43,.40))
            elif name=="rays":
                base=.10 if i%2 else .46
                path(polar(base),polar(base+.09,.38,.07))
            elif name=="iris":
                path(polar(.46,-.30,-.31),polar(.56,.08),polar(.58,.34,.12),polar(.43,.33,.2))
            elif name=="rosette":
                path(polar(.25,.36,-.26),polar(.35,.53),polar(.25,.36,.26),polar(.11),closed=True)
            elif name=="fanlight":
                path(polar(.24,-.09),polar(.36,.55))
                path(polar(.46,.51,-.04),polar(.46,.51,.04))
            elif name=="camellia":
                base=.16 if i%3 else .47
                path(polar(base),polar(base+.05,.25,-.25),polar(base+.14,.33,-.10),
                     polar(base+.08,.25,.19),closed=True)
            elif name=="dahlia":
                path(polar(.21),polar(.36,.38,-.13),polar(.40,.55),polar(.36,.38,.13),closed=True)
            elif name=="windmill":
                path(polar(.22),polar(.30,.58,.34),polar(.27,.44,.47),closed=True)
            elif name=="corona":
                path(polar(.47,.35,-.10),polar(.47,.35,.10))
                path(polar(.38,-.21),polar(.40))
            elif name=="needles":
                path(polar(.19),polar(.27,.64))
                path(polar(.31,.64,-.035),polar(.31,.64,.035))
            elif name=="lotus":
                base=.11 if i%2 else .48
                path(polar(base),polar(base+.04,.29,-.19),polar(base+.08,.39),
                     polar(base+.04,.29,.19),closed=True)
            elif name=="aster":
                path(polar(.33,.31,-.13),polar(.48,.47),polar(.33,.31,.13))
            else:
                path(polar(.09),polar(.28,.29,.13),polar(.34,.62,.06))
    elif name in ("breakers","helix","terraces","shoal"):
        for side in (-1,1):
            curve=[]
            for i in range(24):
                x=(i-11.5)/12
                if name=="breakers":
                    y=.18*math.sin(7*x)+side*.17
                    curve.extend([point(i,x-.04,y,0,-.52),point(i,x+.02,y+.12)])
                elif name=="helix":
                    y=math.cos(7*x)*side
                    curve.append(point(i,x,.22*y,0,.68*y))
                    if side==1 and i%2:
                        path(point(i,x,-.22*y,0,-.68*y),curve[-1])
                elif name=="terraces":
                    y=side*.28+.22*x
                    curve.extend([point(i,x-.04,y,0,-.45),point(i,x+.04,y,0,-.45)])
                else:
                    y=.2*math.cos(4*x)+side*.13
                    curve.extend([point(i,x-.038,y,0,side*.44),point(i,x,y+.10*side,0,side*.47)])
            path(*curve)
    elif name in ("ripples","strata","streamers","twins","switches","origami"):
        for side in (-1,1):
            segment=[]
            for i in range(24):
                x=(i-11.5)/12
                sign=(-1)**i
                if name=="ripples":
                    segment.extend([point(i,x-.04,0),point(i,x,side*.08,0,side*.76),point(i,x+.04,0)])
                elif name=="strata":
                    segment.append(point(i,x,side*.37+.20,.0,-.52))
                    path(point(i,x,side*.37+.32,0,-.52),point(i,x,side*.37+.37,0,-.52))
                elif name=="streamers":
                    segment.append(point(i,x,.23*math.sin(5*x)+side*.08,0,side*.56*sign))
                elif name=="twins":
                    segment.append(point(i,side*(i+1)/25,.05,0,.81*sign))
                elif name=="switches":
                    segment.extend([point(i,x-.039,side*.09,0,side*.61),
                                    point(i,x+.039,side*.09,0,side*.61)])
                else:
                    segment.extend([point(i,x-.04,.11*side,0,side*.69),point(i,x+.04,-side*.1)])
            path(*segment)
    else:
        for i in range(24):
            x=(i-11.5)/12
            sign=(-1)**i
            def knot(u,v,amplitude=0,lean=0):
                return point(i,x+u/24,v,lean/24,amplitude)
            if name=="dovetails":
                path(knot(-.8,-.25,-.5),knot(.8,0),knot(-.8,.25,.5))
            elif name=="piers":
                # Break the uprights near the foot so adjacent glows leave
                # a transparent channel even on a minimum-width overlay.
                path(knot(-.5,.46),knot(-.5,.22,-.92),knot(.5,.22,-.92),knot(.5,.46))
                path(knot(-.82,.02,-.83),knot(.82,.02,-.83))
            elif name=="tassels":
                path(knot(0,-.48),knot(0,-.23,.84))
                path(knot(-.65,.04,.84),knot(0,-.23,.84),knot(.65,.04,.84))
            elif name=="pools":
                for j in range(3):
                    path(knot(-.78,.56-.22*j,-.89),knot(0,.68-.22*j,-.89),knot(.78,.56-.22*j,-.89))
            elif name=="envelopes":
                path(knot(-.79,.23,.49),knot(-.79,0,-.63),knot(0,-.18,-.63),
                     knot(.79,0,-.63),knot(.79,.23,.49),closed=True)
            elif name=="lanterns":
                path(knot(-.42,-.10,-.44),knot(.42,-.10,-.44),knot(.85,0),
                     knot(.42,.10,.44),knot(-.42,.10,.44),knot(-.85,0),closed=True)
                path(knot(0,.10,.44),knot(0,.24,.63))
            elif name=="planks":
                for j in range(4):
                    path(knot(-.68,.7-j*.12,-.36*j),knot(.68,.70-j*.12,-.36*j))
            elif name=="islets":
                y=.36*math.sin(i*.65)
                path(knot(-.82,y),knot(0,y-.06,-.48),knot(.82,y))
                path(knot(-.45,y+.12,.31),knot(.45,y+.12,.31))
            elif name=="skyline":
                path(knot(-.75,.65),knot(-.75,.29,-.94),knot(0,.29,-.94),
                     knot(0,.1,-.94),knot(.75,.1,-.94),knot(.75,.65))
            elif name=="flutes":
                path(knot(-.47,.05,.78),knot(-.47,-.02,-.76),
                     knot(0,-.09,-.76),knot(.47,-.02,-.76),knot(.47,.05,.78))
            elif name=="mosaic":
                y=.31*sign
                path(knot(-.7,y-.05,-.50),knot(.7,y-.05,-.50),
                     knot(.7,y+.05,.50),knot(-.7,y+.05,.50),closed=True)
            elif name=="seeds":
                path(knot(0,.1,.4),knot(-.71,0),knot(0,-.1,-.4),knot(.71,0),closed=True)
            elif name=="feathers":
                path(knot(-.7,.45),knot(.3,.18,-.34),knot(.67,.05,-.92))
            elif name=="pages":
                path(knot(-.6,.38),knot(-.6,.03,-.72),knot(.5,.12,-.72),knot(.5,.47))
            elif name=="chimes":
                path(knot(0,-.78),knot(0,-.31,1.02))
                path(knot(-.48,-.22,1.02),knot(.48,-.22,1.02))
            elif name=="inkdrops":
                path(knot(0,0),knot(-.62,sign*.08,sign*.61),knot(0,sign*.16,sign*.7),
                     knot(.62,sign*.08,sign*.61),closed=True)
            elif name=="sails":
                path(knot(-.82,.5),knot(.73,.38,-1.23),knot(.73,.5),closed=True)
            elif name=="shutters":
                path(knot(.7,.47,.27),knot(-.7,-.11,-.8))
            elif name=="keys":
                path(knot(0,.46),knot(0,.14,-.83))
                path(knot(-.74,.56),knot(.74,.56))
            elif name=="confetti":
                for j in (-1,0,1):
                    path(knot(-.47,.43*j,.36*sign),knot(.47,.43*j+.08*sign,.36*sign))
            elif name=="stitches":
                path(knot(-.70,-.06,-.79),knot(.70,.06,-.79))
                path(knot(-.70,-.06,.79),knot(.70,.06,.79))
            elif name=="pleats":
                path(knot(-.74,.06,.71),knot(0,-.09,-.81),knot(.74,.06,.71))
            elif name=="prisms":
                path(knot(-.76,0),knot(0,-.08,-.81),knot(.76,0),closed=True)
            elif name=="tiles":
                for j in (-1,1):
                    path(knot(-.6,.11*j),knot(.6,.11*j),knot(.6,.19*j,.57*j),
                         knot(-.6,.19*j,.57*j),closed=True)
            elif name=="leaves":
                path(knot(-.64,.18,.46),knot(-.51,-.08,-.35),knot(.64,-.18,-.46),
                     knot(.51,.08,.35),closed=True)
            elif name=="kites":
                path(knot(0,.04,-.83),knot(-.67,.11,-.67),knot(0,.28,-.45),
                     knot(.67,.11,-.67),closed=True)
                path(knot(0,.28,-.45),knot(.49,.69,-.21))
            elif name=="typebars":
                path(knot(-.63,sign*.18,sign*.64),knot(.63,sign*.18,sign*.64))
                path(knot(0,sign*.18,sign*.64),knot(0,0))
            else:
                raise ValueError(name)
    return {"radial":name in RADIAL,"paths":paths}


SPECTRA={name:spectrum(name) for _,name in FAMILIES.values()}
