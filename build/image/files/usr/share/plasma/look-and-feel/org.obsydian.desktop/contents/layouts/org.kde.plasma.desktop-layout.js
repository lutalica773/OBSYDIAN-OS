// OBSYDIAN OS default Plasma layout: slim top panel (launcher, global menu, tray, clock) + floating bottom dock.
// Applied on a user's first login (no existing plasma-org.kde.plasma.desktop-appletsrc).
var plasma = getApiVersion(1);

var layout = {
    "desktops": [
        {
            "applets": [],
            "config": {
                "/": { "formfactor": "0", "immutability": "1", "wallpaperplugin": "org.kde.image" },
                "/Wallpaper/org.kde.image/General": { "Image": "file:///usr/share/wallpapers/Obsydian" }
            },
            "wallpaperPlugin": "org.kde.image"
        }
    ],
    "panels": [
        {
            "alignment": "left",
            "applets": [
                {
                    "config": { "/General": { "icon": "obsydian-logo" } },
                    "plugin": "org.kde.plasma.kickoff"
                },
                { "plugin": "org.kde.plasma.appmenu" },
                { "plugin": "org.kde.plasma.panelspacer" },
                { "plugin": "org.kde.plasma.systemtray" },
                {
                    "config": { "/Appearance": { "showDate": "true", "dateFormat": "shortDate" } },
                    "plugin": "org.kde.plasma.digitalclock"
                }
            ],
            "config": { "/": { "formfactor": "2", "immutability": "1" } },
            "height": 1.8,
            "hiding": "normal",
            "location": "top",
            "maximumLength": 100.0,
            "minimumLength": 100.0,
            "offset": 0
        },
        {
            "alignment": "center",
            "applets": [
                {
                    "config": {
                        "/General": {
                            "launchers": "applications:org.kde.dolphin.desktop,applications:org.mozilla.firefox.desktop,applications:org.kde.konsole.desktop,applications:systemsettings.desktop",
                            "showOnlyCurrentDesktop": "false"
                        }
                    },
                    "plugin": "org.kde.plasma.icontasks"
                }
            ],
            "config": { "/": { "formfactor": "2", "immutability": "1" } },
            "height": 3.0,
            "hiding": "normal",
            "location": "bottom",
            "maximumLength": 40.0,
            "minimumLength": 20.0,
            "offset": 0
        }
    ],
    "serializationFormatVersion": "1"
};

plasma.loadSerializedLayout(layout);

// Floating, content-sized dock. Properties unknown to this Plasma version are ignored (layout still loads).
// Verified on Plasma 6.8 (real VM capture): floating + lengthMode are honoured.
var allPanels = panels();
for (var i = 0; i < allPanels.length; ++i) {
    var p = allPanels[i];
    if (p.location === "bottom") {
        p.floating = true;
        p.lengthMode = "fit";
        p.alignment = "center";
    }
    // Applet settings through the scripting API. (The serialized "config" paths above ended up one group too deep in the
    // first real capture: [Configuration][Configuration][General], so these writeConfig calls are the authoritative source.)
    var ws = p.widgets();
    for (var j = 0; j < ws.length; ++j) {
        var w = ws[j];
        if (w.type === "org.kde.plasma.icontasks") {
            w.currentConfigGroup = ["General"];
            w.writeConfig("launchers", [
                "applications:org.kde.dolphin.desktop", "applications:org.mozilla.firefox.desktop",
                "applications:org.kde.konsole.desktop", "applications:systemsettings.desktop"]);
        } else if (w.type === "org.kde.plasma.kickoff") {
            w.currentConfigGroup = ["General"];
            w.writeConfig("icon", "obsydian-logo");
            w.writeConfig("menuLabel", "OBSYDIAN OS");
        }
    }
}
