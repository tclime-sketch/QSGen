import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import pytest
from test_quickshell_runtime import floating_desktop, run_quickshell

from qsgen.desktop import place_widget, resize_edges
from qsgen.generator import generate
from qsgen.model import DesktopWidget, Project
from qsgen.themes import THEMES, WALLPAPERS


@pytest.mark.parametrize("edges,delta,expected", [
    ("l", (20, 0), (84, 96, 340, 210)), ("r", (20, 0), (64, 96, 380, 210)),
    ("t", (0, 20), (64, 116, 360, 190)), ("b", (0, 20), (64, 96, 360, 230)),
    ("lt", (20, 20), (84, 116, 340, 190)), ("rb", (20, 20), (64, 96, 380, 230)),
    ("rt", (20, 20), (64, 116, 380, 190)), ("lb", (20, 20), (84, 96, 340, 230)),
    ("lt", (999, 999), (184, 156, 240, 150)), ("lt", (-999, -999), (0, 0, 424, 306)),
])
def test_edge_resize_preserves_the_opposite_edge_and_minimums(edges, delta, expected):
    project = Project()
    card = DesktopWidget("clock")
    assert resize_edges(project, card, (64, 96, 360, 210), *delta, edges) == expected


def test_general_customization_roundtrip_and_legacy_defaults():
    project = Project(motion="Off", motionDuration=400, desktopPadding=18, desktopDensity="Compact",
                      desktopGridSize=32, resizeHandleSize=16, desktopHoverAccent=False)
    assert Project.from_json(project.to_json()).to_json() == project.to_json()
    old = json.loads(project.to_json())
    for key in ("motion", "motionDuration", "desktopPadding", "desktopDensity", "desktopGridSize", "resizeHandleSize", "desktopHoverAccent"):
        old.pop(key)
    restored = Project.from_json(json.dumps(old))
    assert restored.motion == "Lively" and restored.desktopPadding == 24 and restored.desktopGridSize == 16
    with pytest.raises(ValueError):
        Project(motion="wild").validate()
    with pytest.raises(ValueError):
        Project(desktopGridSize=0).validate()


def test_new_desktop_lyrics_are_automatic_but_existing_choices_are_preserved():
    assert DesktopWidget("lyrics").props["source"] == "Auto (LRCLIB)"
    assert DesktopWidget("lyrics", props={"source": "Off"}).props["source"] == "Off"
    assert DesktopWidget("lyrics", props={"source": "Local LRC"}).props["source"] == "Local LRC"


def test_wallpaper_theme_provenance_and_new_concepts():
    assert len(WALLPAPERS) == 4
    assert sum(len(entry["themes"]) for entry in WALLPAPERS.values()) == 8
    for entry in WALLPAPERS.values():
        assert entry["page"] == "https://wallhaven.cc/w/" + entry["id"]
        assert all(key in THEMES for key in entry["themes"])
    project = Project(widgets=[])
    for key in ("usercard", "visualizer"):
        place_widget(project, key)
    output = generate(project, preview=True)
    assert "method = raw" in output["cava.conf"]
    assert "WidgetUsercard.qml" in output and "WidgetVisualizer.qml" in output


def test_reduced_motion_and_audio_frame_parsing_are_real_not_random(tmp_path):
    project = Project(widgets=[], motion="Off")
    place_widget(project, "visualizer").props["captureAudio"] = False
    output = floating_desktop(generate(project, preview=True), """
    Timer {
        interval: 800; running: true
        onTriggered: {
            if (Theme.motionEnabled || Theme.motionDuration!==0 || arrival.running)
                throw new Error("Reduced motion left decorative animation running");
            const body=content.item;
            body.acceptFrame(Array(24).fill("50").join(";")+";");
            if (body.levels.length!==24 || body.levels.some(v => v!==0.5)) throw new Error("Cava frame was not parsed");
            body.acceptFrame("bad;data;");
            if (body.levels.some(v => v!==0.5)) throw new Error("Malformed audio frame corrupted levels");
            body.acceptFrame(Array(24).fill("999").join(";"));
            if (body.levels.some(v => v!==1)) throw new Error("Audio gain was not bounded");
            console.log("MOTION_AUDIO_OK");
        }
    }
""")
    assert "MOTION_AUDIO_OK" in run_quickshell(tmp_path, output)


