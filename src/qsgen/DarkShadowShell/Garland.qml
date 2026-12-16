import QtQuick

// Christmas lights along an edge (shown only in the Christmas look: Look.xmas). A wire that sags between the bulbs and
// bulbs that twinkle in turn. No endless animation: one slow timer (every 700 ms) moves the twinkle, and none while a
// window covers the desktop or in Lite mode.
Item {
    id: g
    property real spacing: 26
    property real sag: 5
    property real bulb: 7
    property bool flip: false          // lights hanging up from the bottom edge
    visible: Look.xmas
    height: sag + bulb * 2 + 4
    property int phase: 0
    readonly property var cols: ["#e0464f", "#f6c85f", "#4fbf7f", "#6db8f2"]
    Timer { interval: 700; repeat: true; running: g.visible && !Look.lite && !Look.covered; onTriggered: g.phase = (g.phase + 1) % 4 }

    Canvas {
        anchors.fill: parent
        visible: g.visible
        onWidthChanged: requestPaint()
        onPaint: {
            const c = getContext("2d"); c.reset()
            c.strokeStyle = "rgba(20,40,28,0.9)"; c.lineWidth = 1.5
            c.beginPath()
            const n = Math.max(1, Math.round(width / g.spacing))
            const w = width / n
            c.moveTo(0, g.flip ? height : 0)
            for (let i = 0; i < n; i++) {
                const y0 = g.flip ? height : 0, y1 = g.flip ? height - g.sag * 2 : g.sag * 2
                c.quadraticCurveTo(i * w + w / 2, y1, (i + 1) * w, y0)
            }
            c.stroke()
        }
    }
    Repeater {
        model: Math.max(1, Math.round(g.width / g.spacing))
        Rectangle {
            readonly property real w: g.width / Math.max(1, Math.round(g.width / g.spacing))
            width: g.bulb; height: g.bulb * 1.3; radius: width / 2
            x: index * w + w / 2 - width / 2
            y: g.flip ? g.height - g.sag - height : g.sag
            color: g.cols[index % 4]
            opacity: ((index + g.phase) % 4 === 0) ? 1 : 0.55
            Behavior on opacity { NumberAnimation { duration: 350 } }
        }
    }
}
