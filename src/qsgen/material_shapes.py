"""Original normalized cubic outlines shared by the editor and exported QML.

These are not sampled screenshots or copied Material/AOSP path assets. Curves
fill their own bounds, so wide widgets do not become tiny circular medallions.
"""
import math
from functools import lru_cache


def smooth(points):
    """Closed Catmull–Rom outline converted once to cubic Bezier segments."""
    result=[["M",*points[0]]]
    for i,p in enumerate(points):
        before=points[(i-1)%len(points)]
        after=points[(i+1)%len(points)]
        following=points[(i+2)%len(points)]
        result.append(["C",p[0]+(after[0]-before[0])/6,p[1]+(after[1]-before[1])/6,
                       after[0]-(following[0]-p[0])/6,after[1]-(following[1]-p[1])/6,*after])
    return [[segment[0],*(round(value,5) for value in segment[1:])] for segment in result]


# Concave shoulders and corner cut-ins leave room for an adjacent action.
# Each knot is rounded independently, including the re-entrant corners.
CUTS={
    "folio": ((0,0),(.54,0),(.66,.19),(1,.19),(1,1),(0,1)),
    "step": ((0,0),(1,0),(1,.61),(.69,.61),(.69,1),(0,1)),
    "cove": ((0,0),(.68,0),(.68,.36),(1,.36),(1,1),(0,1)),
    "wing": ((0,.25),(.39,.25),(.5,0),(1,0),(1,1),(0,1)),
    "sail": ((0,0),(.68,0),(1,.44),(1,1),(.29,1),(0,.64)),
    "keel": ((0,0),(1,0),(1,.74),(.63,1),(.37,1),(0,.74)),
    "hourglass": ((0,0),(1,0),(.84,.5),(1,1),(0,1),(.16,.5)),
    "canopy": ((0,.32),(.19,0),(.81,0),(1,.32),(1,1),(0,1)),
    "lozenge": ((0,.5),(.18,0),(.82,0),(1,.5),(.82,1),(.18,1)),
    "banner": ((0,0),(1,0),(.84,.5),(1,1),(0,1)),
    "breakwater": ((0,.22),(.27,.22),(.27,0),(1,0),(1,1),(0,1)),
    "dovetail": ((0,0),(.78,0),(1,.5),(.78,1),(0,1),(.14,.5)),
    "quay": ((0,0),(1,0),(1,1),(.48,1),(.48,.75),(0,.75)),
    "apron": ((0,0),(1,0),(1,.65),(.76,.65),(.76,1),(.24,1),(.24,.65),(0,.65)),
    "envelope": ((0,.21),(.5,0),(1,.21),(1,1),(0,1)),
    "shoal": ((0,0),(.33,0),(.48,.2),(1,.2),(1,1),(.66,1),(.5,.8),(0,.8)),
    "lantern": ((.2,0),(.8,0),(1,.38),(.83,1),(.17,1),(0,.38)),
    "terrace": ((0,0),(.47,0),(.47,.19),(.76,.19),(.76,.37),(1,.37),(1,1),(0,1)),
    "skyline": ((0,.3),(.22,.3),(.22,0),(.65,0),(.65,.27),(1,.27),(1,1),(0,1)),
}


def cut_path(points,opened):
    def toward(a,b,f):
        return tuple(round(.012+.976*(u+(v-u)*f),5) for u,v in zip(a,b))
    # Move the shoulder or waist, never the radius. Leave the outside frame
    # pinned so cutouts stay registered with the neighboring controls.
    if opened:
        def shift(t):
            return t if t in (0,1) else t+(.085 if t<=.5 else -.085)
        points=tuple((shift(x),shift(y)) for x,y in points)
    edges=[]
    for i,point in enumerate(points):
        prev,nxt=points[i-1],points[(i+1)%len(points)]
        radius=.14
        edges.append((toward(point,prev,min(.49,radius/math.dist(point,prev))),
                      toward(point,point,0),toward(point,nxt,min(.49,radius/math.dist(point,nxt)))))
    path=[["M",*edges[-1][2]]]
    for i,(start,vertex,end) in enumerate(edges):
        path.append(["C",*edges[i-1][2],*start,*start])
        path.append(["C",*vertex,*vertex,*end])
    return path


@lru_cache(maxsize=96)
def outline(name,pressed=False):
    if name in CUTS:
        return cut_path(CUTS[name],pressed)
    # Rounded superellipses and diamonds have broad, quiet centers for type.
    exponent={"pebble":3.1,"diamond":1.22,"pillow":4.3,"oval":2,"arch":3.3,
              "shield":2.8,"slant":3.2,"leaf":2.7,"gem":1.8}.get(name)
    points=[]
    for i in range(64):
        a=-math.pi/2+i/64*math.tau
        x,y=math.cos(a),math.sin(a)
        if exponent:
            p=exponent+(.45 if pressed else 0)
            x=math.copysign(abs(x)**(2/p),x)
            y=math.copysign(abs(y)**(2/p),y)
            if name=="pebble":
                x+=.12*math.sin(a*2)
            elif name=="leaf":
                x+=.17*y
            elif name=="slant":
                x+=.18*y
            elif name=="arch":
                y=(y if y<0 else y*.70+.30)
            elif name=="shield":
                x*=1-.16*max(0,y)
        elif name=="cloud":
            # A broad cloud canopy and calm lower edge, not a three-lobed blob.
            if y<0:
                y+=.16*math.cos(6*a+(.10 if pressed else 0))*(-y)**.4
            else:
                y*=.78
        else:
            lobes={"bloom":6,"clover":4,"scallop":10,"flower":8,"cloud":3,"sun":12}.get(name,5)
            depth=.045 if name=="scallop" else .075 if name=="sun" else .10
            r=1-depth+depth*math.cos(lobes*a+(.18 if pressed else 0))
            x*=r
            y*=r
        points.append((x,y))
    # Normalize both axes independently with a slight safety inset for AA.
    left,right=min(x for x,y in points),max(x for x,y in points)
    top,bottom=min(y for x,y in points),max(y for x,y in points)
    return smooth([(.015+.97*(x-left)/(right-left),.015+.97*(y-top)/(bottom-top)) for x,y in points])


def form(name,x,y,w,h,role="primaryContainer",**extra):
    # Compatible cubic knots let each organic silhouette open into a
    # different shape without moving its content or changing its bounds.
    target={"pillow":"pebble","pebble":"pillow","oval":"pebble","arch":"pillow",
            "leaf":"pillow","diamond":"gem","shield":"pebble","slant":"pillow",
            "cloud":"arch","gem":"diamond"}.get(name,name)
    return dict(type="form",shape=name,x=x,y=y,w=w,h=h,color="paper",materialRole=role,
                path=outline(name),morphPath=outline(name,True),
                motionPath=outline(target,True),**extra)