@pytest.mark.parametrize("preview", [False, True])
def test_runtime_has_no_resize_controls_or_resize_functions(tmp_path, preview):
    project = Project(widgets=[], motion="Off")
    place_widget(project, "clock")
    output = generate(project, preview=preview)
    assert "resizeGrip" not in output["DesktopFrame.qml"]
    assert "resize-edge-" not in output["DesktopFrame.qml"]
    assert "SizeFDiagCursor" not in output["DesktopFrame.qml"]
    output = floating_desktop(output, """
    Timer {
        interval: 800; running: true
        onTriggered: {
            if (typeof frame.resizeCard!=="undefined" || typeof frame.resizeFromEdges!=="undefined")
                throw new Error("Runtime resizing remains exposed");
            if (frame.layoutWidth!==frame.initialWidth || frame.layoutHeight!==frame.initialHeight)
                throw new Error("Editor-authored size was not retained");
            console.log("EDITOR_ONLY_RESIZE_OK");
        }
    }
""")
    assert "EDITOR_ONLY_RESIZE_OK" in run_quickshell(tmp_path, output)


@pytest.mark.parametrize("edges", ["l", "r", "t", "b", "lt", "rt", "lb", "rb"])
@pytest.mark.parametrize("widget_id", ["clock", "visualizer"])
def test_editor_edges_resize_with_real_pointer_events(qt_application_lifetime, edges, widget_id):
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest

    from qsgen.ui.desktop import DesktopCanvas

    project = Project(widgets=[], motion="Off")
    card = place_widget(project, widget_id, 160, 160)
    canvas = DesktopCanvas(project)
    canvas.snap = False
    canvas.resize(1280, 800)
    results = []
    canvas.geometryChanged.connect(lambda key, *geometry: results.append(geometry))
    canvas.show()
    qt_application_lifetime.processEvents()
    rect = canvas.regions[0][0]
    point = rect.center()
    if "l" in edges:
        point.setX(rect.left()+1)
    if "r" in edges:
        point.setX(rect.right()-1)
    if "t" in edges:
        point.setY(rect.top()+1)
    if "b" in edges:
        point.setY(rect.bottom()-1)
    start = point.toPoint()
    original = card.x, card.y, card.width, card.height
    try:
        QTest.mouseMove(canvas, start)
        assert canvas.cursor().shape() != Qt.ArrowCursor
        QTest.mousePress(canvas, Qt.LeftButton, pos=start)
        QTest.mouseMove(canvas, start+QPoint(12, 10))
        QTest.mouseRelease(canvas, Qt.LeftButton, pos=start+QPoint(12, 10))
        assert results
        x, y, w, h = results[-1]
        if "l" in edges:
            assert x+w == original[0]+original[2]
        if "t" in edges:
            assert y+h == original[1]+original[3]
        assert (w != original[2]) == any(edge in edges for edge in "lr")
        assert (h != original[3]) == any(edge in edges for edge in "tb")
        results.clear()
        card.locked = True
        QTest.mousePress(canvas, Qt.LeftButton, pos=start)
        QTest.mouseMove(canvas, start+QPoint(12, 10))
        QTest.mouseRelease(canvas, Qt.LeftButton, pos=start+QPoint(12, 10))
        assert not results
    finally:
        canvas.close()


@pytest.fixture
def lyrics_server():
    calls = []
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            query = parse_qs(urlparse(self.path).query)
            calls.append((self.path, time.monotonic(), self.headers.get("X-User-Agent")))
            record = {"trackName": "Song", "artistName": "Artist", "albumName": "Album", "duration": 200,
                      "syncedLyrics": "[00:00.00]First line\n[00:02.00]Second line", "plainLyrics": ""}
            if self.server.mode == "stale" and query.get("track_name") == ["Song"]:
                threading.Event().wait(.8)  # Deliberately late response from the old song.
            if self.server.mode == "stale" and query.get("track_name") == ["Next"]:
                record["syncedLyrics"] = "[00:00.00]New song"
            if self.server.mode == "fallback" and self.path.startswith("/api/get"):
                status, value = 404, {}
            elif self.server.mode == "fallback":
                status, value = 200, [record | {"trackName": "Wrong"}, record]
            elif self.server.mode == "rate" and len(calls) == 1:
                status, value = 429, {}
            else:
                status, value = 200, record | {"trackName": query.get("track_name", ["Song"])[0]}
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            if status == 429:
                self.send_header("Retry-After", "2")
            self.end_headers()
            try:
                self.wfile.write(json.dumps(value).encode())
            except BrokenPipeError:
                pass  # The client correctly aborted a stale request.
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.mode = "normal"
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield server, calls
    server.shutdown()
    server.server_close()
    thread.join()


