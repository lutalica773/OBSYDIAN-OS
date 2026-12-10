import QtQuick

// Slim top bar: identity, (global) menu, status tray and clock. In the desktop session this is the Plasma top panel;
// this component is the visual specification and preview of it.
Rectangle {
    id: root
    height: 36
    color: Qt.rgba(0.04, 0.03, 0.08, 0.90)
    property string clockText: ""
    property var menus: ["File", "Edit", "View", "Go", "Tools", "Settings", "Help"]
    Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Qt.rgba(0.486, 0.361, 1, 0.22) }
    Image { id: logo; x: 14; anchors.verticalCenter: parent.verticalCenter; width: 24; height: 24; source: Theme.logoSource; smooth: true; sourceSize: Qt.size(48, 48) }
    Text { x: 46; anchors.verticalCenter: parent.verticalCenter; text: "OBSYDIAN OS"; color: Theme.text; font.pixelSize: 15
        font.weight: Font.DemiBold; font.letterSpacing: 0.4; font.family: Theme.fontFamily }
    Row {
        x: 176; anchors.verticalCenter: parent.verticalCenter; spacing: 26
        Repeater { model: root.menus
            delegate: Text { text: Loc.t(modelData); color: Theme.text; font.pixelSize: 14; font.family: Theme.fontFamily } }
    }
    Row {
        anchors { right: parent.right; rightMargin: 16; verticalCenter: parent.verticalCenter }
        spacing: 14
        Repeater { model: ["shield", "wifi", "volume", "battery"]
            delegate: Glyph { name: modelData; width: 18; height: 18; anchors.verticalCenter: parent.verticalCenter } }
        Text { text: root.clockText; color: Theme.text; font.pixelSize: 14; font.family: Theme.fontFamily; anchors.verticalCenter: parent.verticalCenter }
    }
}
