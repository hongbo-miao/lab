# Instrument Cluster

The screen behind a car's steering wheel, built with Qt Quick. It shows speed, motor power, battery, range and warning lights for a small simulated electric car that you drive with the keyboard.

```mermaid
flowchart LR
    A[Keyboard] --> B[Vehicle, C++<br>Simulates speed and battery]
    B -- properties --> C[Dashboard, QML<br>Gauges and warning lights]
```

Braking and coasting charge the battery, as in a real electric car. To show a real car, replace the simulation in `src/vehicle.cpp` with its data, such as CAN bus messages.

This is a learning example, not safety-certified software.

## Run

You need Qt 6.4 or newer, CMake and just. On macOS, install Qt with `brew install qt`.

```sh
just dev
```

| Key | Action |
| --- | --- |
| Up | Accelerate |
| Down | Brake |
| S | Fasten or unfasten the seat belt |
