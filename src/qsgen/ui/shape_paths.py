"""Physical corner paths for connected groups, controls and animated tiles."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainterPath


def paint_flow(painter,box,clip,ink,pose,style="wave",*,bar=False):
    """Two overlapping paper edges, clipped to a stationary button."""
    painter.save()
    painter.setClipPath(clip,Qt.IntersectClip)
    painter.translate(box.topLeft())
    width,height=box.width(),box.height()
    if style=="sheen":
        center=width*pose["tide"]
        gradient=QLinearGradient(center-width*.4,0,center+width*.4,0)
        color=QColor(ink)
        for at,opacity in ((0,0),(.5,.065),(1,0)):
            color.setAlphaF(opacity)
            gradient.setColorAt(at,color)
        painter.fillRect(0,0,int(width),int(height),gradient)
        painter.restore()
        return
    if style=="rise":
        painter.translate(0,height)
        painter.rotate(-90)
        width,height=height,width
    elif style=="split":
        width/=2
    d=min(width*.24,height*.72)
    b=d if style=="fold" else pose["bend"]*d
    color=QColor(ink)
    for side in range(2 if style=="split" else 1):
        if side:
            painter.translate(width*2,0)
            painter.scale(-1,1)
        for offset,opacity in ((d*.45,.06),(0,.105)):
            x=width*pose["tide"]+offset
            edge=QPainterPath()
            edge.moveTo(0,0)
            edge.lineTo(x-b*.4,0)
            if style=="fold":
                edge.lineTo(x+b*.4,height)
            else:
                edge.cubicTo(x+d,height*.28,x-d,height*.72,x+b*.4,height)
            edge.lineTo(0,height)
            edge.closeSubpath()
            color.setAlphaF((.024 if offset else .055) if bar else opacity)
            painter.fillPath(edge,color)
    painter.restore()


def rounded(box, radii):
    a,b,c,d=(max(0,min(r,box.width()/2,box.height()/2)) for r in radii)
    x,y,w,h=box.x(),box.y(),box.width(),box.height()
    path=QPainterPath()
    path.moveTo(x+a,y)
    path.lineTo(x+w-b,y)
    path.quadTo(x+w,y,x+w,y+b)
    path.lineTo(x+w,y+h-c)
    path.quadTo(x+w,y+h,x+w-c,y+h)
    path.lineTo(x+d,y+h)
    path.quadTo(x,y+h,x,y+h-d)
    path.lineTo(x,y+a)
    path.quadTo(x,y,x+a,y)
    path.closeSubpath()
    return path
