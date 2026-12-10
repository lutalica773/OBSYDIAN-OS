pragma Singleton
import QtQuick

// Design tokens. Colors mirror branding/palette.json (a unit test enforces this).
QtObject {
    readonly property color background: "#0C0A16"
    readonly property color surface: "#14111F"
    readonly property color surfaceRaised: "#1D1830"
    readonly property color border: "#2B2445"
    readonly property color text: "#EDEAFB"
    readonly property color textMuted: "#9A94B8"
    readonly property color accent: "#7C5CFF"
    readonly property color accentAlt: "#B49BFF"
    readonly property color warning: "#F5A524"
    readonly property color danger: "#F0506E"
    readonly property color success: "#3DD68C"

    readonly property color glass: Qt.rgba(0.075, 0.063, 0.122, 0.93)
    readonly property color glassBorder: Qt.rgba(0.486, 0.361, 1.0, 0.30)
    readonly property color selection: Qt.rgba(0.40, 0.28, 0.85, 0.85)

    readonly property int radius: 16
    readonly property string fontFamily: "Inter"   // falls back to the system UI font when not installed
    property url iconBase: Qt.resolvedUrl("icons/")
    property url logoSource: Qt.resolvedUrl("../../../../branding/logo/obsydian-logo-1024.png")
    property url wallpaperSource: Qt.resolvedUrl("../../../../build/image/files/usr/share/wallpapers/Obsydian/contents/images/1920x1080.jpg")
}
