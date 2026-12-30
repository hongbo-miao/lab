import QtQuick

Window {
    id: window

    required property var vehicle

    width: 960
    height: 480
    visible: true
    title: qsTr("Instrument Cluster")
    color: "#0f172a"

    onActiveChanged: {
        if (!active) {
            window.vehicle.accelerating = false;
            window.vehicle.braking = false;
        }
    }

    Item {
        anchors.fill: parent
        focus: true

        Keys.onPressed: event => {
            if (event.isAutoRepeat)
                return;
            if (event.key === Qt.Key_Up)
                window.vehicle.accelerating = true;
            else if (event.key === Qt.Key_Down)
                window.vehicle.braking = true;
            else if (event.key === Qt.Key_S)
                window.vehicle.seatBeltFastened = !window.vehicle.seatBeltFastened;
        }
        Keys.onReleased: event => {
            if (event.isAutoRepeat)
                return;
            if (event.key === Qt.Key_Up)
                window.vehicle.accelerating = false;
            else if (event.key === Qt.Key_Down)
                window.vehicle.braking = false;
        }

        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            y: 28
            spacing: 16

            WarningLight {
                label: qsTr("Seat belt")
                active: !window.vehicle.seatBeltFastened
            }

            WarningLight {
                label: qsTr("Low battery")
                active: window.vehicle.batteryPercent < 20
                activeColor: "#f59e0b"
            }

            WarningLight {
                label: qsTr("Over 120 km/h")
                active: window.vehicle.speedKmh > 120
                activeColor: "#f59e0b"
            }
        }

        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            y: 92
            spacing: 40

            Gauge {
                anchors.verticalCenter: parent.verticalCenter
                width: 220
                height: 220
                unit: window.vehicle.powerKw < 0 ? qsTr("kW charging") : qsTr("kW")
                value: Math.abs(window.vehicle.powerKw)
                maximumValue: 150
                accentColor: window.vehicle.powerKw < 0 ? "#22c55e" : "#38bdf8"
            }

            Gauge {
                width: 310
                height: 310
                unit: qsTr("km/h")
                value: window.vehicle.speedKmh
                maximumValue: 220
            }

            Gauge {
                anchors.verticalCenter: parent.verticalCenter
                width: 220
                height: 220
                unit: qsTr("% · %1 km").arg(Math.round(window.vehicle.rangeKm))
                value: window.vehicle.batteryPercent
                maximumValue: 100
                accentColor: window.vehicle.batteryPercent < 20 ? "#f59e0b" : "#22c55e"
            }
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            anchors.bottomMargin: 24
            text: qsTr("↑ accelerate   ↓ brake   S seat belt")
            color: "#64748b"
            font.pixelSize: 15
        }
    }
}
