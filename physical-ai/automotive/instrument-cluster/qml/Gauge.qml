import QtQuick
import QtQuick.Shapes

Item {
    id: gauge

    required property string unit
    required property real value
    required property real maximumValue
    property color accentColor: "#38bdf8"

    readonly property real startAngle: 135
    readonly property real sweepAngle: 270
    readonly property real progress: Math.max(0, Math.min(1, value / maximumValue))

    Shape {
        anchors.fill: parent
        layer.enabled: true
        layer.samples: 4

        ShapePath {
            strokeColor: "#1e293b"
            strokeWidth: 16
            fillColor: "transparent"
            capStyle: ShapePath.RoundCap

            PathAngleArc {
                centerX: gauge.width / 2
                centerY: gauge.height / 2
                radiusX: gauge.width / 2 - 12
                radiusY: gauge.height / 2 - 12
                startAngle: gauge.startAngle
                sweepAngle: gauge.sweepAngle
            }
        }

        ShapePath {
            strokeColor: gauge.accentColor
            strokeWidth: 16
            fillColor: "transparent"
            capStyle: ShapePath.RoundCap

            PathAngleArc {
                centerX: gauge.width / 2
                centerY: gauge.height / 2
                radiusX: gauge.width / 2 - 12
                radiusY: gauge.height / 2 - 12
                startAngle: gauge.startAngle
                sweepAngle: gauge.sweepAngle * gauge.progress
            }
        }
    }

    Column {
        anchors.centerIn: parent

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: Math.round(gauge.value)
            color: "#f8fafc"
            font.pixelSize: gauge.width * 0.26
            font.bold: true
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: gauge.unit
            color: "#94a3b8"
            font.pixelSize: gauge.width * 0.07
        }
    }
}
