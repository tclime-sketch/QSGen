"""Desktop placement rules. The editor always saves reference logical pixels."""
from .model import DESKTOP, DesktopWidget


def clamp_geometry(project, widget, x, y, width, height, snap=0):
    spec = DESKTOP[widget.id]
    if snap:
        x, y = round(x / snap) * snap, round(y / snap) * snap
        width, height = round(width / snap) * snap, round(height / snap) * snap
    width = max(spec["minWidth"], min(round(width), project.desktopWidth))
    height = max(spec["minHeight"], min(round(height), project.desktopHeight))
    return (
        max(0, min(round(x), project.desktopWidth - width)),
        max(0, min(round(y), project.desktopHeight - height)),
        width, height,
    )


def place_widget(project, widget_id, x=None, y=None):
    existing = next((w for w in project.desktopWidgets if w.id == widget_id), None)
    if existing is not None:
        existing.enabled = True
        return existing
    widget = DesktopWidget(widget_id)
    if x is None or y is None:
        start = project.height + project.margin + 24 if project.position == "top" else 24
        occupied = [w for w in project.desktopWidgets if w.enabled]
        found = False
        for row in range(start, project.desktopHeight - widget.height + 1, 32):
            for column in range(24, project.desktopWidth - widget.width + 1, 32):
                if all(column + widget.width + 16 <= w.x or w.x + w.width + 16 <= column
                       or row + widget.height + 16 <= w.y or w.y + w.height + 16 <= row for w in occupied):
                    x, y, found = column, row, True
                    break
            if found:
                break
        if not found:
            x, y = 24 + len(occupied) * 24, start + len(occupied) * 24
    widget.x, widget.y, widget.width, widget.height = clamp_geometry(project, widget, x, y, widget.width, widget.height)
    project.desktopWidgets.append(widget)
    return widget


def resize_desktop(project, width, height):
    if type(width) is not int or type(height) is not int or not (800 <= width <= 8192 and 600 <= height <= 8192):
        raise ValueError("Reference screen must be 800–8192 × 600–8192 logical pixels")
    project.desktopWidth, project.desktopHeight = width, height
    for widget in project.desktopWidgets:
        widget.x, widget.y, widget.width, widget.height = clamp_geometry(
            project, widget, widget.x, widget.y, widget.width, widget.height,
        )
    project.validate()
