"""Editor counterpart of ClockDial.qml. Paint at the short edge, never stretch."""
import math
import re
from functools import lru_cache

from PySide6.QtCore import QDate, QDateTime, QPointF, QRectF, Qt, QTime
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetricsF,
    QLinearGradient,
    QPainterPath,
    QPen,
    QPolygonF,
)

from ..clock_dials import DIALS, palette
from ..material import resolved_face


def period(props,cycle):
    return cycle*{"Half speed":2,"Quarter speed":4}.get(props["dialPace"],1)


@lru_cache(maxsize=64)
def contour(key, blend):
    profile = DIALS[key]
    path = QPainterPath()
    for p, q in zip(profile["path"], profile["openPath"]):
        points = [x + (y-x)*blend for x,y in zip(p[1:],q[1:])]
        if p[0] == "M":
            path.moveTo(*points)
        else:
            path.cubicTo(*points)
    return path


def paint_dial(p, rect, card, tokens, family, phase, cycle, strength, scale=1, stamp=None, pulse=0):
    props = card.props
    key = resolved_face(card)
    d = min(rect.width(),rect.height())
    if d <= 0:
        return
    stamp = stamp or QDateTime(QDate(2026,12,15), QTime(10,9,37)).addMSecs(round(phase*1000))
    time = stamp.time()
    seconds = time.second() + (time.msec()/1000 if props["dialSeconds"]=="Sweep" else 0)
    minute = time.minute() + time.second()/60
    display = props["dialDisplay"]
    if display == "Automatic":
        display = "Stacked" if card.style=="split" else "Analog"
    analog = display in ("Analog","Hybrid")
    marks = props["dialMarkers"]
    if marks == "Signature":
        marks = DIALS[key]["markers"] if analog else "Batons"
    movement,finish = props["dialMotion"],props["dialFinish"]
    angle = math.tau*phase/period(props,cycle) if strength else 0
    turn = {"Clockwise":angle/4,"Counterclockwise":-angle/4,
            "Pendulum":math.radians(12)*math.sin(angle)*strength}.get(movement,0)
    blend = (1-math.cos(angle))*.5*strength if movement=="Unfurl" else 0
    blend+=(1-blend)*pulse
    light,shade,paper,ink,accent,second = map(QColor,palette(props["dialTheme"],tokens))
    if card.backgroundColor:
        paper = QColor(card.backgroundColor)
        ink = QColor("#141414" if paper.lightnessF()>.55 else "#ffffff")
    if props["color"]:
        ink = QColor(props["color"])
    if card.backgroundColor:
        accent = second = ink
    if finish=="Tonal":
        shade = paper
        light = QColor.fromRgbF(*(a*.81+b*.19 for a,b in zip(paper.getRgbF()[:3],ink.getRgbF()[:3])))
    p.save()
    p.translate(rect.center()-QPointF(d/2,d/2))
    p.save()
    if card.cardOpacity>=0:
        p.setOpacity(p.opacity()*card.cardOpacity/100)
    p.setPen(Qt.NoPen)
    p.save()
    border = max(1,card.cardBorderWidth)*scale if card.borderColor and card.cardBorderWidth!=0 else 0
    if card.cornerRadius>=0:
        if border:
            p.setPen(QPen(QColor(card.borderColor),border))
        p.setBrush(light)
        p.drawRoundedRect(QRectF(.012*d,.012*d,.976*d,.976*d),card.cornerRadius*scale,card.cornerRadius*scale)
    else:
        inset = max(0,border/2-d*.009)
        side = d-2*inset
        p.translate(d/2,d/2)
        p.rotate(math.degrees(turn))
        p.scale(side,side)
        p.translate(-.5,-.5)
        gradient = QLinearGradient(.15,0,.85,1)
        gradient.setColorAt(0,light)
        gradient.setColorAt(1,shade)
        path = contour(key,round(blend,4))
        if finish=="Duotone":
            gradient.setColorAt(.499,light)
            gradient.setColorAt(.501,shade)
        p.fillPath(path,gradient)
        # A second, smaller cut from the same paper fits inside the first.
        p.save()
        p.setClipPath(path,Qt.IntersectClip)
        p.translate(.5,.5)
        p.rotate(180/DIALS[key]["lobes"]*(1+pulse*.45))
        p.scale(.925-.11*pulse,.925-.11*pulse)
        p.translate(-.5,-.5)
        p.setOpacity(p.opacity()*.58)
        p.fillPath(path,shade if finish!="Tonal" else ink)
        p.restore()
        if border:
            p.strokePath(path,QPen(QColor(card.borderColor),border/side))
    p.restore()
    edge = QColor(ink)
    edge.setAlphaF(.13)
    if finish!="Tonal":
        p.setPen(QPen(edge,max(1,d*.007)))
    p.setBrush(paper)
    p.drawEllipse(QPointF(d/2,d/2),.379*d,.379*d)
    p.restore()

    weight = {"Regular":400,"Medium":500,"Demi-bold":600,"Bold":700}.get(props["textStyle"],650)
    type_scale = max(.5,min(1.35,props["fontSize"]/62))

    def caption(text,x,y,w,h,size,color=ink,bold=weight):
        if not text:
            return
        font = QFont(family)
        font.setItalic(props["italic"])
        font.setWeight(QFont.Weight(bold))
        font.setLetterSpacing(QFont.AbsoluteSpacing,props["letterSpacing"]*scale)
        font.setPixelSize(max(3,round(size*type_scale*d)))
        metrics = QFontMetricsF(font)
        lines = text.split("\n")
        fit = min(1,w*d/max(1,max(metrics.horizontalAdvance(line) for line in lines)),
                  h*d/(metrics.height()*len(lines)))
        font.setPixelSize(max(3,math.floor(font.pixelSize()*fit)))
        p.setFont(font)
        p.setPen(color)
        p.drawText(QRectF((x-w/2)*d,(y-h/2)*d,w*d,h*d),Qt.AlignCenter,text)

    date_format = {"ISO date":"yyyy-MM-dd","Weekday":"dddd","Month & day":"MMM d","Day & date":"ddd  d"}
    date = stamp.toString(date_format[props["dialDate"]]).upper() if props["dialDate"]!="Off" else ""
    formatted = stamp.toString(props["format"])
    hybrid = display=="Hybrid"
    lower_window = analog and (hybrid or bool(date))
    window_width = .212 if marks=="All numerals" else .298 if hybrid or len(date)>7 else .244
    for i in range(0 if marks=="Bare" else 60 if marks=="Minute ticks" else 12):
        hour = i/5 if marks=="Minute ticks" else i
        if lower_window and abs(hour-6)<.96 or hybrid and date and min(hour,12-hour)<.96:
            continue
        major = hour%3==0
        a = hour*math.pi/6
        if analog and (marks=="All numerals" or marks=="Quarter numerals" and major):
            caption(str(hour or 12),.5+.299*math.sin(a),.5-.299*math.cos(a),.16,.11,
                    .091 if major else .065,accent if major else ink,weight if major else 500)
            continue
        minor = hour%1!=0
        w = max(1,d*(.005 if minor else .023 if major else .012))
        h = d*(.014 if minor else .052 if major else .032)
        p.save()
        p.translate(d/2,d/2)
        p.rotate(hour*30)
        p.setOpacity(p.opacity()*(.38 if minor else 1 if major else .72))
        p.setPen(Qt.NoPen)
        p.setBrush(accent if major else ink)
        p.drawRoundedRect(QRectF(-w/2,-.342*d,w,h),w/2,w/2)
        p.restore()

    if not analog:
        stacked = display=="Stacked"
        if stacked:
            formatted = re.sub(r"^(\d{1,2})[:.]?(?=\d\d)",r"\1\n",formatted)
        else:
            caption(date,.5,.314,.46,.084,.059,accent)
        caption(formatted,.5,.455 if stacked and date else .5,.435 if stacked else .563,
                .412 if stacked else .232,.19 if stacked else .21)
        caption(date if stacked else stamp.toString("MMM yyyy").upper() if props["dialDate"]=="Day & date" else "",
                .5,.694,.40,.084,.054,accent)
        p.restore()
        return
    if hybrid:
        caption(date,.5,.205,window_width,.076,.054,accent)
    if lower_window:
        width = window_width
        tint = QColor(accent)
        tint.setAlphaF(.14)
        p.setBrush(tint)
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(QRectF((.5-width/2)*d,.754*d,width*d,.082*d),.030*d,.030*d)
        caption(formatted if hybrid else date,.5,.795,width*.9,.082,.052)

    def hand(degrees,length,thickness,color,tail=.024):
        p.save()
        p.translate(d/2,d/2)
        p.rotate(degrees)
        p.setBrush(color)
        p.setPen(Qt.NoPen)
        if props["dialHands"]=="Lance" and thickness>.02:
            w = d*thickness*.675
            shoulder = d*(.73*(length+tail)-length)
            p.drawPolygon(QPolygonF([QPointF(0,-length*d),QPointF(w,shoulder),QPointF(0,d*tail),QPointF(-w,shoulder)]))
        else:
            if thickness>.02:
                p.setPen(QPen(paper,max(.5,scale)))
                if props["dialHands"]=="Fine":
                    thickness *= .53
            w = max(.8,thickness*d)
            p.drawRoundedRect(QRectF(-w/2,-d*length,w,d*(length+tail)),w/2,w/2)
        p.restore()

    hand((time.hour()%12+minute/60)*30,.182,.055,ink)
    hand(minute*6,.242,.038,accent)
    if props["dialSeconds"]!="Hidden":
        hand(seconds*6,.248 if lower_window else .281,.009,second,.073)
    p.setPen(QPen(paper,max(.5,.012*d)))
    p.setBrush(second if props["dialSeconds"]!="Hidden" else accent)
    p.drawEllipse(QPointF(d/2,d/2),.027*d,.027*d)
    p.restore()
