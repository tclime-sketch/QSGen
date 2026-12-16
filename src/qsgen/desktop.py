"""Desktop placement rules. The editor always saves reference logical pixels."""
from .model import DESKTOP_SPECS, DesktopWidget
from .shadow import SHADOW, natural_size


def clamp_geometry(project, widget, x, y, width, height, snap=0):
    spec = DESKTOP_SPECS[widget.id]
    if snap:
        x, y = round(x / snap) * snap, round(y / snap) * snap
        # Native cards have one scale. Rounding both dimensions on every
        # move shrinks them repeatedly. Only snap their edges when resizing.
        if widget.id not in SHADOW:
            width, height = round(width / snap) * snap, round(height / snap) * snap
    limit = widget.max_dimension
    max_width = limit if project.desktopAllowOverflow else min(limit, project.desktopWidth)
    max_height = limit if project.desktopAllowOverflow else min(limit, project.desktopHeight)
    width = max(spec["minWidth"], min(round(width), max_width))
    height = max(spec["minHeight"], min(round(height), max_height))
    if widget.id in SHADOW and widget.id!="dssVisualizer":
        w,h=natural_size(widget)
        # Rounding one dimension to the nearest pixel must not shrink a
        # proportional card again every time it is moved.
        if abs(width*h-height*w) > max(w,h)/2:
            ratio=max(.3,min(width/w,height/h))
            width,height=round(w*ratio),round(h*ratio)
    if project.desktopAllowOverflow:
        return max(-8192, min(8192, round(x))), max(-8192, min(8192, round(y))), width, height
    return (
        max(0, min(round(x), project.desktopWidth - width)),
        max(0, min(round(y), project.desktopHeight - height)),
        width, height,
    )


def resize_edges(project, widget, original, dx, dy, edges, snap=0):
    """Keep the opposite edge fixed while resizing from the pointer's origin."""
    x, y, width, height = original
    right, bottom = x + width, y + height
    spec = DESKTOP_SPECS[widget.id]
    limit = widget.max_dimension
    low = -8192 if project.desktopAllowOverflow else 0
    max_right, max_bottom = x + limit, y + limit
    if not project.desktopAllowOverflow:
        max_right = min(max_right, project.desktopWidth)
        max_bottom = min(max_bottom, project.desktopHeight)

    def step(value):
        return round(value/snap)*snap if snap else round(value)

    if "l" in edges:
        x = max(low, right-limit, min(step(x+dx), right-spec["minWidth"], 8192))
    if "r" in edges:
        right = min(max_right, max(x+spec["minWidth"], step(right+dx)))
    if "t" in edges:
        y = max(low, bottom-limit, min(step(y+dy), bottom-spec["minHeight"], 8192))
    if "b" in edges:
        bottom = min(max_bottom, max(y+spec["minHeight"], step(bottom+dy)))
    if widget.id in SHADOW and widget.id!="dssVisualizer":
        w,h=natural_size(widget)
        ratio=(right-x)/w if "l" in edges or "r" in edges else (bottom-y)/h
        if not project.desktopAllowOverflow:
            ratio=min(ratio,(right if "l" in edges else project.desktopWidth-x)/w,
                      (bottom if "t" in edges else project.desktopHeight-y)/h)
        rw,rh=round(w*ratio),round(h*ratio)
        return clamp_geometry(project,widget,right-rw if "l" in edges else x,bottom-rh if "t" in edges else y,rw,rh)
    return x, y, right-x, bottom-y


def style_target(project, role, selected):
    cards = [w for w in project.desktopWidgets if w.id == role]
    return next((w for w in cards if w.key == selected), cards[0] if cards else None)


def visualizer_edge(project, widget):
    """DarkShadowShell's fitEdge: move the strip and keep its thickness."""
    edge = widget.props["edge"]
    width, height = project.desktopWidth, project.desktopHeight
    thickness = max(60, min(700, widget.width, widget.height))
    if edge in ("left", "right"):
        return (0 if edge == "left" else width-thickness), 0, thickness, height
    return 0, (0 if edge == "top" else height-thickness), width, thickness


def place_widget(project, widget_id, x=None, y=None, *, instance=1):
    existing = next((w for w in project.desktopWidgets if w.id == widget_id and w.instance == instance), None)
    if existing is not None:
        existing.enabled = True
        return existing
    widget = DesktopWidget(widget_id, instance=instance)
    if widget_id == "dssVisualizer" and instance == 1 and x is None and y is None:
        x, y, widget.width, widget.height = visualizer_edge(project, widget)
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
    if type(width) is not int or type(height) is not int or not (320 <= width <= 8192 and 320 <= height <= 8192):
        raise ValueError("Reference screen must be 320–8192 logical pixels per dimension")
    if not project.desktopAllowOverflow and any(w.width > width or w.height > height for w in project.desktopWidgets):
        # Cards can shrink, but never below their supported minimum dimensions.
        if any(DESKTOP_SPECS[w.id]["minWidth"] > width or DESKTOP_SPECS[w.id]["minHeight"] > height for w in project.desktopWidgets):
            raise ValueError("This output is smaller than a desktop card's minimum size")
    project.desktopWidth, project.desktopHeight = width, height
    for widget in project.desktopWidgets:
        widget.x, widget.y, widget.width, widget.height = clamp_geometry(
            project, widget, widget.x, widget.y, widget.width, widget.height,
        )
    project.validate()
