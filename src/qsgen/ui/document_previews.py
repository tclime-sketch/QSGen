"""Labeled, offline editor illustrations of the native document primitives."""
import calendar
import math

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPen

from .shape_paths import rounded


def paint_document(p,box,node,tokens,family,unit,props):
    kind,mode=node["kind"],node.get("mode","")
    ink=QColor(tokens["previewInk"])
    def area(x,y,w,h):
        return QRectF(box.x()+x*box.width(),box.y()+y*box.height(),w*box.width(),h*box.height())
    def text(words,rect,size=14,align=Qt.AlignCenter,color=ink,weight=500):
        font=QFont(family)
        font.setPixelSize(max(5,round(size*unit)))
        font.setWeight(QFont.Weight(weight))
        p.setFont(font)
        p.setPen(QColor(color))
        p.drawText(rect,align|Qt.TextWordWrap,str(words))
    def panel(rect,role="surfaceContainerHigh",radius=12):
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(tokens[role]))
        p.drawRoundedRect(rect,radius*unit,radius*unit)
    if kind=="notes":
        note=props.get("initialText") or "A thought worth keeping…"
        size=props["fontSize"]*(1.65 if mode=="poster" else 1.4 if mode=="large" else .9 if mode=="quiet" else 1)
        p.setPen(QPen(QColor(tokens["outlineVariant"]),max(.5,unit*.7)))
        if mode in ("manuscript","book") or props.get("noteStyle")=="ruled":
            y=box.y()+22*unit
            while y<box.bottom():
                p.drawLine(box.x(),y,box.right(),y)
                y+=22*unit
        elif mode=="margin":
            p.drawLine(box.x()+22*unit,box.y(),box.x()+22*unit,box.bottom())
        elif mode=="dotgrid":
            for x in range(10,max(11,int(box.width()/unit)),18):
                for y in range(12,max(13,int(box.height()/unit)),18):
                    p.drawPoint(box.x()+x*unit,box.y()+y*unit)
        numbered=mode in ("numbered","outline","manuscript")
        if numbered:
            text("\n".join(f"{n:02}" for n in range(1,10)),QRectF(box.x(),box.y(),24*unit,box.height()),10,Qt.AlignTop,tokens["primary"])
        inset=30*unit if numbered or mode=="margin" else 8*unit
        font=QFont(family)
        font.setPixelSize(max(6,round(size*unit)))
        font.setItalic(props.get("italic",False) or mode in ("letter","poem"))
        font.setWeight(QFont.Weight(700 if mode=="poster" else 400))
        p.setFont(font)
        p.setPen(ink)
        align=Qt.AlignHCenter if mode in ("center","letter","poem") else Qt.AlignLeft
        p.drawText(box.adjusted(inset,4*unit,-8*unit,0),Qt.AlignTop|Qt.TextWordWrap|align,note)
        return
    if kind=="calendar":
        if mode in ("day","dateLine"):
            compact=node.get("compact")
            text("14",area(0,0,.4 if mode=="dateLine" else 1,1 if mode=="dateLine" or compact else .72),
                 min(160,box.height()/unit*.60,box.width()/unit*.70),weight=650)
            if not compact:
                text("Monday",area(.44,0,.56,1) if mode=="dateLine" else area(0,.77,1,.20),
                     min(16,box.width()/unit*.24,box.height()/unit*.16))
        elif mode in ("year","monthStrip","monthRail"):
            columns=1 if mode=="monthStrip" else (12 if box.width()>=360*unit else 3) if mode=="monthRail" else 4
            rows=12//columns
            for index in range(12):
                cell=area(index%columns/columns,index//columns/rows,1/columns,1/rows).adjusted(1,1,-1,-1)
                panel(cell,"primaryContainer" if index==11 else "surfaceContainerHigh",8)
                text(calendar.month_abbr[index+1] if mode=="monthRail" else calendar.month_name[index+1],cell,11)
        elif mode in ("radial","weekOrbit"):
            count=7 if mode=="weekOrbit" else 31
            text("14",area(.3,.3,.4,.4),27)
            for i in range(count):
                angle=i/count*math.tau-math.pi/2
                size=min(box.width(),box.height())*(.17 if count==7 else .075)
                cell=QRectF(box.center().x()+math.cos(angle)*(box.width()-size*1.6)/2-size/2,
                            box.center().y()+math.sin(angle)*(box.height()-size*1.6)/2-size/2,size,size)
                panel(cell,"primaryContainer",5)
                text(i+14 if count==7 else i+1,cell,9)
        elif mode in ("week","weekColumn"):
            for index,day in enumerate(("Mon","Tue","Wed","Thu","Fri","Sat","Sun")):
                cell=area(0 if mode=="weekColumn" else index/7,index/7 if mode=="weekColumn" else 0,
                          1 if mode=="weekColumn" else 1/7,1/7 if mode=="weekColumn" else 1).adjusted(1,1,-1,-1)
                panel(cell,"primary" if index==0 else "surfaceContainerHigh",24 if index==0 else 8)
                text(day+("   " if mode=="weekColumn" else "\n")+str(14+index),cell,13,color=tokens["onPrimary" if index==0 else "onSurface"])
        elif mode=="agenda":
            for index in range(5):
                cell=area(0,index/5,1,1/5).adjusted(1,1,-1,-1)
                if index==2:
                    panel(cell,"secondaryContainer",10)
                text(f"{12+index:02}    "+("Saturday","Sunday","Monday","Tuesday","Wednesday")[index],cell,12,Qt.AlignVCenter|Qt.AlignLeft)
        else:
            quarters=3 if mode=="quarter" else 1
            for quarter in range(quarters):
                month=12 if quarters==1 else 11+quarter
                year=2026+(month>12)
                month=(month-1)%12+1
                first,count=calendar.monthrange(year,month)
                w=box.width()/quarters
                if quarters>1:
                    text(calendar.month_abbr[month],QRectF(box.x()+quarter*w,box.y(),w,22*unit),13)
                else:
                    for weekday,letter in enumerate("MTWTFSS"):
                        text(letter,area(weekday/7,0,1/7,.13),11)
                for index in range(42):
                    day=index-first+1
                    if not 1<=day<=count:
                        continue
                    cell=QRectF(box.x()+quarter*w+(index%7)*w/7,box.y()+box.height()*.15+(index//7)*box.height()*.85/6,w/7,box.height()*.85/6).adjusted(1,1,-1,-1)
                    if quarters>1:
                        text(day,cell,min(10,w/unit/9))
                        continue
                    if mode!="quiet" or day==14:
                        panel(cell,"primary" if day==14 else "surfaceContainerHigh",24 if day==14 else 5)
                    text(day,cell,8 if quarters>1 else 12,color=tokens["onPrimary"] if day==14 else ink if mode=="quiet" else tokens["onSurface"])
        return
    # Real task structures are illustrated; no task is silently toggled here.
    rail=node.get("entry")=="rail" and box.width()/unit>=330
    top=node.get("entry")=="top"
    entry=QRectF(box.x(),box.y() if top or rail else box.bottom()-40*unit,
                 max(80*unit,box.width()*.22) if rail else box.width(),box.height() if rail else 40*unit)
    compact=not rail and entry.width()<204*unit
    add=min(36*unit,entry.width()*.24)
    save=add if compact else 52*unit
    field=QRectF(entry.x(),entry.y(),entry.width() if rail else max(1,entry.width()-8*unit-add-save),40*unit)
    p.fillPath(rounded(field,[v*unit for v in ((20,)*4 if rail else (20,7,7,20))]),QColor(tokens["surfaceContainerHighest"]))
    narrow=field.width()<96*unit
    text("Task" if narrow else "New task…",field.adjusted((8 if narrow else 14)*unit,0,0,0),12,Qt.AlignVCenter|Qt.AlignLeft,tokens["onSurfaceVariant"])
    for label,x,w in (("+",field.right()+4*unit,add),("✓" if compact else "Save",entry.right()-save,save)):
        rect=QRectF(entry.x(),entry.y()+(50 if label=="+" else 100)*unit,entry.width(),40*unit) if rail else QRectF(x,entry.y(),w,40*unit)
        panel(rect,"primary" if label=="+" else "secondaryContainer",18)
        text(label,rect,20 if label=="+" else 16 if compact else 12,color=tokens["onPrimary" if label=="+" else "onSecondaryContainer"])
    body=box.adjusted(entry.width()+12*unit if rail else 0,50*unit if top else 0,0,0 if rail or top else -50*unit)
    tasks=[t for t in props.get("initialTasks","").splitlines() if t.strip()] or ["Add your first task…"]
    columns=box.width()>=260*unit and mode in ("kanban","columns","split")
    tiles=mode in ("matrix","tiles","cards","steps")
    if columns:
        text("To do",QRectF(body.x(),body.y(),body.width()/2,20*unit),10,Qt.AlignLeft,tokens["primary"])
        text("Done",QRectF(body.center().x(),body.y(),body.width()/2,20*unit),10,Qt.AlignLeft,tokens["primary"])
        body.adjust(0,24*unit,0,0)
    row_y=body.y()
    for index,words in enumerate(tasks[:5]):
        if tiles:
            width=body.width()*.60 if mode=="steps" else body.width()/2 if body.width()/unit>=210 else body.width()
            cell=QRectF(body.x()+(index*width if mode=="steps" else (index%2)*width if body.width()/unit>=210 else 0),
                         body.y()+(0 if mode=="steps" else index//(2 if body.width()/unit>=210 else 1)*108*unit),width-6*unit,100*unit)
            if mode=="steps":
                cell.setHeight(min(cell.height(),body.height()))
        else:
            height=min(105,body.height()/unit) if mode=="focus" and index==0 else 32 if mode in ("quiet","compact") else 43
            cell=QRectF(body.x(),row_y,body.width()/(2 if columns else 1)-4*unit,height*unit)
            row_y=cell.bottom()+7*unit
        if cell.bottom()>body.bottom()+1:
            break
        bare=mode in ("quiet","compact","editorial","numbered","ledger")
        if not bare:
            panel(cell,"surfaceContainerHighest",16)
        numbered=mode in ("numbered","ledger","timeline","agenda")
        if numbered:
            text(f"{index+1:02}",cell.adjusted(4*unit,0,0,0),11,Qt.AlignLeft|Qt.AlignVCenter,tokens["primary"])
        p.setPen(QPen(QColor(tokens["primary"]),max(.6,unit)))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(QRectF(cell.x()+(31 if numbered else 7)*unit,cell.y()+10*unit if tiles else cell.center().y()-8*unit,16*unit,16*unit),4*unit,4*unit)
        inset=8 if tiles else 56 if numbered else 32
        text(words,cell.adjusted(inset*unit,34*unit if tiles else 2*unit,-12*unit,-2*unit),props["fontSize"],Qt.AlignVCenter|Qt.AlignLeft,ink if bare else tokens["onSurface"])
