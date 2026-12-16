"""QSGen's compact, music-first set inspired by DarkShadowShell 7.23.

These are native QSGen artboards. The same geometry drives the editor,
style comparison and exported faces, including their interaction bounds.
"""
from .face_nodes import N, P, S, T, action, box, content, label, meter, symbol, tile
from .media_faces import transport

NAMES = {
    "clock": "split time", "calendar": "month", "media": "record player",
    "lyrics": "karaoke", "focus": "sessions", "resources": "system history",
    "notes": "notebook", "todos": "checklist", "usercard": "profile",
    "weather": "forecast", "battery": "charge", "storage": "disk",
    "visualizer": "equalizer",
}
READOUTS = {
    "clock": (0, 0, 100, 73), "focus": (2, 5, 58, 95), "resources": (0, 0, 50, 74),
    "storage": (30, 15, 70, 85), "battery": (46, 8, 96, 92),
    "weather": (32, 4, 98, 51), "usercard": (42, 6, 96, 70),
}


def artboard(role):
    base = tile(38, (0, 0, 100, 100), "surfaceContainer")
    if role == "visualizer":
        return []
    if role == "clock":
        return [
            tile(34, READOUTS[role], N, group="time"),
            label("$time", box(6, 5, 94, 68), 122, weight=820, group="time", rolling=True),
            tile(55, (2, 73, 37, 100), P), tile(55, (37, 73, 98, 100), S),
            label("$weekday", box(6, 77, 33, 95), 20, weight=700),
            label("$date", box(41, 77, 94, 95), 19),
        ]
    if role == "calendar":
        return [
            base, tile(32, (3, 3, 97, 23), P),
            label("$month", box(9, 6, 62, 20), 26, "left", 750),
            action("previousMonth", box(64, 7, 77, 18), "‹", "tonal"),
            action("nextMonth", box(78, 7, 91, 18), "›", "tonal"),
            content("calendar", box(7, 25, 93, 79), "quiet"),
            label("$selectedDate", box(9, 82, 62, 94), 17, "left"),
            action("today", box(65, 82, 92, 94), "Today"),
        ]
    if role in ("notes", "todos"):
        note = role == "notes"
        top = [
            base, tile("flower", (4, 3, 22, 21), T), symbol(role, box(9, 8, 17, 16)),
            label("Note" if note else "$taskSummary", box(24, 5, 65, 19), 26, "left", 730),
        ]
        if note:
            return top + [
                action("save", box(68, 6, 92, 18)),
                content("notes", box(8, 24, 92, 80), "plain"),
                tile(48, (4, 82, 96, 97), S),
                label("$wordCount", box(10, 85, 40, 94), 13, "left"),
                label("$noteStatus", box(42, 85, 90, 94), 13, "right"),
            ]
        return top + [
            tile(45, (65, 5, 95, 19), P), label("$tasksLeft", box(69, 8, 91, 16), 15),
            meter("line", "taskProgress", box(8, 22, 92, 24)),
            content("tasks", box(7, 28, 93, 93), "quiet"),
        ]
    if role == "media":
        return [
            base, tile("scallop", (2, 3, 42, 65), P, circle=True),
            content("mediaArt", box(7, 10, 37, 58), disc=True),
            label("$track", box(45, 10, 93, 34), 25, "left", 750),
            label("$artist", box(45, 35, 93, 47), 15, "left"),
            content("seek", box(43, 48, 95, 65), wavy=True),
            label("$mediaPosition", box(6, 70, 23, 89), 16),
            *transport((24, 68, 76, 91)),
            label("$mediaDuration", box(77, 70, 94, 89), 16),
        ]
    if role == "lyrics":
        return [
            base, content("lyricArt", box(6, 7, 20, 32)),
            label("$track", box(23, 7, 63, 21), 19, "left", 720),
            label("$artist", box(23, 21, 63, 32), 14, "left"),
            *transport((65, 10, 94, 29)),
            content("lyrics", box(7, 33, 93, 82), "nocturne", reading="current", size=38, weight=720),
            content("seek", box(7, 82, 93, 96), wavy=True),
        ]
    if role == "focus":
        return [
            base, meter("arc", "fraction", box(*READOUTS[role]), scallops=12),
            label("$timer", box(10, 34, 50, 58), 43, weight=760),
            label("$session", box(15, 59, 45, 68), 15),
            action("toggle", box(59, 13, 91, 35), "Start"),
            action("reset", box(59, 38, 74, 58), "↺", "tonal"),
            action("skip", box(76, 38, 91, 58), "›", "tonal"),
            action("shorter", box(59, 65, 74, 85), "−", "tonal"),
            action("longer", box(76, 65, 91, 85), "+", "tonal"),
        ]
    if role == "weather":
        layers = [
            base, tile("sun", (4, 4, 35, 52), T), symbol("weather", box(12, 16, 27, 40), conditions=True),
            label("$temperature", box(36, 7, 94, 37), 49, weight=790),
            label("$location", box(36, 37, 94, 51), 16),
            label("$weatherDetail", box(6, 51, 94, 65), 14),
        ]
        for i in range(3):
            x = 4 + 31*i
            layers.extend([tile(18, (x, 67, x+30, 96), (P, S, S)[i]),
                           label(f"$forecast{i}", box(x+3, 70, x+27, 92), 15)])
        return layers
    if role == "resources":
        layers = []
        for i, (metric, value, tone) in enumerate((("cpu", "$cpu", P), ("ram", "$ramValue", T))):
            x = 50*i
            layers.extend([tile(34, (x, 0, x+50, 74), tone, group=metric),
                           label(metric.upper(), box(x+7, 8, x+43, 19), 15, weight=670),
                           label(value, box(x+4, 20, x+46, 45), 47, weight=750, group=metric),
                           meter("history", metric, box(x+8, 48, x+42, 64), memory=bool(i))])
        return layers + [tile(56, (0, 74, 100, 100), N),
                         label("$network", box(7, 78, 49, 95), 17),
                         label("$upload", box(51, 78, 93, 95), 17)]
    if role == "battery":
        return [
            base, meter("arc", "fraction", box(4, 8, 49, 92), scallops=10),
            symbol("battery", box(18, 37, 35, 63), charging=True),
            label("$value", box(49, 14, 93, 50), 58, weight=760),
            label("$powerState", box(49, 52, 93, 67), 18),
            label("$batteryTime", box(49, 69, 93, 84), 14),
        ]
    if role == "storage":
        return [
            tile(80, (0, 7, 100, 93), N),
            meter("arc", "fraction", box(*READOUTS[role]), scallops=9),
            label("$value", box(36, 38, 64, 62), 30, weight=720),
            label("Used", box(5, 28, 30, 45), 15), label("$usedBytes", box(5, 45, 30, 70), 24, weight=730),
            label("Free", box(70, 28, 95, 45), 15), label("$freeBytes", box(70, 45, 95, 70), 24, weight=730),
        ]
    if role == "usercard":
        return [
            base, tile("bloom", (2, 6, 44, 80), P, circle=True),
            content("portrait", box(10, 20, 36, 66)),
            label("$greeting", box(45, 15, 93, 32), 17),
            label("$name", box(45, 32, 93, 62), 36, weight=770),
            tile(48, (5, 72, 95, 96), S),
            label("$profileDetail", box(10, 75, 90, 93), 15),
        ]
    raise ValueError(role)
