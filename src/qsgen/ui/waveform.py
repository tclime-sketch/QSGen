"""Clearly illustrative samples using the same geometry as the QML renderer."""
import math

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QBrush, QColor, QLinearGradient, QPainterPath, QPen

from ..spectra import SPECTRA

SAMPLE_LEVELS = (.05, .12, .28, .5, .76, .9, .74, .44, .2, .14, .3, .56,
                 .82, .96, .78, .5, .22, .1, .18, .4, .64, .48, .24, .08)


def paint_wave(painter, rect, style, color, stroke, gain=1, props=None):
    props = props or {}
    pad = max(3, stroke*(2 if props.get("glow",0)>0 else 1)+2)
    middle = rect.center().y()
    amplitude = max(0, rect.height()/2-pad)*props.get("waveHeight",86)/100
    levels = [max(0,min(1,value*gain*(props.get("bassBoost",100)/100 if i<6 else 1)))**(props.get("responseCurve",85)/100)
              for i,value in enumerate(SAMPLE_LEVELS)]
    if props.get("reverseSpectrum"):
        levels.reverse()
    gradient = QLinearGradient(rect.topLeft(),rect.bottomRight())
    gradient.setColorAt(0,color)
    gradient.setColorAt(1,QColor(props.get("secondaryColor") or color))
    brush = QBrush(gradient)

    def points(mirrored=False, sign=1):
        return [QPointF(rect.left()+pad, middle)] + [
            QPointF(rect.left()+pad+(i+1)*(rect.width()-2*pad)/(len(levels)+1),
                    middle+(sign if mirrored else -1 if i % 2 else 1)*value*amplitude)
            for i, value in enumerate(levels)
        ] + [QPointF(rect.right()-pad, middle)]

    def curve(values):
        path = QPainterPath(values[0])
        for i in range(len(values)-1):
            p0,p1,p2,p3 = values[max(0,i-1)],values[i],values[i+1],values[min(len(values)-1,i+2)]
            if style=="steps":
                path.lineTo(QPointF((p1.x()+p2.x())/2,p1.y()))
                path.lineTo(QPointF((p1.x()+p2.x())/2,p2.y()))
                path.lineTo(p2)
            else:
                path.cubicTo(p1+(p2-p0)/6,p2-(p3-p1)/6,p2)
        if props.get("glow",0):
            halo=QColor(color)
            halo.setAlphaF(props["glow"]/100*.16)
            halo_pen=QPen(halo,stroke*3.5)
            halo_pen.setCapStyle(Qt.RoundCap)
            halo_pen.setJoinStyle(Qt.RoundJoin)
            painter.setPen(halo_pen)
            painter.drawPath(path)
            painter.setPen(pen)
        painter.drawPath(path)
        return path

    pen = QPen(brush, stroke)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    painter.setPen(pen)
    if style in SPECTRA:
        pattern=SPECTRA[style]
        rx,ry=rect.width()/2-pad,rect.height()/2-pad
        if min(rx,ry)<=0:
            return
        if pattern["radial"]:
            rx=ry=min(rx,ry)
        path=QPainterPath()
        path.setFillRule(Qt.WindingFill)
        for closed,*knots in pattern["paths"]:
            for j,(index,x,y,dx,dy) in enumerate(knots):
                value=levels[index]*props.get("waveHeight",86)/100
                point=rect.center()+QPointF(rx*(x+dx*value),ry*(y+dy*value))
                if j:
                    path.lineTo(point)
                else:
                    path.moveTo(point)
            if closed:
                path.closeSubpath()
        if pattern["paths"][0][0]:
            fill=QColor(color)
            fill.setAlphaF(props.get("fillOpacity",12)/100*color.alphaF())
            painter.fillPath(path,fill)
        if props.get("glow"):
            halo=QColor(color)
            halo.setAlphaF(props["glow"]/100*.16)
            for width in (3.5,2):
                painter.strokePath(path,QPen(halo,stroke*width,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
        painter.strokePath(path,pen)
    elif style in ("petal-fan","petals"):
        fan=style=="petal-fan"
        radius=max(0,min(rect.width(),rect.height())/2-pad)
        for i in range(0,len(levels),2):
            angle=math.pi*(.65+i/(len(levels)-2)*1.7 if fan else 2*i/len(levels)-.5)
            tip=radius*(.29+max(levels[i],levels[i+1])*.68)
            base=radius*(.33 if fan else .20)
            painter.save()
            painter.translate(rect.center())
            painter.rotate(math.degrees(angle))
            path=QPainterPath(QPointF(base,0))
            if fan:
                path.quadTo(tip*.72,radius*.14,max(base,tip),0)
            else:
                path.cubicTo(tip*.64,-tip*.25,tip,-tip*.19,tip,0)
                path.cubicTo(tip,tip*.19,tip*.64,tip*.25,base,0)
                path.closeSubpath()
            painter.drawPath(path)
            painter.restore()
    elif style in ("comet","orbit-rings"):
        radius=max(0,min(rect.width(),rect.height())/2-pad)
        for layer in range(3 if style=="orbit-rings" else 1):
            path=QPainterPath()
            for i in range(len(levels)*4+1):
                t=i/(len(levels)*4)
                value=levels[int(t*len(levels))%len(levels)]
                a=(t*math.pi*1.65 if style=="comet" else t*math.tau)-math.pi/2
                r=radius*(.22+layer*.23+value*.17 if style=="orbit-rings" else .34+t*.25+value*.30)
                point=rect.center()+QPointF(math.cos(a)*r,math.sin(a)*r)
                if i:
                    path.lineTo(point)
                else:
                    path.moveTo(point)
            if style=="orbit-rings":
                path.closeSubpath()
            painter.drawPath(path)
    elif style=="harp":
        for i in range(0,len(levels),2):
            value=max(levels[i],levels[min(i+1,len(levels)-1)])
            x=rect.x()+pad+(i+1)*(rect.width()-2*pad)/len(levels)
            y=middle-value*amplitude
            path=QPainterPath(QPointF(x,rect.bottom()-pad))
            path.cubicTo(QPointF(x-value*12,rect.y()+rect.height()*.62),QPointF(x+value*12,y),QPointF(x,y))
            painter.drawPath(path)
    elif style in ("stair-mirror","envelope"):
        upper,lower=points(True,-1),points(True,1)
        if style=="stair-mirror":
            for batch in (upper,lower):
                path=QPainterPath(batch[0])
                for before,after in zip(batch,batch[1:]):
                    path.lineTo(QPointF((before.x()+after.x())/2,before.y()))
                    path.lineTo(QPointF((before.x()+after.x())/2,after.y()))
                    path.lineTo(after)
                painter.drawPath(path)
        else:
            lower=[QPointF(p.x(),middle+(p.y()-middle)*.28) for p in lower]
            path=QPainterPath(upper[0])
            for point in upper[1:]+list(reversed(lower)):
                path.lineTo(point)
            path.closeSubpath()
            fill=QColor(color)
            fill.setAlphaF(props.get("fillOpacity",12)/100)
            painter.fillPath(path,fill)
            painter.drawPath(path)
    elif style == "dots":
        painter.setPen(Qt.NoPen)
        painter.setBrush(brush)
        for point in points():
            painter.drawEllipse(point, stroke, stroke)
    elif style in ("mirror","ribbon"):
        if style=="ribbon":
            path=QPainterPath(points(True,-1)[0])
            for point in points(True,-1)[1:]+list(reversed(points(True,1))):
                path.lineTo(point)
            path.closeSubpath()
            fill=QColor(color)
            fill.setAlphaF(props.get("fillOpacity",12)/100)
            painter.fillPath(path,fill)
            for k in (-.85,-.28,.28,.85):
                curve([QPointF(p.x(),middle+(p.y()-middle)*k*.65+k*amplitude*.26) for p in points()])
        else:
            curve(points(True, -1))
            curve(points(True, 1))
    elif style=="contour":
        for k in (.45,1.05,1.7):
            curve([QPointF(p.x(),rect.bottom()-pad-(middle-p.y())*k) for p in points(True,-1)])
    elif style in ("threads","cascade","double","braid","wing"):
        copies=5 if style=="threads" else 4 if style=="cascade" else 2
        for j in range(copies):
            batch=[]
            for point in points():
                x,y=point.x(),point.y()
                if style=="wing":
                    x=rect.center().x()+(1 if j else -1)*(point.x()-rect.x()-pad)/2
                    y=middle-abs(point.y()-middle)
                elif style=="cascade":
                    y=rect.y()+rect.height()*(j+1)/5-abs(point.y()-middle)*.29
                elif style=="braid":
                    y=middle+(-1 if j else 1)*(point.y()-middle)
                else:
                    y=rect.y()+rect.height()*(j+1)/(copies+1)+(point.y()-middle)/(copies+1)
                batch.append(QPointF(x,y))
            curve(batch)
    elif style in ("beads","rail","led"):
        painter.setPen(Qt.NoPen)
        painter.setBrush(brush)
        for i,value in enumerate(levels):
            x=rect.x()+pad+(i+.5)*(rect.width()-2*pad)/len(levels)
            if style=="led":
                for j in range(math.ceil(value*10)):
                    painter.drawRect(x-stroke,middle-j*amplitude/10,stroke*2,max(1,amplitude/14))
            else:
                y=middle if style=="rail" else middle+math.sin(i/len(levels)*math.tau)*value*amplitude
                radius=max(1,stroke*(.3+value*1.3))
                painter.drawEllipse(QPointF(x,y),radius,radius)
                if style=="rail":
                    painter.drawEllipse(QPointF(x,rect.y()+rect.height()*.32),max(1,stroke*value),max(1,stroke*value))
    elif style in ("ridge","shore","saw","zigzag","scope"):
        batch=[]
        for i,point in enumerate(points(True,-1)):
            value=levels[i-1] if 0<i<=len(levels) else 0
            y=middle+(-1 if i%2 else 1)*value*amplitude if style=="zigzag" else rect.y()+rect.height()*.6-value*amplitude*.85 if style=="shore" else middle-value*amplitude*.45 if style=="scope" else rect.bottom()-pad-value*amplitude*(1.5 if style=="ridge" else 1)
            batch.append(QPointF(point.x(),y))
        if style in ("saw","zigzag"):
            path=QPainterPath(batch[0])
            for i,point in enumerate(batch[1:],1):
                path.lineTo(point)
                if style=="saw" and not i%3:
                    path.lineTo(point.x(),rect.bottom()-pad)
            painter.drawPath(path)
        else:
            curve(batch)
        if style=="shore":
            pen.setDashPattern([.7,3])
            painter.setPen(pen)
            curve([QPointF(p.x(),rect.y()+rect.height()*.64+(rect.y()+rect.height()*.60-p.y())*.65) for p in batch])
        if style=="scope":
            painter.drawLine(QPointF(rect.x()+pad,middle),QPointF(rect.right()-pad,middle))
    elif style in ("orbit","spiral","fan"):
        radius=max(0,min(rect.width(),rect.height())/2-pad)
        path=QPainterPath()
        for i in range(len(levels)*4+1):
            t=i/4
            index=int(t)%len(levels)
            value=levels[index]*(1-t%1)+levels[(index+1)%len(levels)]*(t%1)
            progress=i/(len(levels)*4)
            r=radius*(.12+progress*.45+value*.3 if style=="spiral" else .5+value*.45)
            a=progress*math.pi*1.6+math.pi*.7 if style=="fan" else progress*math.pi*(4 if style=="spiral" else 2)-math.pi/2
            point=rect.center()+QPointF(math.cos(a)*r,math.sin(a)*r)
            if style=="fan":
                path.moveTo(rect.center())
                path.lineTo(point)
            elif i==0:
                path.moveTo(point)
            else:
                path.lineTo(point)
        if style=="orbit":
            path.closeSubpath()
        painter.drawPath(path)
    elif style in ("spikes","barcode"):
        for i,value in enumerate(levels):
            x=rect.x()+pad+(i+.5)*(rect.width()-2*pad)/len(levels)
            if style=="barcode":
                painter.drawLine(QPointF(x,rect.y()+rect.height()*.75),QPointF(x,rect.y()+rect.height()*.75-value*amplitude*1.25))
            else:
                painter.drawLine(QPointF(x,middle-value*amplitude),QPointF(x,middle+value*amplitude))
    else:
        curve(points())
