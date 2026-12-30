cmake_minimum_required(VERSION 3.16)

project(instrument-cluster VERSION 0.1 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(Qt6 6.4 COMPONENTS Quick REQUIRED)
qt_standard_project_setup()

foreach(QML_FILE Gauge.qml Main.qml WarningLight.qml)
    set_source_files_properties(qml/${QML_FILE} PROPERTIES QT_RESOURCE_ALIAS ${QML_FILE})
endforeach()

qt_add_executable(instrument-cluster
    src/main.cpp
    src/vehicle.cpp
    src/vehicle.h
)

qt_add_qml_module(instrument-cluster
    URI InstrumentCluster
    VERSION 1.0
    RESOURCE_PREFIX /
    QML_FILES qml/Gauge.qml qml/Main.qml qml/WarningLight.qml
)

target_link_libraries(instrument-cluster PRIVATE Qt6::Quick)
