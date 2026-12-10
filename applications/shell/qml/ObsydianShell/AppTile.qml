import QtQuick

// Rounded square app icon: violet gradient for OBSYDIAN apps, neutral for third-party apps.
Rectangle {
    id: tile
    property string glyph
    property bool brand: true
    width: 40; height: 40; radius: width * 0.26
    border.width: 1
    border.color: brand ? Qt.rgba(0.71, 0.61, 1, 0.55) : Qt.rgba(1, 1, 1, 0.12)
    gradient: Gradient {
        GradientStop { position: 0; color: tile.brand ? "#6F4CF0" : "#2A2540" }
        GradientStop { position: 1; color: tile.brand ? "#2E1C7A" : "#17132A" }
    }
    Glyph { anchors.centerIn: parent; name: tile.glyph; width: tile.width * 0.56; height: width }
}
