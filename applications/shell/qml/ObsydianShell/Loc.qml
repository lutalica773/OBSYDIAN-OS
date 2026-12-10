pragma Singleton
import QtQuick

// All user-visible text goes through Loc.t("English source text"). The host sets `translator`
// (KDE: i18nd("obsydian", s); tests/preview: gettext). Without a translator the English source is shown.
QtObject {
    property var translator: null
    function t(s) { return translator ? translator(s) : s }
}
