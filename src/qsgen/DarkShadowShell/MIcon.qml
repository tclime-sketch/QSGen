import QtQuick

// An icon: Material Symbols name ("speed", "memory", ...) or a Nerd Font glyph as fallback.
// filled is kept for the callers but not used: Qt's FILL axis on Material Symbols mixes up glyphs (info drew a
// globe, play_arrow a broken arrow), so every icon is drawn as the font draws it by default.
Text {
    id: mi
    property string name: ""
    property string glyph: ""
    property real size: 20
    property bool filled: false
    // the Christmas look swaps some icons for festive ones of the same job
    readonly property var xm: ({ "apps": "park", "notifications": "celebration", "notifications_active": "celebration",
                                 "content_paste": "redeem", "content_paste_go": "redeem", "home": "cottage", "star": "star",
                                 "wb_sunny": "ac_unit", "light_mode": "ac_unit", "cloud": "snowing", "partly_cloudy_day": "snowing",
                                 "bookmark": "card_giftcard", "favorite": "favorite", "local_fire_department": "local_fire_department",
                                 "dark_mode": "bedtime", "history": "schedule" })
    text: DashFont.symbols ? (Look.xmas && xm[name] ? xm[name] : name) : glyph
    font.family: DashFont.symbols ? "Material Symbols Rounded" : DashFont.nerd
    font.pixelSize: DashFont.symbols ? size * 1.12 : size * 0.92
    color: "#F6F5F4"
    verticalAlignment: Text.AlignVCenter
    horizontalAlignment: Text.AlignHCenter
}
