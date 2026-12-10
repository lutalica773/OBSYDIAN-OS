import QtQuick

Image {
    property string name
    width: 24; height: 24
    sourceSize: Qt.size(width * 2, height * 2)
    source: name ? Theme.iconBase + name + ".svg" : ""
    smooth: true
    fillMode: Image.PreserveAspectFit
}
