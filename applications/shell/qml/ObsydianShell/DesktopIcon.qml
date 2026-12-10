import QtQuick

Column {
    property string glyph
    property string label
    spacing: 6; width: 110
    AppTile { anchors.horizontalCenter: parent.horizontalCenter; width: 56; height: 56; glyph: parent.glyph; brand: false }
    Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; text: parent.label
        color: "white"; font.pixelSize: 14; font.family: Theme.fontFamily; style: Text.Outline; styleColor: Qt.rgba(0, 0, 0, 0.7) }
}
