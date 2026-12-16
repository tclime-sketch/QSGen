"""Static illustrations of the authored faces; no services/audio/network here."""
import math
import re
from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetrics,
    QFontMetricsF,
    QImageReader,
    QPainterPath,
    QPen,
    QTextLayout,
    QTextOption,
)

from ..clock_dials import DIALS
from ..faces import WIDGET_FACES
from ..intrinsic_motion import bar_pose, desktop_motion, motion_pattern, shape_pose
from ..material import expressive_faces, material_tokens, resolved_face
from ..model import DESKTOP
from .clock_dial import paint_dial
from .document_previews import paint_document
from .icons import draw_icon, sample_cover
from .material_components import load_typeface
from .shape_paths import paint_flow, rounded


@lru_cache(maxsize=8)
def finished_faces(roundness):
    return expressive_faces(WIDGET_FACES,roundness)


@lru_cache(maxsize=12)
def portrait_image(path, modified):
    reader=QImageReader(path)
    if reader.size().isValid():
        reader.setScaledSize(reader.size().scaled(512,512,Qt.KeepAspectRatio))
    return reader.read()


def paint_portrait(painter, box, filename):
    path=Path(filename).expanduser()
    if not filename or not path.is_absolute():
        return False
    try:
        image=portrait_image(str(path),path.stat().st_mtime_ns)
    except OSError:
        return False
    if image.isNull():
        return False
    side=min(box.width(),box.height())
    target=QRectF(0,0,side,side)
    target.moveCenter(box.center())
    size=min(image.width(),image.height())
    rect=QRectF((image.width()-size)/2,(image.height()-size)/2,size,size)
    path=QPainterPath()
    path.addEllipse(target)
    painter.save()
    painter.setClipPath(path,Qt.IntersectClip)
    painter.setRenderHint(painter.RenderHint.SmoothPixmapTransform)
    painter.drawImage(target,image,rect)
    painter.restore()
    return True


def paint_lyrics(painter,box,node,tokens,family,unit):
    """Illustrate the actual lyric reading structures with labeled sample text."""
    reading=node.get("reading","current")
    color=node.get("inkRole") or "onSurface"
    alignment=Qt.AlignLeft if node.get("align")=="left" else Qt.AlignCenter
    size=node.get("size",40)*(1.23 if reading in ("transcript","verse","timeline") else 1.08)
    def label(content,rect,size=20,color=color,weight=500,alignment=alignment):
        font=QFont(family)
        font.setPixelSize(max(5,round(size*unit)))
        font.setWeight(QFont.Weight(weight))
        flags=alignment|Qt.AlignVCenter|Qt.TextWordWrap
        while font.pixelSize()>6:
            bounds=QFontMetrics(font).boundingRect(rect.toRect(),flags,content)
            if bounds.height()<=rect.height() and bounds.width()<=rect.width():
                break
            font.setPixelSize(font.pixelSize()-1)
        painter.setFont(font)
        painter.setPen(QColor(tokens[color]))
        if "Make something" not in content or not node.get("highlightWords",True):
            painter.drawText(rect,flags,content)
            return
        layout=QTextLayout(content,font)
        option=QTextOption()
        option.setAlignment(Qt.AlignLeft if alignment==Qt.AlignLeft else Qt.AlignHCenter)
        option.setWrapMode(QTextOption.WordWrap)
        layout.setTextOption(option)
        sung=QTextLayout.FormatRange()
        sung.start=content.index("Make")
        sung.length=len("Make something")
        hue=QColor(tokens["tertiary"]).hslHueF()
        emphasis=QColor.fromHslF(hue if hue>=0 else .48,.85,.73 if QColor(tokens[color]).lightnessF()>.5 else .25)
        sung.format.setForeground(QColor(node["highlightColor"]) if node.get("highlightColor") else emphasis)
        layout.setFormats([sung])
        layout.beginLayout()
        height=0
        while (line:=layout.createLine()).isValid():
            line.setLineWidth(rect.width())
            line.setPosition(QPointF(0,height))
            height+=line.height()
        layout.endLayout()
        layout.draw(painter,QPointF(rect.left(),rect.center().y()-height/2))
    if reading in ("transcript","verse","timeline"):
        for i,line in enumerate(("Find a fresh perspective","Make something yours","Leave room to breathe")):
            row=QRectF(box.x(),box.y()+box.height()*(0,.24,.76)[i],box.width(),box.height()*(.52 if i==1 else .24))
            if i==1 and reading=="transcript":
                painter.setPen(Qt.NoPen)
                painter.setBrush(QColor(tokens["primaryContainer"] if i==1 else tokens["surfaceContainer"]))
                painter.drawRoundedRect(row,10*unit,10*unit)
            label((f"0:{i*4:02}  " if reading=="timeline" else "")+line,row,size if i==1 else size*.72,weight=650 if i==1 else 450)
    elif reading=="words":
        width=(box.width()-12*unit)/3
        for i,word in enumerate(("Make","something","yours")):
            tile=QRectF(box.x()+i*(width+6*unit),box.center().y()-box.height()*.22,width,box.height()*.44)
            spoken=i<2 and node.get("highlightWords",True)
            painter.setBrush(QColor(tokens["tertiaryContainer" if spoken else "surfaceContainerHigh"]))
            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(tile,12*unit,12*unit)
            label(word,tile.adjusted(3,0,-3,0),size,"onTertiaryContainer" if spoken else "onSurfaceVariant")
    elif reading=="stack":
        for i,words in enumerate(("Find a fresh perspective","Make something yours","Leave room to breathe")):
            tile=QRectF(box.x()+(i%2)*box.width()*.04,box.y()+box.height()*([.015,.255,.755][i]),box.width()*(.96 if i==1 else .86),box.height()*(.46 if i==1 else .23))
            painter.setBrush(QColor(tokens["primaryContainer" if i==1 else "surfaceContainerHigh"]))
            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(tile,15*unit,15*unit)
            label(words,tile.adjusted(6,0,-6,0),size if i==1 else size*.48,"onPrimaryContainer" if i==1 else "onSurfaceVariant")
    elif reading in ("poster","headline"):
        label("Make something yours",box,size,weight=750)
    else:
        label("Leave room to breathe" if reading=="next" else "Find a fresh perspective" if reading=="previous" else "Make something yours",box,size,weight=node.get("weight",600))


