"""The same proportions, symbols and allocation rules used by exported bars."""
from __future__ import annotations

import math

from PySide6.QtCore import QDate, QDateTime, QRectF, Qt, QTime
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QLinearGradient, QPainterPath, QPen

from ..bar_design import (
    BAR_COMPOSITIONS,
    bar_geometry,
    compact_label,
    edge_path,
    item_corner,
    item_ink,
    item_profile,
    item_role,
    rail_profile,
)
from ..intrinsic_motion import bar_moving, bar_pose, motion_pattern
from ..material import material_tokens
from ..material_shapes import outline
from ..model import Project
from ..visuals import allocate_zones
from .icons import draw_icon, sample_cover
from .material_components import load_typeface
from .shape_paths import paint_flow, rounded


def blend(a, b, amount):
    a, b = QColor(a), QColor(b)
    return QColor.fromRgbF(
        a.redF() * (1 - amount) + b.redF() * amount,
        a.greenF() * (1 - amount) + b.greenF() * amount,
        a.blueF() * (1 - amount) + b.blueF() * amount,
    )


def wallpaper(p, rect, colors, radius=12):
    p.save()
    path = QPainterPath()
    path.addRoundedRect(rect, radius, radius)
    p.setClipPath(path)
    light = QColor(colors["background"]).lightnessF() > 0.6
    base = "#ced5d3" if light else "#14181b"
    gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
    gradient.setColorAt(0, blend(base, colors["accent"], 0.12))
    gradient.setColorAt(1, blend(base, colors["accent"], 0.28))
    p.fillRect(rect, gradient)
    # Quiet folded-paper ribbons, not decorative UI cards or pretend widgets.
    for offset, amount in ((0.0, 0.35), (0.13, 0.24), (0.26, 0.13)):
        ribbon = QPainterPath()
        x, y, w, h = rect.x(), rect.y(), rect.width(), rect.height()
        ribbon.moveTo(x + w * (0.52 + offset), y - h * 0.1)
        ribbon.cubicTo(x + w * (0.2 + offset), y + h * 0.45,
                      x + w * (0.95 + offset), y + h * 0.3,
                      x + w * (0.6 + offset), y + h * 1.1)
        ribbon.lineTo(x + w * 1.4, y + h * 1.2)
        ribbon.lineTo(x + w * 1.4, y - h * 0.2)
        ribbon.closeSubpath()
        fill = QLinearGradient(x, y, x + w, y + h)
        fill.setColorAt(0, blend(base, colors["accent"], amount + 0.1))
        fill.setColorAt(0.55, blend(base, colors["accent"], amount))
        fill.setColorAt(1, blend(base, "#000000" if not light else "#ffffff", 0.2))
        p.fillPath(ribbon, fill)
    p.restore()


def sample_text(widget):
    props = widget.props
    if "label" in props:
        return props["label"]
    if widget.id in ("clock", "calendar"):
        stamp = QDateTime(QDate(2026, 12, 11), QTime(12, 48, 0))
        return stamp.toString(props["format"])
    return {
        "workspaces": "Desktop", "activeWindow": "Terminal", "tray": "",
        "battery": "82%", "resources": "8%  ·  4.2 GB", "media": "Now playing",
        "volume": "65%", "brightness": "70%", "lyrics": "Your favorite song",
        "todos": str(len([t for t in props.get("initialTasks", "").splitlines() if t.strip()])),
        "notes": "Notes", "focus": f"{props.get('workMinutes', 25)}:00",
        "weather": "18°C" if props.get("location") else "Weather",
        "storage": "42%", "network": "Online", "bluetooth": "On",
        "clipboard": "Clipboard", "session": "",
    }.get(widget.id, widget.id)


