# Instrument Cluster

The screen behind a car's steering wheel, built with Qt Quick. It shows speed, motor power, battery, range and warning lights for a small simulated electric car that you drive with the keyboard.

The video shows one short drive:

<https://github.com/user-attachments/assets/168c4730-129b-4a7b-9e86-16fd8088bb8f>

- **Start:** the seat belt light is on, then goes off when the belt is fastened.
- **Speeding up:** the car goes past 160 km/h. The speed warning comes on, and then the low battery light.
- **Braking:** the left gauge turns green while the battery charges, and the car comes to a stop.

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
