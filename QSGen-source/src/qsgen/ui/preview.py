"""The same proportions, symbols and allocation rules used by exported bars."""
from __future__ import annotations

import math

from PySide6.QtCore import QDate, QDateTime, QRectF, Qt, QTime
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QLinearGradient, QPainterPath, QPen

from ..model import Project
from ..visuals import allocate_zones
from .icons import draw_icon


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
    font = QFont(props["fontFamily"] or project.font)
    font.setPixelSize(max(3, round((props["fontSize"] or project.fontSize) * scale)))
    weight = {"Regular": QFont.Normal, "Medium": QFont.Medium,
              "Demi-bold": QFont.DemiBold, "Bold": QFont.Bold}.get(props["textStyle"])
    font.setWeight(weight or default_weight or (QFont.DemiBold if widget.id == "clock" else QFont.Medium))
    font.setItalic(props["italic"])
    font.setLetterSpacing(QFont.AbsoluteSpacing, props["letterSpacing"] * scale)
    return font


def draw_bar(p, rect, project, selection=None, scale=1.0):
    """Return hit regions and overflow; painter coordinates remain in logical pixels."""
    h = rect.height()
    pad, gap = project.padding * scale, project.spacing * scale
    capsule = project.widgetPadding * scale
    grouped = project.barStyle == "islands"
    pills = project.barStyle == "pills"
    group_pad = capsule if grouped else 0
    bg = QColor(project.colors["background"])
    bg.setAlphaF(bg.alphaF() * project.opacity / 100)
    outline = QColor(project.colors["muted"])
    outline.setAlphaF(0.22)
    pen = QPen(outline, max(0.7, project.borderWidth * scale)) if project.borderWidth else Qt.NoPen
    radius = min(project.radius * scale, h / 2)

    def surface(area, rounding):
        p.setPen(pen)
        p.setBrush(bg)
        p.drawRoundedRect(area, rounding, rounding)

    if not grouped and not pills:
        surface(rect, radius)
    groups = {}
    for zone in ("left", "center", "right"):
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
            symbol_width = widget.props["symbolSize"] * scale + (6 * scale if text else 0) if glyph else 0
            width = (widget.props["width"] * scale or math.ceil(metrics.horizontalAdvance(text)) + 1 + symbol_width)
            if widget.id in ("activeWindow", "lyrics", "media"):
                width = widget.props["width"] * scale or (widget.props["maxWidth"] * scale if widget.id in ("lyrics", "media") else min(width, widget.props["maxWidth"] * scale))
            width = max(width, 16 * scale)
            if pills:
                width += capsule * 2
            items.append((widget, font, text, glyph, width))
        desired = sum(item[4] for item in items) + max(0, len(items) - 1) * gap
        groups[zone] = (items, desired + (group_pad * 2 if items else 0))
    geometry = allocate_zones(rect.width() - pad * 2, *(groups[z][1] for z in ("left", "center", "right")), gap)
    widths = dict(zip(("left", "center", "right"), (geometry.left, geometry.center, geometry.right)))
    hits = []
    overflow = False
    for zone in ("left", "center", "right"):
        items, desired = groups[zone]
        width = widths[zone]
        x = rect.left() + pad if zone == "left" else rect.right() - pad - width if zone == "right" else rect.center().x() - width / 2
        clip = QRectF(x, rect.top(), width, h)
        overflow |= desired > width + 0.5
        p.save()
        p.setClipRect(clip)
        if grouped and items:
            surface(clip, radius)
        total = desired - (group_pad * 2 if items else 0)
        cursor = x + group_pad if zone == "left" else x + width - group_pad - total if zone == "right" else rect.center().x() - total / 2
        for widget, font, text, glyph, item_width in items:
            item = QRectF(cursor, rect.top() + 4 * scale, item_width, h - 8 * scale)
            if pills:
                surface(item, item.height() / 2)
            if selection == widget.id:
                highlight = QColor(project.colors["accent"])
                highlight.setAlphaF(0.12)
                p.setPen(Qt.NoPen)
                p.setBrush(highlight)
                p.drawRoundedRect(item.adjusted(-3, 0, 3, 0), 5, 5)
            foreground = widget.props["color"] or project.colors["foreground"]
            left = cursor + (capsule if pills else 0)
            if glyph:
                size = widget.props["symbolSize"] * scale
                symbol = QRectF(left, rect.center().y() - size / 2, size, size)
                draw_icon(p, widget.id, symbol, foreground)
                left += size + (6 * scale if text else 0)
            p.setFont(font)
            p.setPen(QColor(foreground))
            text_rect = QRectF(left, item.y(), max(0, item.right() - left - (capsule if pills else 0)), item.height())
            if widget.id == "media":
                text_rect.setWidth(max(0, text_rect.width() - 76 * scale))
                for index, name in enumerate(("previous", "play", "next")):
                    draw_icon(p, name, QRectF(item.right() - (capsule if pills else 0) - (66 - index * 24) * scale,
                                             rect.center().y() - 7 * scale, 14 * scale, 14 * scale), foreground)
            alignment = {"left": Qt.AlignLeft, "center": Qt.AlignHCenter, "right": Qt.AlignRight}[widget.props["alignment"]]
            p.drawText(text_rect, Qt.AlignVCenter | alignment, QFontMetricsF(font).elidedText(text, Qt.ElideRight, text_rect.width()))
            hits.append((item.intersected(clip), widget.id))
            cursor += item_width + gap
        p.restore()
    return hits, overflow


def theme_project(theme):
    project = Project()
    for key, value in theme.items():
        if key not in ("label", "description"):
            setattr(project, key, value)
    return project
