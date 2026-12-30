#include "vehicle.h"

#include <algorithm>

namespace {
constexpr double kMassKg = 1800;
constexpr double kMaxPowerW = 150e3;
constexpr double kMaxDriveForceN = 6000;
constexpr double kBrakeForceN = 12000;
constexpr double kMaxRegenPowerW = 60e3;
constexpr double kCoastForceN = 1200;
constexpr double kRollingForceN = 180;
constexpr double kDragCoefficient = 0.4;  // Force in N per (m/s)^2
constexpr double kBatteryCapacityJ = 60 * 3.6e6;
constexpr double kStartingCharge = 0.21;
constexpr double kConsumptionJPerKm = 0.16 * 3.6e6;
constexpr double kMaxStepSeconds = 0.1;
}  // namespace

Vehicle::Vehicle(QObject* parent)
    : QObject(parent), energy_j_(kBatteryCapacityJ * kStartingCharge) {
  connect(&timer_, &QTimer::timeout, this, [this] {
    step(std::min(clock_.restart() / 1000.0, kMaxStepSeconds));
    emit stateChanged();
  });
  clock_.start();
  timer_.start(16);
}

double Vehicle::speedKmh() const { return speed_mps_ * 3.6; }
double Vehicle::powerKw() const { return power_w_ / 1000; }
double Vehicle::batteryPercent() const { return 100 * energy_j_ / kBatteryCapacityJ; }
double Vehicle::rangeKm() const { return energy_j_ / kConsumptionJPerKm; }

void Vehicle::step(double seconds) {
  double motor_force = 0;
  double friction_brake_force = 0;
  if (braking_) {
    const double regen_force = std::min(kBrakeForceN, kMaxRegenPowerW / std::max(speed_mps_, 1.0));
    motor_force = -regen_force;
    friction_brake_force = kBrakeForceN - regen_force;
  } else if (accelerating_ && energy_j_ > 0) {
    motor_force = std::min(kMaxDriveForceN, kMaxPowerW / std::max(speed_mps_, 1.0));
  } else {
    motor_force = -kCoastForceN;
  }

  const double resistance = kRollingForceN + kDragCoefficient * speed_mps_ * speed_mps_;
  const double acceleration = (motor_force - friction_brake_force - resistance) / kMassKg;
  power_w_ = motor_force * speed_mps_;
  speed_mps_ = std::max(0.0, speed_mps_ + acceleration * seconds);
  energy_j_ = std::clamp(energy_j_ - power_w_ * seconds, 0.0, kBatteryCapacityJ);
}
