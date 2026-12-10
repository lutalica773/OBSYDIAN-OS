import QtQuick

// Composition of the shell components at the design-reference size (docs/design/reference-mockup.png).
// Demo data only: the real session shows installed applications. Used for design review and screenshots.
Item {
    id: root
    width: 1672; height: 941
    property bool aiConnected: false
    property bool showLauncher: true
    property bool showAi: true
    property string clockText: "25. 04. 2025   20:45"
    property alias launcher: launcher
    property alias ai: ai

    Component.onCompleted: {
        if (typeof pyTranslator !== "undefined" && pyTranslator !== null)
            Loc.translator = function (s) { return pyTranslator.tr(s) }
    }

    Image { anchors.fill: parent; source: Theme.wallpaperSource; fillMode: Image.PreserveAspectCrop; smooth: true }
    TopBar { width: parent.width; clockText: root.clockText }

    DesktopIcon { x: 16; y: 56; glyph: "monitor"; label: Loc.t("My Computer") }
    DesktopIcon { x: 16; y: 156; glyph: "trash"; label: Loc.t("Trash") }
    DesktopIcon { x: 16; y: 256; glyph: "folder"; label: Loc.t("Home Folder") }

    Launcher {
        id: launcher
        visible: root.showLauncher
        x: 20; y: 350
        apps: [
            { id: "cc", name: "OBSYDIAN Control Center", subtitle: "System and settings", glyph: "gear", brand: true, favorite: true, categories: ["Settings", "System Tools"] },
            { id: "ai", name: "OBSYDI AI", subtitle: "Smart assistant", glyph: "spark", brand: true, favorite: true, categories: ["System Tools"] },
            { id: "gh", name: "OBSYDIAN Game Hub", subtitle: "Games and platforms", glyph: "gamepad", brand: true, favorite: true, categories: ["Games"] },
            { id: "st", name: "OBSYDIAN Store", subtitle: "Applications", glyph: "bag", brand: true, favorite: true, categories: ["System Tools"] },
            { id: "pe", name: "OBSYDIAN Performance Engine", subtitle: "Optimization and monitoring", glyph: "pulse", brand: true, favorite: true, categories: ["System Tools"] },
            { id: "steam", name: "Steam", subtitle: "Games", glyph: "gamepad", brand: false, favorite: true, categories: ["Games"] },
            { id: "ff", name: "Firefox", subtitle: "Web browser", glyph: "globe", brand: false, favorite: true, categories: ["Internet"] },
            { id: "dolphin", name: "Dolphin", subtitle: "File manager", glyph: "folder", brand: false, favorite: true, categories: ["File Management"] },
            { id: "konsole", name: "Konsole", subtitle: "Terminal", glyph: "terminal", brand: false, favorite: true, categories: ["System Tools", "Development"] }
        ]
    }
    AiSidebar { id: ai; visible: root.showAi; x: parent.width - width - 20; y: 87; connected: root.aiConnected }
    Dock {
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 8 }
        items: [{ logo: true, active: true }, { glyph: "folder" }, { glyph: "globe" }, { glyph: "gamepad" },
                { glyph: "gamepad", brand: true }, { glyph: "record" }, { glyph: "gear", brand: true }, { glyph: "terminal" }, { glyph: "bag", brand: true }]
    }
}
