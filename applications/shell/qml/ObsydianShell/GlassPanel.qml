import QtQuick

// Dark translucent rounded panel with a violet hairline border. (Real blur-behind comes from KWin in the desktop session.)
Rectangle {
    radius: Theme.radius
    color: Theme.glass
    border.color: Theme.glassBorder
    border.width: 1
    gradient: Gradient {
        GradientStop { position: 0.0; color: Qt.rgba(0.11, 0.09, 0.19, 0.94) }
        GradientStop { position: 1.0; color: Qt.rgba(0.06, 0.05, 0.11, 0.95) }
    }
}
