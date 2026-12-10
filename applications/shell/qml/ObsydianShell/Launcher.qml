import QtQuick

// OBSYDIAN application launcher. `apps` is supplied by the host (the desktop session lists installed applications;
// the preview supplies demo data). Entries must only be shown for applications that are actually installed.
GlassPanel {
    id: root
    width: 540; height: 516

    // [{ id, name, subtitle, glyph, brand, favorite, categories: [..] }]
    property var apps: []
    property string currentCategory: "Favorites"
    property string searchText: ""
    readonly property var categories: [
        { key: "Favorites", glyph: "star" }, { key: "All Applications", glyph: "grid" },
        { key: "Games", glyph: "gamepad" }, { key: "Multimedia", glyph: "media" },
        { key: "System Tools", glyph: "wrench" }, { key: "Settings", glyph: "gear" },
        { key: "Development", glyph: "code" }, { key: "Internet", glyph: "globe" },
        { key: "File Management", glyph: "folder" }, { key: "Help", glyph: "help" }
    ]
    signal launch(string appId)
    signal sessionAction(string action)      // "lock" | "logout" | "shutdown"
    signal dismissed()

    function filtered() {
        var q = searchText.trim().toLowerCase()
        return apps.filter(function (a) {
            if (q.length > 0)
                return a.name.toLowerCase().indexOf(q) >= 0 || (a.subtitle || "").toLowerCase().indexOf(q) >= 0
            if (currentCategory === "All Applications") return true
            if (currentCategory === "Favorites") return a.favorite === true
            return (a.categories || []).indexOf(currentCategory) >= 0
        })
    }
    readonly property var shown: filtered()

    Keys.onEscapePressed: root.dismissed()

    // ---- left column: identity + categories
    Item {
        id: leftCol
        x: 12; y: 12; width: 216; height: parent.height - 12 - 66
        Image { id: logo; x: 6; y: 6; width: 48; height: 48; source: Theme.logoSource; smooth: true; sourceSize: Qt.size(96, 96) }
        Text {
            x: 66; anchors.verticalCenter: logo.verticalCenter
            text: "OBSYDIAN OS"; color: Theme.text; font.pixelSize: 19; font.weight: Font.DemiBold; font.letterSpacing: 0.5
            font.family: Theme.fontFamily
        }
        Column {
            x: 0; y: 70; width: parent.width; spacing: 2
            Repeater {
                model: root.categories
                delegate: Rectangle {
                    width: leftCol.width; height: 34; radius: 9
                    readonly property bool selected: modelData.key === root.currentCategory
                    color: selected ? Theme.selection : (hover.containsMouse ? Qt.rgba(1, 1, 1, 0.06) : "transparent")
                    Glyph { x: 14; anchors.verticalCenter: parent.verticalCenter; name: modelData.glyph; width: 20; height: 20 }
                    Text {
                        x: 50; anchors.verticalCenter: parent.verticalCenter
                        text: Loc.t(modelData.key); color: Theme.text; font.pixelSize: 15; font.family: Theme.fontFamily
                    }
                    MouseArea { id: hover; anchors.fill: parent; hoverEnabled: true
                        onClicked: { root.currentCategory = modelData.key; root.searchText = ""; search.text = "" } }
                }
            }
        }
    }
    Rectangle { x: 236; y: 22; width: 1; height: parent.height - 22 - 74; color: Qt.rgba(1, 1, 1, 0.08) }

    // ---- right column: search + application list
    Rectangle {
        id: searchBox
        x: 252; y: 24; width: parent.width - 252 - 14; height: 40; radius: 10
        color: "#1A1530"; border.color: Qt.rgba(0.71, 0.61, 1, 0.28); border.width: 1
        TextInput {
            id: search
            anchors { left: parent.left; leftMargin: 12; right: icon.left; rightMargin: 8; verticalCenter: parent.verticalCenter }
            color: Theme.text; font.pixelSize: 15; font.family: Theme.fontFamily; clip: true
            onTextChanged: root.searchText = text
            Keys.onEscapePressed: root.dismissed()
            Text { visible: search.text.length === 0; anchors.verticalCenter: parent.verticalCenter
                text: Loc.t("Search..."); color: Theme.textMuted; font: search.font }
        }
        Glyph { id: icon; anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter }
        name: "search"; width: 20; height: 20 }
    }
    ListView {
        id: list
        x: 252; y: 72; width: parent.width - 252 - 10; height: parent.height - 72 - 70
        clip: true; spacing: 1; model: root.shown
        delegate: Rectangle {
            width: list.width; height: 40; radius: 9
            color: rowHover.containsMouse ? Qt.rgba(1, 1, 1, 0.06) : "transparent"
            AppTile { x: 4; anchors.verticalCenter: parent.verticalCenter; width: 34; height: 34; glyph: modelData.glyph; brand: modelData.brand === true }
            Column {
                x: 46; anchors.verticalCenter: parent.verticalCenter; spacing: 0
                Text { width: list.width - 56; elide: Text.ElideRight; text: modelData.name; color: Theme.text; font.pixelSize: 14; font.weight: Font.Medium; font.family: Theme.fontFamily }
                Text { width: list.width - 56; elide: Text.ElideRight; text: Loc.t(modelData.subtitle); color: Theme.textMuted; font.pixelSize: 12; font.family: Theme.fontFamily }
            }
            MouseArea { id: rowHover; anchors.fill: parent; hoverEnabled: true; onClicked: root.launch(modelData.id) }
        }
        Text { visible: list.count === 0; anchors.centerIn: parent; text: "—"; color: Theme.textMuted; font.pixelSize: 20 }
    }

    // ---- session buttons
    Rectangle { x: 12; y: parent.height - 62; width: parent.width - 24; height: 1; color: Qt.rgba(1, 1, 1, 0.08) }
    Row {
        y: parent.height - 56; anchors.horizontalCenter: parent.horizontalCenter; spacing: 28
        Repeater {
            model: [{ a: "lock", g: "lock", k: "Lock" }, { a: "logout", g: "logout", k: "Log Out" }, { a: "shutdown", g: "power", k: "Shut Down" }]
            delegate: Rectangle {
                width: 134; height: 44; radius: 9; color: sh.containsMouse ? Qt.rgba(1, 1, 1, 0.07) : "transparent"
                Row { anchors.centerIn: parent; spacing: 10
                    Glyph { name: modelData.g; width: 20; height: 20; anchors.verticalCenter: parent.verticalCenter }
                    Text { text: Loc.t(modelData.k); color: Theme.text; font.pixelSize: 15; font.family: Theme.fontFamily; anchors.verticalCenter: parent.verticalCenter }
                }
                MouseArea { id: sh; anchors.fill: parent; hoverEnabled: true; onClicked: root.sessionAction(modelData.a) }
            }
        }
    }
}
