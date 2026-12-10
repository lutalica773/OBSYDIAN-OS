import QtQuick

// Floating dock. `items`: [{ glyph, brand, active, logo }]. The desktop session uses a Plasma icon-only task manager.
GlassPanel {
    id: root
    property var items: []
    height: 66; radius: 20
    width: row.width + 32
    Row {
        id: row; x: 16; anchors.verticalCenter: parent.verticalCenter; spacing: 12
        Repeater { model: root.items
            delegate: Item {
                width: 46; height: 46
                Rectangle { anchors.fill: parent; radius: 12; visible: modelData.logo === true
                    color: Qt.rgba(0.40, 0.28, 0.85, 0.35); border.color: Qt.rgba(0.71, 0.61, 1, 0.6) }
                Image { anchors.fill: parent; anchors.margins: 4; visible: modelData.logo === true; source: Theme.logoSource; smooth: true; sourceSize: Qt.size(96, 96) }
                AppTile { anchors.fill: parent; visible: modelData.logo !== true; glyph: modelData.glyph || ""; brand: modelData.brand === true }
                Rectangle { visible: modelData.active === true; width: 5; height: 5; radius: 2.5; color: Theme.accentAlt
                    anchors { horizontalCenter: parent.horizontalCenter; top: parent.bottom; topMargin: 2 } }
            } }
    }
}