def widget_font(project, widget, scale=1.0, default_weight=None):
    props = widget.props
    from ..desktop_styles import DESKTOP_APPEARANCES
    preset = DESKTOP_APPEARANCES.get(getattr(widget,"appearance","global"),{})
    font = QFont(props["fontFamily"] or preset.get("font") or (load_typeface() if project.font=="Sans Serif" else project.font))
    font.setPixelSize(max(3, round((props["fontSize"] or project.fontSize) * scale)))
    weight = {"Regular": QFont.Normal, "Medium": QFont.Medium,
              "Demi-bold": QFont.DemiBold, "Bold": QFont.Bold}.get(props["textStyle"])
    font.setWeight(weight or default_weight or (QFont.DemiBold if widget.id == "clock" else QFont.Medium))
    font.setItalic(props["italic"])
    font.setLetterSpacing(QFont.AbsoluteSpacing, props["letterSpacing"] * scale)
    return font


def bar_petal(item,scale,spin,moving):
    segments=outline("flower")
    extent=max(math.hypot(segment[i]-.5,segment[i+1]-.5) for segment in segments for i in range(1,len(segment),2))
    fit=.485/max(.485,extent) if moving else 1
    side=(min(item.width(),item.height())-4*scale)*fit
    path=QPainterPath()
    cos,sin=math.cos(spin),math.sin(spin)
    for command,*points in segments:
        values=[]
        for x,y in zip(points[::2],points[1::2]):
            x,y=x-.5,y-.5
            values.extend((item.center().x()+side*(x*cos-y*sin),item.center().y()+side*(x*sin+y*cos)))
        if command=="M":
            path.moveTo(*values)
        else:
            path.cubicTo(*values)
    path.closeSubpath()
    return path


def bar_bounds(rect,project):
    spare = rect.width()*(1-project.barWidthPercent/100)
    offset = 0 if project.barAlignment=="left" else spare if project.barAlignment=="right" else spare/2
    return QRectF(rect.x()+offset,rect.y(),rect.width()-spare,rect.height())


def bar_path(box,radii,vertices,depth):
    if not vertices:
        return rounded(box,radii)
    path=QPainterPath()
    d=min(depth,box.width()/3,box.height()/3)
    for i,(x,y,dx,dy) in enumerate(vertices):
        point=box.x()+box.width()*x+d*dx,box.y()+box.height()*y+d*dy
        (path.lineTo if i else path.moveTo)(*point)
    path.closeSubpath()
    return path


