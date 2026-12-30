import QtQuick

Rectangle {
    id: warningLight

    required property string label
    required property bool active
    property color activeColor: "#ef4444"

    width: 150
    height: 36
    radius: height / 2
    color: active ? activeColor : "transparent"
    border.color: active ? activeColor : "#334155"

    Text {
        anchors.centerIn: parent
        text: warningLight.label
        color: warningLight.active ? "#0f172a" : "#475569"
        font.pixelSize: 15
        font.bold: warningLight.active
    }
}
