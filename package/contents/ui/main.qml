pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.components 3.0 as PlasmaComponents
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid

PlasmoidItem {
    // Inline components can see root. Separate QML files are equally valid:
    // pass state through properties and user actions back through signals.
    id: root
    // Initial desktop geometry. Panel/desktop containment may override it.
    width: 360
    height: 320

    // Example custom state — this is the kind of thing that needs `root.`
    // to reach from fullRepresentation below (Plasmoid.* properties don't
    // need it, they're already globally accessible).
    property alias exampleCounter: counter.value
    CounterState { id: counter }

    preferredRepresentation: {
        const edge = Plasmoid.location;
        if (edge === PlasmaCore.Types.TopEdge || edge === PlasmaCore.Types.BottomEdge
                || edge === PlasmaCore.Types.LeftEdge || edge === PlasmaCore.Types.RightEdge)
            return compactRepresentation;
        return fullRepresentation;
    }

    Plasmoid.title: i18n("myplasmoid")
    Plasmoid.status: PlasmaCore.Types.ActiveStatus
    Plasmoid.backgroundHints: PlasmaCore.Types.DefaultBackground | PlasmaCore.Types.ConfigurableBackground
    toolTipMainText: Plasmoid.title

    fullRepresentation: ColumnLayout {
        implicitWidth: 360
        implicitHeight: 320
        Layout.preferredWidth: implicitWidth
        Layout.preferredHeight: implicitHeight
        Layout.minimumWidth: 320
        Layout.minimumHeight: 300
        anchors.margins: Kirigami.Units.largeSpacing
        spacing: Kirigami.Units.largeSpacing

        PlasmaComponents.Label {
            text: i18n("Counter: %1", root.exampleCounter)
            horizontalAlignment: Text.AlignHCenter
            font.pointSize: Kirigami.Theme.defaultFont.pointSize * 2
            Layout.fillWidth: true
            wrapMode: Text.Wrap
        }

        // Config values are already reactive — no watcher/plugin needed to
        // pick up changes made in the config dialog.
        PlasmaComponents.Label {
            text: Plasmoid.configuration.Greeting
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            font.pointSize: Kirigami.Theme.defaultFont.pointSize
            opacity: 0.7
        }

        PlasmaComponents.Button {
            text: i18n("Increment")
            Layout.alignment: Qt.AlignHCenter
            onClicked: counter.increment()
        }
    }

    compactRepresentation: Item {
        DropArea {
            anchors.fill: parent
            z: 1
            onEntered: (drag) => {
                if (drag.hasUrls)
                    root.expanded = !root.expanded;
            }
        }

        MouseArea {
            anchors.fill: parent
            z: 0
            cursorShape: Qt.PointingHandCursor
            onClicked: root.expanded = !root.expanded
        }

        Kirigami.Icon {
            source: Plasmoid.icon
            anchors.fill: parent
        }
    }
}