def draw_bar(p, rect, project, selection=None, scale=1.0,phase=0,levels=None):
    """Measure once at output size; small canvas fonts must not change layout."""
    if scale!=1 and scale>0:
        p.save()
        p.translate(rect.topLeft())
        p.scale(scale,scale)
        regions,overflow=draw_bar(p,QRectF(0,0,rect.width()/scale,rect.height()/scale),
                                  project,selection,phase=phase,levels=levels)
        p.restore()
        return [(QRectF(rect.x()+box.x()*scale,rect.y()+box.y()*scale,
                        box.width()*scale,box.height()*scale),key) for box,key in regions],overflow
    rect = bar_bounds(rect,project)
    h = rect.height()
    modern=project.barComposition!="Classic"
    design=BAR_COMPOSITIONS[project.barComposition]
    layout=bar_geometry(project)
    pad=min(layout["padding"],math.floor(rect.width()*.12))
    grouped,plate=layout["grouped"],layout["plate"]
    tokens=material_tokens(project)
    group_pad=layout["inset"]
    header=layout["header"]
    def control_height(role):
        return layout["clock" if role=="clock" else "button"]
    def metadata(widget):
        return (modern and not layout["minimal"] and widget.id in ("media","lyrics")
                and widget.props.get("showMetadata",True)
                and control_height(widget.id)>=max(40,(widget.props["fontSize"] or project.fontSize)+24))
    def padding(widget):
        width=widget.props["width"]
        return min(layout["itemPadding"],width//4) if width else layout["itemPadding"]
    def symbol_size(widget):
        return min(widget.props["symbolSize"],control_height(widget.id)-(14 if metadata(widget) else 4),
                   (widget.props["width"] or 1000)-padding(widget)*2)
    role={"Tonal":"surfaceContainer","Surface":"surface","Primary":"primaryContainer","Secondary":"secondaryContainer","Tertiary":"tertiaryContainer"}[project.barMaterialSurface]
    bg = QColor(project.barBackgroundColor or tokens[role])
    bg.setAlphaF(bg.alphaF() * project.opacity / 100)
    border = QColor(project.barBorderColor or tokens["onSurfaceVariant"])
    if not project.barBorderColor:
        border.setAlphaF(0.22)
    radius = layout["corner"]
    bar_motion=bar_moving(project)
    cycle=project.materialAmbientDuration/1000*(1.65 if project.motion=="Calm" else 1)

    def paint(area,path,color,stroke,outline,accent):
        if color:
            p.fillPath(path,color)
        if stroke or accent and project.barAccentEdge!="Off":
            p.save()
            p.setClipPath(path,Qt.IntersectClip)
            if stroke:
                p.strokePath(path,QPen(outline,stroke*2))
            if accent and project.barAccentEdge!="Off":
                y=area.y() if project.barAccentEdge=="Top" else area.bottom()-project.barAccentThickness
                p.fillRect(QRectF(area.x(),y,area.width(),project.barAccentThickness),QColor(tokens["primary"]))
            p.restore()

    def surface(area, rounding,color=bg,zone="plate"):
        path=bar_path(area,[rounding*v for v in rail_profile(project,zone)],
                      edge_path(project.barMaterialShape,zone),layout["depth"])
        paint(area,path,color,project.borderWidth,border,zone=="plate" or not plate)

    if plate:
        surface(rect, radius)
    groups = {}
    for zone in ("left", "center", "right"):
        zone_gap = getattr(project,"bar"+zone.capitalize()+"Spacing")
        gap = (project.spacing if zone_gap<0 else zone_gap)*scale
        items = []
        for widget in project.widgets:
            if not widget.enabled or widget.zone != zone:
                continue
            font = widget_font(project, widget, scale)
            text = sample_text(widget)
            if widget.props["showIcon"] and widget.props["icon"]:
                text = widget.props["icon"] + (" " + text if text else "")
            glyph = widget.props["showIcon"] and not widget.props["icon"]
            metrics = QFontMetricsF(font)
            symbol_width = symbol_size(widget) + (6 if text else 0) if glyph else 0
            width = math.ceil(metrics.horizontalAdvance(text)) + symbol_width
            if widget.id in ("activeWindow", "lyrics", "media"):
                width = widget.props["maxWidth"] if widget.id in ("lyrics", "media") else min(width,widget.props["maxWidth"])
            width=widget.props["width"] or (180 if widget.id=="visualizer" else width+2*padding(widget))
            if widget.id in ("media","lyrics"):
                controls=76 if widget.props.get("showControls",True) else 0
                width=max(controls+32+padding(widget)*2+symbol_width,width)
            if widget.id=="clock" and project.barClockPresentation!="Inline" and control_height("clock")>=36*scale and not widget.props["width"]:
                rich=QFont(font)
                rich.setPixelSize(max(3,font.pixelSize()+round(6*scale)))
                width=max(160 if project.barClockPresentation=="Orbit" else 118,QFontMetricsF(rich).horizontalAdvance(text)+padding(widget)*2+(38 if project.barClockPresentation=="Orbit" else 0))
            flexible=0
            if not widget.props["width"] and widget.id in ("media","lyrics","activeWindow"):
                trailing=76 if widget.id!="activeWindow" and widget.props.get("showControls",True) else 0
                flexible=max(0,math.ceil(width)-symbol_width-padding(widget)*2-trailing-32)
            saving = max(0, math.ceil(width)-max(32,symbol_size(widget)+2*padding(widget))) if compact_label(project,widget) else 0
            items.append((widget, font, text, glyph, math.ceil(width), flexible, saving))
        desired = sum(item[4] for item in items) + max(0, len(items) - 1) * gap
        groups[zone] = (items, desired + (group_pad * 2 if items else 0))
    available=rect.width()-pad*2
    geometry = allocate_zones(available, *(groups[z][1] for z in ("left", "center", "right")), min(project.spacing,available*.06))
    widths = dict(zip(("left", "center", "right"), (geometry.left, geometry.center, geometry.right)))
    hits = []
    overflow = False
    for zone in ("left", "center", "right"):
        zone_gap = getattr(project,"bar"+zone.capitalize()+"Spacing")
        gap = (project.spacing if zone_gap<0 else zone_gap)*scale
        items, desired = groups[zone]
        width = widths[zone]
        inset=min(group_pad,math.floor(width*.16))
        shortage=max(0,desired-2*group_pad-width+2*inset)
        flexible=sum(item[5] for item in items)
        compact=shortage>flexible
        saved=sum(item[6] for item in items) if compact else 0
        shrink=min(1,max(0,shortage-saved)/flexible) if flexible else 0
        widths_by_item=[item[4]-math.ceil(item[5]*shrink)-(item[6] if compact else 0) for item in items]
        total=sum(widths_by_item)+max(0,len(items)-1)*gap
        width=min(width,total+2*group_pad)
        x = rect.left() + pad if zone == "left" else rect.right() - pad - width if zone == "right" else rect.center().x() - width / 2
        clip = QRectF(x, rect.top(), width, h)
        p.save()
        p.setClipRect(clip)
        zone_role=design["roles"][("left","center","right").index(zone)] if grouped else "base"
        zone_bg=QColor(bg if project.barBackgroundColor or zone_role=="base" else tokens[zone_role])
        if not project.barBackgroundColor and zone_role!="base":
            zone_bg.setAlphaF(project.opacity/100)
        zone_ink="#171717" if project.barBackgroundColor and bg.lightnessF()>.5 else "#ffffff" if project.barBackgroundColor else tokens[{"primaryContainer":"onPrimaryContainer","secondaryContainer":"onSecondaryContainer","tertiaryContainer":"onTertiaryContainer"}.get(zone_role,"onSurface")] if zone_role!="base" else tokens[{"Primary":"onPrimaryContainer","Secondary":"onSecondaryContainer","Tertiary":"onTertiaryContainer"}.get(project.barMaterialSurface,"onSurface")]
        if grouped and items:
            frame=QRectF(clip)
            frame.setHeight(min(h,max(control_height(item[0].id) for item in items)+8*scale+header))
            frame.moveCenter(clip.center())
            surface(frame,min(radius,frame.height()/2,group_pad+8 if header else radius),zone_bg,zone)
        if header and items:
            tiny=QFont("Roboto Flex")
            tiny.setPixelSize(max(3,round(9*scale)))
            tiny.setWeight(QFont.DemiBold)
            tiny.setLetterSpacing(QFont.AbsoluteSpacing,scale)
            p.setFont(tiny)
            p.setPen(QColor(zone_ink))
            top=frame.y() if grouped else clip.y()
            p.drawText(QRectF(clip.x()+group_pad+8*scale,top+4*scale,max(0,clip.width()-2*group_pad-16*scale),11*scale),
                       Qt.AlignHCenter if zone=="center" else Qt.AlignLeft,{"left":"WORKSPACE","center":"LOCAL TIME","right":"SYSTEM"}[zone])
        clip.adjust(inset,0,-inset,0)
        overflow |= total > clip.width() + .5
        p.setClipRect(clip,Qt.IntersectClip)
        cursor = clip.left() if zone == "left" else clip.right()-total if zone == "right" else rect.center().x() - total / 2
        for item_index,(widget, font, text, glyph, _, _, saving) in enumerate(items):
            item_width=widths_by_item[item_index]
            item_h=control_height(widget.id)
            item = QRectF(cursor,rect.center().y()-item_h/2+header/2,item_width,item_h)
            if item_index and design.get("dividers") and gap>=4:
                color=QColor(zone_ink)
                color.setAlphaF(.22)
                p.fillRect(QRectF(cursor-math.ceil(gap/2),item.center().y()-7,1,14),color)
            moving=bar_motion and widget.id!="lyrics"
            beat=phase/cycle*math.tau+item_index*.9+("left","center","right").index(zone)*.45
            pose=bar_pose(beat,project.materialAmbientStrength/100 if moving else 0,motion_pattern(project.materialAmbientPattern))
            turning=moving and project.materialAmbientStrength>0
            spin=beat/4 if turning else 0
            p.save()
            p.translate(0,max(-max(0,(h-item_h)/2-scale),pose["y"]*scale))
            p.translate(item.center())
            p.rotate(pose["rotation"])
            p.scale(pose["scale"],pose["scale"])
            p.translate(-item.center())
            painted=item_role(project,widget.id,widget.itemStyle)
            foreground = widget.props["color"] or (tokens[item_ink(painted)] if painted else zone_ink)
            if painted and layout["petals"] and widget.id in ("launcher","controlcenter") and item.width()<=item.height()*1.14:
                path=bar_petal(item,scale,spin,turning)
                p.fillPath(path,QColor(tokens[painted]))
            else:
                r=item_corner(project,widget.id,item.height())
                profile=item_profile(project,widget.id,item_index==0,item_index==len(items)-1)
                path=bar_path(item,[v*r for v in profile],edge_path(project.barMaterialShape),layout["depth"])
                stand_alone=not plate and not grouped
                outline=widget.itemStyle=="Outline"
                paint(item,path,QColor(tokens[painted]) if painted else None,
                      1 if outline else project.borderWidth if stand_alone else 0,
                      QColor(foreground) if outline else border,stand_alone)
                if moving:
                    paint_flow(p,item,path,foreground,pose,"sheen" if layout["minimal"] or not painted else design.get("flow","wave"),bar=True)
            if levels and moving and project.pulseBar and widget.id!="visualizer":
                voice=("Bass","Mids","Treble")[(item_index+("left","center","right").index(zone))%3]
                levels.wash(p,item,path,project.pulseStyle,levels.level(project,widget,voice),foreground,item_index*5)
            if selection == widget.key:
                highlight = QColor(project.colors["accent"])
                highlight.setAlphaF(0.12)
                p.setPen(Qt.NoPen)
                p.setBrush(highlight)
                p.drawPath(path)
            p.restore()
            p.save()
            content_inset=padding(widget)
            side_text=(symbol_size(widget)+6 if glyph else 0)+(76 if widget.props.get("showControls",True) else 0)
            show_metadata=metadata(widget) and item_width-2*content_inset-side_text>=80
            p.setClipRect(item,Qt.IntersectClip)
            if widget.id=="clock" and project.barClockPresentation!="Inline" and item.height()>=36 and item.width()>=content_inset*2+46:
                body=QRectF(item).adjusted(content_inset,0,-content_inset,0)
                if project.barClockPresentation=="Orbit" and body.width()>=min(40,item.height()-8)+50:
                    side=min(40*scale,item.height()-8*scale)
                    orbit=QRectF(body.x(),item.center().y()-side/2,side,side)
                    tint=QColor(foreground)
                    tint.setAlphaF(.18)
                    p.fillPath(bar_petal(orbit,scale,spin,turning),tint)
                    inset=(side-17*scale)/2
                    draw_icon(p,"clock",orbit.adjusted(inset,inset,-inset,-inset),foreground)
                    body.adjust(side+5*scale,0,0,0)
                rich=QFont(font)
                rich.setPixelSize(max(4,font.pixelSize()+round(6*scale)))
                while rich.pixelSize()>9 and (QFontMetricsF(rich).horizontalAdvance(text)>body.width()
                                             or QFontMetricsF(rich).height()>max(19,item.height()*.43)):
                    rich.setPixelSize(rich.pixelSize()-1)
                p.setFont(rich)
                p.setPen(QColor(foreground))
                p.drawText(QRectF(body.x(),item.center().y()-17*scale,body.width(),23*scale),Qt.AlignCenter,text)
                rich.setPixelSize(max(3,round(9*scale)))
                p.setFont(rich)
                p.drawText(QRectF(body.x(),item.center().y()+7*scale,body.width(),12*scale),Qt.AlignCenter,"Fri · 11 Dec")
                hits.append((item.intersected(clip),widget.key))
                p.restore()
                cursor+=item_width+gap
                continue
            left = cursor + content_inset
            if glyph:
                size = symbol_size(widget)
                if compact and saving:
                    left = item.center().x()-size/2
                    text = ""
                symbol = QRectF(left, item.center().y() - size / 2 + (5 if show_metadata else 0), size, size)
                if layout["petals"] and item.height()>=32 and item.width()>item.height()*1.14:
                    side=min(item.height()-(10 if show_metadata else 0),size+14)
                    badge=QRectF(0,0,side,side)
                    badge.moveCenter(symbol.center())
                    tint=QColor(foreground)
                    tint.setAlphaF(.16)
                    p.fillPath(bar_petal(badge,scale,spin,turning),tint)
                if widget.id in ("lyrics","media") and widget.props["showArtwork"]:
                    sample_cover(p,symbol)
                elif widget.id=="usercard" and widget.props["portrait"]:
                    from .faces import paint_portrait
                    if not paint_portrait(p,symbol,widget.props["portrait"]):
                        draw_icon(p, widget.id, symbol, foreground)
                else:
                    draw_icon(p, widget.id, symbol, foreground)
                left += size + (6 * scale if text else 0)
            while font.pixelSize()>8 and QFontMetricsF(font).height()>item.height():
                font.setPixelSize(font.pixelSize()-1)
            p.setFont(font)
            p.setPen(QColor(foreground))
            text_rect = QRectF(left, item.y(), max(0, item.right() - left - content_inset), item.height())
            if show_metadata:
                tiny=QFont("Roboto Flex")
                tiny.setPixelSize(max(3,round(8*scale)))
                p.setFont(tiny)
                head="NOW PLAYING" if widget.id=="media" else "LIVE LYRICS"
                room=max(0,text_rect.width()-(76 if widget.props.get("showControls",True) else 0))
                p.drawText(QRectF(text_rect.x(),item.y()+3,room,11),Qt.AlignLeft,QFontMetricsF(tiny).elidedText(head,Qt.ElideRight,room))
                text_rect.adjust(0,11*scale,0,0)
                p.setFont(font)
            if widget.id=="media" or widget.id=="lyrics" and widget.props["showControls"]:
                text_rect.setWidth(max(0, text_rect.width() - 76 * scale))
                for index, name in enumerate(("previous", "play", "next")):
                    draw_icon(p, name, QRectF(item.right() - content_inset - (71 - index * 26) * scale,
                                              item.center().y() - 7 * scale, 14 * scale, 14 * scale), foreground)
            alignment = {"left": Qt.AlignLeft, "center": Qt.AlignHCenter, "right": Qt.AlignRight}[widget.props["alignment"]]
            p.drawText(text_rect, Qt.AlignVCenter | alignment, QFontMetricsF(font).elidedText(text, Qt.ElideRight, text_rect.width()))
            if widget.id=="media" and show_metadata:
                rail=QRectF(text_rect.x(),item.bottom()-5*scale,text_rect.width(),2*scale)
                tint=QColor(foreground)
                tint.setAlphaF(.18)
                p.fillRect(rail,tint)
                rail.setWidth(rail.width()*.36)
                p.fillRect(rail,QColor(foreground))
            if (modern and not layout["minimal"] and item.height()>=max(34,font.pixelSize()+19)
                    and widget.id in ("volume","battery","brightness","storage","focus") and text_rect.width()>=10
                    and (widget.id=="focus" or text.rstrip("%").replace(".","",1).isdigit() and text.endswith("%"))):
                meter=QRectF(text_rect.x(),item.bottom()-6,text_rect.width(),2)
                pigment=QColor(foreground)
                pigment.setAlphaF(.18)
                p.setPen(Qt.NoPen)
                p.setBrush(pigment)
                p.drawRoundedRect(meter,2*scale,2*scale)
                meter.setWidth(meter.width()*(0 if widget.id=="focus" else max(0,min(1,float(text[:-1])/100))))
                p.setBrush(QColor(foreground))
                p.drawRoundedRect(meter,2*scale,2*scale)
            hits.append((item.intersected(clip), widget.key))
            p.restore()
            cursor += item_width + gap
        p.restore()
    return hits, overflow


def theme_project(theme):
    project = Project()
    for key, value in theme.items():
        if key not in ("label", "description"):
            setattr(project, key, value)
    return project
