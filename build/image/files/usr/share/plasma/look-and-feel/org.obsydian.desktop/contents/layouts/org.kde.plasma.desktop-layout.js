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
                    "config": { "/Configuration/General": { "icon": "obsydian-logo" } },
                    "plugin": "org.kde.plasma.kickoff"
                },
                { "plugin": "org.kde.plasma.appmenu" },
                { "plugin": "org.kde.plasma.panelspacer" },
                { "plugin": "org.kde.plasma.systemtray" },
                {
                    "config": { "/Configuration/Appearance": { "showDate": "true", "dateFormat": "shortDate" } },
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
                        "/Configuration/General": {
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
var allPanels = panels();
for (var i = 0; i < allPanels.length; ++i) {
    var p = allPanels[i];
    if (p.location === "bottom") {
        p.floating = true;
        p.lengthMode = "fit";
        p.alignment = "center";
    }
}
