"""Small shared drawing/interaction primitives, never a shared widget frame."""
from .material_shapes import form

P="primaryContainer"
S="secondaryContainer"
T="tertiaryContainer"
N="surfaceContainerHigh"


def box(left,top,right,bottom):
    """Bounds in hundredths of the artboard, exported as normalized rectangles."""
    if not (0<=left<right<=100 and 0<=top<bottom<=100):
        raise ValueError((left,top,right,bottom))
    return left/100,top/100,(right-left)/100,(bottom-top)/100


def tile(shape,bounds,tone=P,**options):
    """A number sets a corner radius; four radii specify connected edges."""
    rect=box(*bounds)
    if isinstance(shape,str):
        return organic(shape,rect,tone,**options)
    if isinstance(shape,tuple):
        radius=max(shape)
        return surface(rect,tone,radius,corners=[r/radius for r in shape],**options)
    return surface(rect,tone,shape,**options)


def surface(rect,role="surfaceContainer",radius=28,**extra):
    return dict(type="squircle",x=rect[0],y=rect[1],w=rect[2],h=rect[3],
                color="paper",materialRole=role,radius=radius,cornerScale=radius/32,**extra)


def organic(name,rect,role="primaryContainer",**extra):
    return form(name,*rect,role,**extra)


def label(value,rect,size=14,align="center",weight=550,**extra):
    return dict(type="text",value=value,x=rect[0],y=rect[1],w=rect[2],h=rect[3],
                size=size,align=align,weight=weight,font="Roboto Flex",color="ink",**extra)


def content(kind,rect,mode="",**extra):
    return dict(type="slot",kind=kind,x=rect[0],y=rect[1],w=rect[2],h=rect[3],mode=mode,**extra)


def action(key,rect,label="",treatment="filled"):
    return dict(type="button",action=key,x=rect[0],y=rect[1],w=rect[2],h=rect[3],
                label=label or {"play":"▶","previous":"‹","next":"›","save":"Save"}.get(key,key),
                treatment=treatment)


def meter(kind,value,rect,**extra):
    return dict(type="gauge",kind=kind,value=value,x=rect[0],y=rect[1],w=rect[2],h=rect[3],**extra)


def symbol(glyph,rect,**extra):
    return dict(type="glyph",glyph=glyph,x=rect[0],y=rect[1],w=rect[2],h=rect[3],color="ink",**extra)


def ornament(kind,rect,**extra):
    return dict(type=kind,x=rect[0],y=rect[1],w=rect[2],h=rect[3],
                color="paper",materialRole="outlineVariant",decoration=True,**extra)