def paint_face(painter, card, rect, colors, scale, project=None,phase=0,hover=0,motion_paused=False,levels=None):
    expressive=project is not None
    tokens=material_tokens(project,seed=colors["accent"] if card.props["useThemeColors"] else None) if expressive else {}
    face = (finished_faces(project.materialRoundness) if expressive else WIDGET_FACES)[card.id][resolved_face(card) if expressive else card.appearance]
    layers=face["layers"]
    if card.id=="usercard" and card.style=="greeting":
        layers=[n for n in layers if n.get("value")!="$initial"]
    themed = card.props["useThemeColors"]
    paper = QColor(card.backgroundColor or (tokens["surfaceContainerHigh"] if expressive else colors["background"] if themed else face["paper"]))
    ink = QColor(card.props["color"] or (tokens["onSurface"] if expressive else colors["foreground"] if themed else face["ink"]))
    accent = QColor(tokens["primary"] if expressive else colors["accent"] if themed else face["accent"])
    family = card.props["fontFamily"] or (project.font if project and project.font not in ("Sans Serif","Roboto Flex") else face["font"])
    load_typeface()
    enabled=bool(project and desktop_motion(project,card.id) and not motion_paused)
    active=enabled and project.materialAmbientMotion
    if not enabled:
        hover=0
    pulse=0
    if levels and active and project.pulseDesktop:
        voice="Bass" if card.id in ("media","clock","focus","battery") else (
            "Treble" if card.id in ("weather","resources","storage","calendar") else "Mids")
        pulse=levels.level(project,card,voice)
    if expressive and card.id=="clock" and resolved_face(card) in DIALS:
        cycle=project.materialAmbientDuration/1000*(1.65 if project.motion=="Calm" else 1)
        paint_dial(painter,rect,card,tokens,family,phase if enabled else 0,cycle,
                   project.materialAmbientStrength/100 if active else 0,scale,pulse=pulse)
        return
    sample = {
        "time": "12:48", "hour": "12", "minute": "48", "timeWords": "twelve\nforty eight",
        "date": "11 December · 2026", "weekday": "Friday", "timestamp": "2026-12-11 / 12:48",
        "temperature": ("64°F" if card.props.get("units")=="Fahrenheit" else "18°C") if card.props.get("location") else "Set location",
        "location": card.props.get("location") or "Choose a location",
        "name": card.props.get("displayName") or "You", "initial": (card.props.get("displayName") or "Y")[0].upper(),
        "greeting": "Good afternoon", "uptime": "Local user · uptime", "cpu": "8%", "ramLabel": "42% RAM",
        "network": "↓ 12 KiB/s", "value": "82%" if card.id=="battery" else "42%", "caption": "Battery charge" if card.id=="battery" else card.props.get("mountPoint","Ready when you are."),
        "timer": f"{card.props.get('workMinutes',25)}:00", "noteStatus": "On this device",
        "taskSummary": "To do" if card.props.get("initialTasks") else "Tasks", "month": "December 2026", "track": "A song worth keeping", "artist": "Your favorite artist",
        "dayNumber":"11","year":"2026","monthName":"December","unit":"°F" if card.props.get("units")=="Fahrenheit" else "°C","weatherStatus":"Current observation" if card.props.get("location") else "Waiting for weather",
        "ramValue":"42%","powerState":"On battery","shortState":{"focus":"Off","battery":"DC","storage":card.props.get("mountPoint","/")}.get(card.id,""),
        "mediaPosition":"1:12","freeSpace":"64G free","usedSpace":"42% used",
        "wordCount":str(len(card.props.get("initialText","").split()))+" words",
        "noteExcerpt":card.props.get("initialText","").split("\n")[0] or "A blank page",
        "taskCount":str(len(card.props.get("initialTasks","").splitlines())),
        "tasksLeft":str(sum(bool(line.strip()) for line in card.props.get("initialTasks","").splitlines()))+" left",
        "selectedDate":"Monday, 14 Dec", "session":"Focus", "mediaDuration":"3:18",
        "freeBytes":"64G", "usedBytes":"46G", "batteryTime":"4h 18m left", "upload":"↑ 4 KiB/s",
        "profileDetail":"Fri, 11 Dec"+("  ·  Up 2h 16m" if card.props.get("showUptime") else ""),
        "weatherDetail":"Partly cloudy  ·  61%  ·  12 km/h" if card.props.get("location") else "",
    }
    if card.id=="weather":
        for i,(day,high,low) in enumerate((("Today",21,13),("Sat",20,15),("Sun",24,14))):
            if card.props["units"]=="Fahrenheit":
                high,low=round(high*1.8+32),round(low*1.8+32)
            sample[f"forecast{i}"]=f"{day}\n{high}° / {low}°" if card.props["location"] else "—"

    if card.id=="clock":
        from .preview import sample_text
        sample["time"]=sample_text(card)
    if card.id=="storage":
        sample["caption"]+=" · used space"
        if sample["shortState"]=="/":
            sample["shortState"]="Root"
    if card.id=="usercard" and not card.props.get("showUptime"):
        sample["uptime"]=""

    def area(n):
        return QRectF(rect.x()+n["x"]*rect.width(),rect.y()+n["y"]*rect.height(),n["w"]*rect.width(),n["h"]*rect.height())

    def pigment(token):
        return paper if not token or token=="paper" else accent if token=="accent" else ink if token=="ink" else QColor(token)

    def words(value):
        return sample.get(value[1:],value) if value.startswith("$") else value

    def local_ink(node):
        if card.props["color"]:
            return ink
        if node.get("inkRole") and not card.backgroundColor:
            return QColor(tokens[node["inkRole"]])
        center = area(node).center()
        material = None
        for layer in layers:
            if layer["type"] not in ("form","block","paper","oval","arch","cut","ticket","book","stamp","squircle","capsule","cookie","softbook","clover","diamond","fan","cloud"):
                continue
            if area(layer).contains(center):
                if expressive:
                    if card.props["color"]:
                        return ink
                    if card.backgroundColor and layer.get("color","paper")=="paper":
                        return QColor("#171717" if paper.lightnessF()>.5 else "#ffffff")
                    role=layer.get("materialRole","")
                    material=QColor(tokens[{"primary":"onPrimary","primaryContainer":"onPrimaryContainer","secondaryContainer":"onSecondaryContainer","tertiaryContainer":"onTertiaryContainer"}.get(role,"onSurface")])
                    continue
                material = pigment(layer.get("color","paper"))
        if expressive:
            if node.get("inkRole"):
                return QColor(tokens[node["inkRole"]])
            return material if material is not None else ink
        if material is not None and material.alpha():
            return paper if material==ink and paper.alpha() else QColor(colors["background"]) if material==ink else QColor("#151515" if accent.lightnessF()>.5 else "#ffffff") if material==accent else ink
        return QColor(colors["foreground"]) if ink.lightnessF()<.4 else ink

    unit = max(.25,min(rect.width()/360,rect.height()/240))
    angle=phase/(project.materialAmbientDuration/1000*(1.65 if project.motion=="Calm" else 1))*math.tau if active else 0
    painter.save()
    font_scale=card.props["fontSize"]/DESKTOP[card.id]["fontSize"]
    for node in layers:
        if (node["type"]=="glyph" or node.get("iconPart")) and not card.props["showIcon"]:
            continue
        if card.id=="lyrics" and (((node["type"]=="button" or node.get("kind")=="seek") and not card.props.get("showControls",True))
                or (node.get("credit",node.get("value")) in ("$track","$artist") and not card.props.get("showMetadata",True))):
            continue
        box = area(node)
        kind = node["type"]
        pose=shape_pose(node,angle,project.materialAmbientStrength/100 if active else 0,
                        pattern=motion_pattern(project.materialAmbientPattern) if active else "Shape flow")
        painter.save()
        painter.setClipRect(box.adjusted(-2,-2,2,2),Qt.IntersectClip)
        if node.get("rotate"):
            painter.translate(box.center())
            painter.rotate(node["rotate"])
            painter.translate(-box.center())
        color = QColor(tokens[node["materialRole"]]) if expressive and node.get("materialRole") and not (card.backgroundColor and node.get("color","paper")=="paper") else pigment(node.get("color","paper"))
        painter.setPen(Qt.NoPen)
        painter.setBrush(color)
        if kind not in ("text","button","slot","gauge","glyph") and node.get("color","paper")=="paper":
            if card.cardOpacity>=0:
                painter.setOpacity(painter.opacity()*card.cardOpacity/100)
            if card.borderColor and card.cardBorderWidth!=0:
                painter.setPen(QPen(QColor(card.borderColor),max(.5,(card.cardBorderWidth if card.cardBorderWidth>=0 else 1)*scale)))
        if kind=="form":
            path=QPainterPath()
            blend=0 if pose["rotating"] else max(0,min(1,pose["morph"]+(1-pose["morph"])*(.35*hover+(1-.35*hover)*pulse)))
            spin=pose["spin"]
            fit=1
            if pose["rotating"]:
                radius=max(math.hypot(segment[i]-.5,segment[i+1]-.5) for segment in node["path"] for i in range(1,len(segment),2))
                fit=(.485+.014*pulse)/max(.485,radius)
            if node.get("circle"):
                size=min(box.width(),box.height())
                center=box.center()
                box=QRectF(0,0,size,size)
                box.moveCenter(center)
            targets=node.get("motionPath",node["morphPath"]) if active else node["morphPath"]
            for segment,target in zip(node["path"],targets):
                values=[v+(t-v)*blend for v,t in zip(segment[1:],target[1:])]
                if pose["rotating"]:
                    for j in range(0,len(values),2):
                        x,y=values[j]-.5,values[j+1]-.5
                        values[j]=.5+fit*(x*math.cos(spin)-y*math.sin(spin))
                        values[j+1]=.5+fit*(x*math.sin(spin)+y*math.cos(spin))
                values=[box.x()+v*box.width() if i%2==0 else box.y()+v*box.height() for i,v in enumerate(values)]
                if segment[0]=="M":
                    path.moveTo(*values)
                else:
                    path.cubicTo(*values)
            path.closeSubpath()
            if card.cornerRadius>=0:
                path=QPainterPath()
                path.addRoundedRect(box,card.cornerRadius*scale,card.cornerRadius*scale)
            painter.drawPath(path)
        elif kind in ("orbit","bridge"):
            p=painter
            p.setPen(QPen(QColor(tokens["outlineVariant"]),max(1,unit)))
            p.setBrush(Qt.NoBrush)
            if kind=="orbit":
                ring=QRectF(box)
                if node.get("circle"):
                    size=min(box.width(),box.height())
                    ring=QRectF(0,0,size,size)
                    ring.moveCenter(box.center())
                p.drawEllipse(ring.adjusted(2,2,-2,-2))
            else:
                path=QPainterPath()
                path.moveTo(box.x()+box.width()*.08,box.y()+box.height()*.92)
                path.cubicTo(box.x()+box.width()*.05,box.y()+box.height()*.20,box.x()+box.width()*.70,box.y()+box.height()*.98,box.x()+box.width()*.92,box.y()+box.height()*.08)
                p.drawPath(path)
        elif kind in ("block","paper","outline","squircle","capsule","softbook"):
            if kind=="outline":
                painter.setBrush(Qt.NoBrush)
                painter.setPen(QPen(color,max(.7,scale)))
            radius=card.cornerRadius*scale if card.cornerRadius>=0 else min(box.width(),box.height())/2 if kind=="capsule" else node.get("radius",project.materialRoundness if expressive else 0)*scale
            if card.cornerRadius<0 and (active or node.get("corners")) and min(box.width(),box.height())>10:
                target=box.adjusted(2*scale,2*scale,-2*scale,-2*scale)
                dx,dy=min(4*unit,target.width()*.045)*(1-pulse),min(3*unit,target.height()*.055)*(1-pulse)
                target=target.adjusted(dx,dy,-dx,-dy).translated(dx*pose["glideX"],dy*pose["glideY"])
                limit=min(target.width(),target.height())/2
                profile=node.get("corners",(1,1,1,1))
                path=rounded(target,[min(limit,max(2*scale,radius*k)) for k in profile])
            else:
                path=QPainterPath()
                path.addRoundedRect(box.adjusted(1,1,-1,-1),radius,radius)
            painter.drawPath(path)
        elif kind in ("cookie","clover","diamond","fan","cloud"):
            path=QPainterPath()
            radius=min(box.width(),box.height())/2
            for index in range(141):
                angle=index/140*math.tau
                lobes=node.get("lobes",{"cookie":8,"clover":4,"cloud":3,"fan":5,"diamond":4}[kind])
                modulation=(.04 if kind=="diamond" else .11)
                r=radius*(.87+modulation*((1-hover)*math.cos(angle*lobes)+hover*math.cos(angle*(lobes+2))))
                x,y=box.center().x()+math.cos(angle)*r,box.center().y()+math.sin(angle)*r
                if index:
                    path.lineTo(x,y)
                else:
                    path.moveTo(x,y)
            path.closeSubpath()
            painter.drawPath(path)
        elif kind=="oval":
            painter.drawEllipse(box.adjusted(1,1,-1,-1))
        elif kind=="arch":
            path=QPainterPath()
            path.moveTo(box.bottomLeft())
            path.lineTo(box.x(),box.y()+box.height()*.38)
            path.cubicTo(box.x(),box.y()-box.height()*.1,box.right(),box.y()-box.height()*.1,box.right(),box.y()+box.height()*.38)
            path.lineTo(box.bottomRight())
            path.closeSubpath()
            painter.drawPath(path)
        elif kind in ("cut","ticket","stamp","book"):
            path=QPainterPath()
            path.moveTo(box.x()+box.width()*.08,box.y())
            path.lineTo(box.right()-box.width()*.08,box.y())
            path.lineTo(box.right(),box.y()+box.height()*.1)
            path.lineTo(box.right(),box.bottom()-box.height()*.1)
            path.lineTo(box.right()-box.width()*.08,box.bottom())
            path.lineTo(box.x()+box.width()*.08,box.bottom())
            path.lineTo(box.x(),box.bottom()-box.height()*.1)
            path.lineTo(box.x(),box.y()+box.height()*.1)
            path.closeSubpath()
            painter.drawPath(path)
        elif kind=="rule":
            painter.fillRect(box,color)
        elif kind=="glyph":
            side=max(1,min(box.width(),box.height())-4*scale)
            icon_box=QRectF(0,0,side,side)
            icon_box.moveCenter(box.center())
            draw_icon(painter,node["glyph"],icon_box,local_ink(node))
        elif kind=="decoration":
            faint=QColor(accent)
            faint.setAlphaF(.13)
            painter.setBrush(faint)
            if node["motif"] in ("brackets","postmark"):
                painter.drawEllipse(box.adjusted(box.width()*.2,box.height()*.2,-box.width()*.2,-box.height()*.2))
        elif kind in ("grid","ruled","barcode","brackets","postmark"):
            faint=QColor(accent)
            faint.setAlphaF(.25)
            painter.setPen(QPen(faint,.7))
            for y in range(8,max(9,round(box.height())),max(4,round(18*scale))):
                painter.drawLine(box.x(),box.y()+y,box.right(),box.y()+y)
            if kind=="grid" or kind=="barcode":
                for x in range(8,max(9,round(box.width())),max(3,round((4 if kind=="barcode" else 18)*scale))):
                    painter.drawLine(box.x()+x,box.y(),box.x()+x,box.bottom())
        elif kind=="gauge":
            painter.setBrush(Qt.NoBrush)
            meter=QColor(tokens.get(node.get("meterRole"),accent))
            track=QColor(meter)
            track.setAlphaF(.18)
            amount={"ram":.42,"cpu":.08,"taskProgress":0,"lyricProgress":.58,"day":.53}.get(
                node.get("value"),{"focus":0,"battery":.82}.get(card.id,.42))
            if "lane" in node:
                amount=max(0,min(1,amount*2-node["lane"]))
            gauge=node["kind"]
            if gauge=="history":
                step=box.width()/30
                painter.setPen(QPen(meter,max(.7,step*.68),Qt.SolidLine,Qt.RoundCap))
                for j in range(30):
                    height=(.41+.035*math.sin(j*.7) if node.get("memory") else .06+.54*math.sin(j*.35)**8)
                    x=box.left()+(j+.5)*step
                    painter.drawLine(QPointF(x,box.bottom()-unit),QPointF(x,box.bottom()-box.height()*height))
            elif node.get("scallops"):
                r=min(box.width(),box.height())*.49
                for hue,part in ((track,1),(meter,amount)):
                    if not part:
                        continue
                    path=QPainterPath()
                    steps=math.ceil(part*180)
                    for j in range(steps+1):
                        a=math.tau*part*j/steps-math.pi/2
                        radius=r*(.83+.047*math.sin(a*node["scallops"]))
                        point=box.center()+QPointF(math.cos(a),math.sin(a))*radius
                        if j:
                            path.lineTo(point)
                        else:
                            path.moveTo(point)
                    painter.strokePath(path,QPen(hue,max(.8,r*.135),Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
            elif "clock" in gauge or gauge in ("arc","rings","radar","semicircle","fan","horseshoe"):
                size=min(box.width(),box.height())*.86
                ring=QRectF(0,0,size,size)
                ring.moveCenter(box.center())
                if "clock" in gauge:
                    painter.setPen(Qt.NoPen)
                    painter.setBrush(QColor(tokens["primaryContainer"]))
                    painter.drawEllipse(ring)
                    c=ring.center()
                    def point(a,r):
                        return c+QPointF(math.sin(a)*size*r,-math.cos(a)*size*r)
                    clock_ink=QColor(tokens["onPrimaryContainer"])
                    painter.setBrush(clock_ink)
                    for j in range(12):
                        painter.drawEllipse(point(j*math.pi/6,.415),size*.015,size*.015)
                    for a,length,thickness,hue in ((.8*math.pi/6,.24,.048,clock_ink),(48*math.pi/30,.35,.03,clock_ink),
                                                  ((phase if project and project.motion!="Off" and project.materialMotion else 0)*math.pi/30,.375,.014,accent)):
                        painter.setPen(QPen(hue,max(.8,thickness*size),Qt.SolidLine,Qt.RoundCap))
                        painter.drawLine(c,point(a,length))
                else:
                    start,span=(225,270) if gauge=="horseshoe" else (90,360)
                    for hue,part in ((track,1),(meter,amount)):
                        stroke=size*(.11 if gauge=="horseshoe" else .078)
                        if node.get("breathing"):
                            stroke*=.8+.48*pose["morph"]
                        painter.setPen(QPen(hue,max(1,stroke),Qt.SolidLine,Qt.RoundCap))
                        painter.drawArc(ring,start*16,-round(span*part*16))
            elif gauge=="wave":
                stroke=max(.9,box.height()*.24)
                run=max(0,box.width()-stroke)
                cycles=max(2,math.floor(run/(30*unit)+.5))
                for hue,part in ((track,1),(meter,amount)):
                    if not part:
                        continue
                    path=QPainterPath()
                    steps=max(2,math.ceil(cycles*16*part))
                    for j in range(steps+1):
                        t=part*j/steps
                        x=box.left()+stroke/2+run*t
                        y=box.center().y()+box.height()*.32*math.sin(math.tau*cycles*t-angle-pulse*2.7)
                        if j:
                            path.lineTo(x,y)
                        else:
                            path.moveTo(x,y)
                    painter.strokePath(path,QPen(hue,stroke,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
            elif gauge in ("vertical","hairline"):
                painter.setPen(Qt.NoPen)
                for hue,part in ((track,1),(meter,amount)):
                    painter.setBrush(hue)
                    painter.drawRoundedRect(box.adjusted(0,box.height()*(1-part),0,0),box.width()/2,box.width()/2)
            else:
                painter.setPen(Qt.NoPen)
                count={"cells":6,"ticks":24,"segments":10,"dots":10}.get(gauge,1)
                step=box.width()/count
                gap=min(step*.26,3*scale) if count>1 else 0
                for j in range(count):
                    height=box.height()*(.58 if gauge=="ticks" and j%4 else 1)
                    if node.get("breathing"):
                        height*=.32+.68*pose["morph"]
                    if node.get("rule"):
                        amount=1
                    for hue,part in ((track,1),(meter,max(0,min(1,amount*count-j)))):
                        painter.setBrush(hue)
                        painter.drawRoundedRect(QRectF(box.x()+step*j+gap/2,box.center().y()-height/2,
                                                       (step-gap)*part,height),height*.4,height*.4)
        elif kind in ("text","button","slot"):
            if node.get("kind")=="portrait":
                if not paint_portrait(painter,box,card.props["portrait"]):
                    font=QFont(family)
                    font.setPixelSize(max(5,round(min(box.width(),box.height())*.72)))
                    font.setWeight(QFont.Bold)
                    painter.setFont(font)
                    painter.setPen(local_ink(node))
                    painter.drawText(box,Qt.AlignCenter,sample["initial"])
                painter.restore()
                continue
            if node.get("kind")=="seek" and node.get("wavy"):
                start=box.x()+5*unit
                end=box.right()-5*unit
                thumb=start+(end-start)*.36
                cy=box.center().y()
                path=QPainterPath()
                path.moveTo(start,cy)
                for i in range(1,51):
                    x=start+i/50*(thumb-start-5*unit)
                    path.lineTo(x,cy+4*unit*math.sin((x-start)*.24/unit-angle))
                pen=QPen(accent,max(.8,unit*3),Qt.SolidLine,Qt.RoundCap)
                painter.strokePath(path,pen)
                painter.setPen(pen)
                painter.drawLine(QPointF(thumb,cy-unit*10),QPointF(thumb,cy+unit*10))
                painter.setOpacity(painter.opacity()*.27)
                painter.drawLine(QPointF(thumb+5*unit,cy),QPointF(end,cy))
                painter.restore()
                continue
            if node.get("kind")=="seek":
                painter.setPen(Qt.NoPen)
                height=min(10*scale,box.height()*.6)
                for hue,start,end in (("primary",.025,.36),("secondaryContainer",.42,.975)):
                    painter.setBrush(QColor(tokens[hue]))
                    painter.drawRoundedRect(QRectF(box.x()+start*box.width(),box.center().y()-height/2,
                                                   box.width()*(end-start),height),height/2,height/2)
                painter.setBrush(accent)
                painter.drawRoundedRect(QRectF(box.x()+.39*box.width()-2*scale,box.y(),4*scale,box.height()),2,2)
                painter.restore()
                continue
            if kind=="slot" and node["kind"] in ("calendar","notes","tasks"):
                paint_document(painter,box,node,tokens|{"previewInk":local_ink(node).name()},family,unit,card.props)
                painter.restore()
                continue
            if kind=="slot" and node["kind"]=="lyrics":
                preview_node=node|{"inkRole":"lyricInk","size":node.get("size",40)*font_scale,
                                   "highlightWords":card.props["highlightWords"],"highlightColor":card.props["highlightColor"]}
                paint_lyrics(painter,box,preview_node,tokens|{"lyricInk":local_ink(node).name()},family,unit)
                painter.restore()
                continue
            if kind=="slot" and node["kind"] in ("lyricArt","mediaArt"):
                art=QRectF(box)
                if node.get("disc"):
                    side=min(box.width(),box.height())
                    art=QRectF(0,0,side,side)
                    art.moveCenter(box.center())
                if card.props["showArtwork"]:
                    sample_cover(painter,art,node.get("disc",False))
                    painter.restore()
                    continue
                painter.setBrush(QColor(tokens["tertiaryContainer"]))
                painter.setPen(Qt.NoPen)
                if node.get("disc"):
                    painter.drawEllipse(art)
                else:
                    painter.drawRoundedRect(art,18*unit,18*unit)
                size=min(art.width(),art.height())*.4
                glyph=QRectF(0,0,size,size)
                glyph.moveCenter(art.center())
                draw_icon(painter,"media",glyph,tokens["onTertiaryContainer"])
                if node.get("disc"):
                    pen=QColor(tokens["onTertiaryContainer"])
                    pen.setAlphaF(.20)
                    painter.setPen(QPen(pen,max(.5,scale)))
                    painter.setBrush(Qt.NoBrush)
                    for inset in (.08,.13,.18):
                        pad=art.width()*inset
                        painter.drawEllipse(art.adjusted(pad,pad,-pad,-pad))
                painter.restore()
                continue
            foreground = local_ink(node)
            font=QFont(card.props["fontFamily"] or (project.font if project and project.font not in ("Sans Serif","Roboto Flex") else node.get("font") or family))
            font.setPixelSize(max(4,round(node.get("size",14)*unit*(font_scale if kind=="text" else 1))))
            weight={"Regular":400,"Medium":500,"Demi-bold":600,"Bold":700}.get(card.props["textStyle"],node.get("weight",500))
            font.setWeight(QFont.Weight(weight))
            font.setItalic(card.props["italic"])
            font.setLetterSpacing(QFont.AbsoluteSpacing,card.props["letterSpacing"]*unit or node.get("tracking",0)*font.pixelSize())
            painter.setFont(font)
            painter.setPen(foreground if expressive or node.get("color","ink")=="ink" else pigment(node["color"]))
            alignment=Qt.AlignHCenter if node.get("align")=="center" else Qt.AlignRight if node.get("align")=="right" else Qt.AlignLeft
            content=words(node.get("value",node.get("label","")))
            if node.get("vertical"):
                center=box.center()
                painter.translate(center)
                painter.rotate(-90)
                painter.translate(-center)
                box=QRectF(center.x()-box.height()/2,center.y()-box.width()/2,box.height(),box.width())
            if card.id=="clock" and card.style=="split" and node.get("value")=="$time":
                content=content.replace(":","\n")
            if kind=="text":
                flags=(0 if node.get("value")=="$temperature" else Qt.TextWordWrap)|alignment|Qt.AlignVCenter
                while font.pixelSize()>6:
                    measured=QFontMetricsF(font).boundingRect(box,flags,content)
                    if measured.width()<=box.width() and measured.height()<=box.height():
                        break
                    font.setPixelSize(font.pixelSize()-1)
                painter.setFont(font)
                if node.get("rolling") and re.fullmatch(r"\d{1,2}:\d\d(:\d\d)?",content):
                    widths=QFontMetricsF(font)
                    x=box.center().x()-widths.horizontalAdvance(content)/2
                    first,rest=content.split(":",1)
                    painter.setPen(foreground if card.props["color"] or card.backgroundColor else accent)
                    painter.drawText(QRectF(x,box.y(),box.width(),box.height()),Qt.AlignVCenter|Qt.AlignLeft,first)
                    painter.setPen(foreground)
                    painter.drawText(QRectF(x+widths.horizontalAdvance(first),box.y(),box.width(),box.height()),
                                     Qt.AlignVCenter|Qt.AlignLeft,":"+rest)
                    painter.restore()
                    continue
            if kind=="slot":
                slot=node["kind"]
                content=card.props["initialText"] or "A thought worth keeping…" if slot=="notes" else "\n\n".join(card.props["initialTasks"].splitlines() or ["Add your first task…"]) if slot=="tasks" else "Mo Tu We Th Fr Sa Su\n\n 1  2  3  4  5  6  7\n\n 8  9 10 11 12 13 14" if slot=="calendar" else "Your favorite line…\n\nAnd the next one" if slot=="lyrics" else "A song worth keeping\n\nYour favorite artist" if slot=="media" else "────────"
            if kind=="button":
                if expressive:
                    painter.setPen(Qt.NoPen)
                    tonal=node.get("treatment")=="tonal"
                    if node.get("treatment")!="text":
                        painter.setBrush(QColor(tokens["secondaryContainer" if tonal else "primary"]))
                        edge=min(box.height(),box.width())/2
                        path=rounded(box,[min(1,v)*edge for v in node.get("corners",(1,)*4)])
                        painter.drawPath(path)
                        if active and node.get("breathing"):
                            paint_flow(painter,box,path,tokens["onSecondaryContainer" if tonal else "onPrimary"],
                                       bar_pose(angle,project.materialAmbientStrength/100,motion_pattern(project.materialAmbientPattern)))
                            if pulse:
                                levels.wash(painter,box,path,project.pulseStyle,pulse,tokens["onSecondaryContainer" if tonal else "onPrimary"])
                    painter.setPen(foreground if node.get("treatment")=="text" else QColor(tokens["onSecondaryContainer" if tonal else "onPrimary"]))
                    font.setWeight(QFont.DemiBold)
                    font.setPixelSize(max(4,round(min(20*unit,box.height()*.5))))
                    while font.pixelSize()>5 and QFontMetrics(font).horizontalAdvance(content)>box.width()-4*scale:
                        font.setPixelSize(font.pixelSize()-1)
                    painter.setFont(font)
                else:
                    painter.setBrush(Qt.NoBrush)
                if card.id in ("lyrics","media") and node.get("action") in ("play","previous","next"):
                    side=min(28*unit,box.height()*.56,box.width()*.6)
                    draw_icon(painter,node["action"],QRectF(box.center().x()-side/2,box.center().y()-side/2,side,side),painter.pen().color())
                else:
                    painter.drawText(box,Qt.AlignCenter,content)
            else:
                painter.drawText(box,flags if kind=="text" else Qt.TextWordWrap|alignment|Qt.AlignTop,content)
        if pulse and kind in ("form","squircle","capsule"):
            shade="#291c54" if color.lightnessF()>.52 else "#f6f1ff"
            levels.wash(painter,box,path,project.pulseStyle,pulse*color.alphaF(),shade,round(node.get("delay",0)*6))
        painter.restore()
    painter.restore()
