import QtQuick

// OBSYDI AI sidebar. VISUAL PROTOTYPE until `connected` is true: it never pretends to answer. Requests are emitted as
// signals for the (future) AI service and, while not connected, the user sees "Not connected".
GlassPanel {
    id: root
    width: 390; height: 735
    property bool connected: false
    property string toastText: ""
    property string lastRequest: ""      // last request forwarded to the AI service (empty while not connected)
    signal actionRequested(string actionId)
    signal promptSubmitted(string text)

    function request(id) {
        if (root.connected) { root.lastRequest = id; root.actionRequested(id) }
        else { toastText = Loc.t("Not connected"); toastTimer.restart() }
    }
    Timer { id: toastTimer; interval: 2600; onTriggered: root.toastText = "" }

    // header
    Image { id: logo; x: 20; y: 18; width: 40; height: 40; source: Theme.logoSource; smooth: true; sourceSize: Qt.size(80, 80) }
    Text { x: 70; anchors.verticalCenter: logo.verticalCenter; text: "OBSYDI AI"; color: Theme.text; font.pixelSize: 19
        font.weight: Font.DemiBold; font.family: Theme.fontFamily }
    Row {
        anchors { right: parent.right; rightMargin: 22; verticalCenter: logo.verticalCenter }
        spacing: 8
        Rectangle { width: 10; height: 10; radius: 5; anchors.verticalCenter: parent.verticalCenter
            color: root.connected ? Theme.success : Theme.textMuted }
        Text { text: root.connected ? Loc.t("Active") : Loc.t("Not connected"); color: Theme.text; font.pixelSize: 14; font.family: Theme.fontFamily }
    }
    Rectangle {
        visible: !root.connected
        x: 20; y: 72; width: parent.width - 40; height: 30; radius: 8
        color: Qt.rgba(0.96, 0.65, 0.14, 0.12); border.color: Qt.rgba(0.96, 0.65, 0.14, 0.55)
        Text { anchors.centerIn: parent; width: parent.width - 16; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight
            text: Loc.t("Visual prototype - not connected to an AI service"); color: Theme.warning; font.pixelSize: 12; font.family: Theme.fontFamily }
    }

    // greeting
    Text { y: 134; width: parent.width; horizontalAlignment: Text.AlignHCenter; text: Loc.t("Welcome!"); color: Theme.text
        font.pixelSize: 32; font.weight: Font.Bold; font.family: Theme.fontFamily }
    Text { y: 182; width: parent.width; horizontalAlignment: Text.AlignHCenter; text: Loc.t("How can I help you today?")
        color: Theme.textMuted; font.pixelSize: 16; font.family: Theme.fontFamily }

    // prompt field
    Rectangle {
        x: 22; y: 236; width: parent.width - 44; height: 56; radius: 12; color: "#171229"
        border.color: Theme.accent; border.width: 1.5
        Glyph { x: 14; anchors.verticalCenter: parent.verticalCenter; name: "spark"; width: 22; height: 22 }
        TextInput {
            id: prompt
            x: 48; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 48 - 52; clip: true
            color: Theme.text; font.pixelSize: 15; font.family: Theme.fontFamily
            onAccepted: { if (text.length) { if (root.connected) root.promptSubmitted(text); else root.request("prompt") } }
            Text { visible: prompt.text.length === 0; anchors.verticalCenter: parent.verticalCenter; text: Loc.t("Ask me anything...")
                color: Theme.textMuted; font: prompt.font }
        }
        Glyph { anchors { right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter }
        name: "send"; width: 24; height: 24
            MouseArea { anchors.fill: parent; onClicked: prompt.accepted() } }
    }

    // quick actions
    Column {
        x: 22; y: 304; width: parent.width - 44; spacing: 8
        Repeater {
            model: [{ id: "optimize", k: "Optimize games", g: "gamepad" }, { id: "check", k: "Check system", g: "pulse" },
                    { id: "install", k: "Install an application", g: "cube" }, { id: "explain", k: "Explain settings", g: "gear" },
                    { id: "analyze", k: "Analyze performance", g: "chart" }, { id: "help", k: "Help with problems", g: "wrench" }]
            delegate: Rectangle {
                width: parent.width; height: 46; radius: 12; color: ma.containsMouse ? "#1F1838" : "#161126"
                border.color: Qt.rgba(1, 1, 1, 0.09); border.width: 1
                Glyph { x: 16; anchors.verticalCenter: parent.verticalCenter; name: modelData.g; width: 24; height: 24 }
                Text { x: 60; anchors.verticalCenter: parent.verticalCenter; text: Loc.t(modelData.k); color: Theme.text; font.pixelSize: 16; font.family: Theme.fontFamily }
                MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; onClicked: root.request(modelData.id) }
            }
        }
    }

    // toast
    Rectangle {
        visible: root.toastText.length > 0
        anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: 560 }
        width: toast.width + 36; height: 36; radius: 18; color: Theme.surfaceRaised; border.color: Theme.warning
        Text { id: toast; anchors.centerIn: parent; text: root.toastText; color: Theme.text; font.pixelSize: 14; font.family: Theme.fontFamily }
    }

    // footer: wave + identity
    Canvas {
        x: 0; y: parent.height - 108; width: parent.width; height: 56
        onPaint: {
            var c = getContext("2d"); c.clearRect(0, 0, width, height)
            var g = c.createLinearGradient(0, 0, width, 0)
            g.addColorStop(0, "rgba(124,92,255,0)"); g.addColorStop(0.2, "rgba(124,92,255,0.9)")
            g.addColorStop(0.8, "rgba(180,155,255,0.9)"); g.addColorStop(1, "rgba(124,92,255,0)")
            c.strokeStyle = g; c.lineWidth = 2.2; c.beginPath()
            for (var x = 0; x <= width; x += 3) {
                var y = height / 2 + Math.sin(x / 38) * 11 * Math.sin(x / width * Math.PI)
                if (x === 0) c.moveTo(x, y); else c.lineTo(x, y)
            }
            c.stroke()
        }
    }
    Text { y: parent.height - 52; width: parent.width; horizontalAlignment: Text.AlignHCenter
        text: "OBSYDIAN OS  •  OBSYDI AI"; color: Theme.accentAlt; font.pixelSize: 14; font.letterSpacing: 0.8; font.family: Theme.fontFamily }
    Text { y: parent.height - 30; width: parent.width; horizontalAlignment: Text.AlignHCenter
        text: Loc.t("Smarter. Safer. Faster."); color: Theme.textMuted; font.pixelSize: 12; font.family: Theme.fontFamily }
}