@pytest.mark.parametrize("mode", ["normal", "fallback", "rate", "stale"])
def test_automatic_lyrics_lookup_cache_sync_off_and_rate_limits(tmp_path, lyrics_server, mode):
    server, calls = lyrics_server
    server.mode = mode
    project = Project(widgets=[], motion="Off")
    place_widget(project, "lyrics")
    output = generate(project, preview=True)
    output["WidgetLyrics.qml"] = output["WidgetLyrics.qml"].replace("https://lrclib.net", f"http://127.0.0.1:{server.server_port}")
    check = """
    QtObject {
        id: fake
        property string trackTitle: "Song"
        property string trackArtist: "Artist"
        property string trackAlbum: "Album"
        property real length: 200
        property real position: 0
        property bool isPlaying: true
    }
    Timer {
        property int stage: 0
        property var lyrics
        interval: 350; running: true; repeat: true
        onTriggered: {
            if (stage===0) {
                lyrics=content.item.children.find(c => c.songKey!==undefined);
                lyrics.player=fake;
            }
            if (MODE==="stale") {
                if (stage===2) fake.trackTitle="Next";
                if (stage===7) {
                    if (lyrics.currentLine!=="New song") throw new Error("Old response replaced the new song");
                    console.log("AUTO_LYRICS_OK"); stop();
                }
            } else if (MODE==="rate") {
                if (stage===9) {
                    if (lyrics.currentLine!=="First line") throw new Error("Rate-limit retry did not recover");
                    console.log("AUTO_LYRICS_OK"); stop();
                }
            } else {
                if (stage===3 && lyrics.currentLine!=="First line") throw new Error("Automatic lyrics did not load");
                if (stage===4) fake.position=2.2;
                if (stage===5) {
                    if (lyrics.currentLine!=="Second line" || lyrics.previousLine!=="First line") throw new Error("Timing/context did not follow playback");
                    lyrics.timingOffset=-1500; lyrics.updateLine();
                    if (lyrics.currentLine!=="First line") throw new Error("Timing offset was ignored");
                    lyrics.source="Off";
                    if (lyrics.lines.length || lyrics.plainLyrics) throw new Error("Off retained stale lyrics");
                }
                if (stage===6) lyrics.source="Auto (LRCLIB)";
                if (stage===8) {
                    if (lyrics.currentLine!=="First line") throw new Error("Cache did not restore lyrics");
                    console.log("AUTO_LYRICS_OK"); stop();
                }
            }
            stage++;
        }
    }
""".replace("MODE", json.dumps(mode))
    # The rate-limit case needs ten 350 ms ticks *after* QML startup. Leave
    # room for loading the scene without changing the stage-9 retry deadline.
    log = run_quickshell(tmp_path, floating_desktop(output, check), timeout=6 if mode=="rate" else 4)
    assert "AUTO_LYRICS_OK" in log, log
    assert len(calls) == (1 if mode == "normal" else 2)
    assert all(call[2].startswith("QSGen/") for call in calls)
    if mode == "rate":
        assert calls[1][1]-calls[0][1] >= 2


def test_lyrics_readers_share_inflight_request_but_not_offsets_or_files(tmp_path, lyrics_server):
    server, calls = lyrics_server
    server.mode = "stale"  # Hold the reply while one subscriber leaves.
    project = Project(widgets=[])
    place_widget(project, "lyrics")
    local = tmp_path / "custom.lrc"
    local.write_text("[00:00.00]Only from disk\n")
    output = generate(project, preview=True)
    output["WidgetLyrics.qml"] = output["WidgetLyrics.qml"].replace("https://lrclib.net", f"http://127.0.0.1:{server.server_port}")
    output["shell.qml"] = """
import QtQuick
import Quickshell
ShellRoot {
    QtObject {
        id: song
        property string trackArtist: "Artist"
        property string trackTitle: "Song"
        property string trackAlbum: "Album"
        property real length: 200
        property real position: 1.5
        property bool isPlaying: false
    }
    WidgetLyrics { id: first; player: song; source: "Auto (LRCLIB)"; barItem: true }
    WidgetLyrics { id: second; player: song; source: "Auto (LRCLIB)"; timingOffset: 1000 }
    WidgetLyrics { id: third; player: song; source: "Auto (LRCLIB)" }
    Timer {
        running: true; interval: 850
        onTriggered: {
            if(!first.ticket || first.ticket!==second.ticket || second.ticket!==third.ticket)
                throw new Error("Readers did not join the lookup");
            third.filePath=LOCAL;
            third.source="Local LRC";
        }
    }
    Timer {
        running: true; interval: 1900
        onTriggered: {
            if(first.currentLine!=="First line" || second.currentLine!=="Second line"
               || third.currentLine!=="Only from disk")throw new Error("Crossed sources or offsets");
            first.source="Off";
            first.source="Auto (LRCLIB)";
        }
    }
    Timer {
        running: true; interval: 2700
        onTriggered: {
            if(first.currentLine!=="First line" || first.ticket || second.ticket || third.ticket)
                throw new Error("Unfinished lookup or cache miss");
            console.log("SHARED_LOOKUP_OK");Qt.quit();
        }
    }
}
""".replace("LOCAL", json.dumps(str(local)))
    log = run_quickshell(tmp_path, output, timeout=5)
    assert "SHARED_LOOKUP_OK" in log and "Error:" not in log, log
    assert len(calls) == 1
