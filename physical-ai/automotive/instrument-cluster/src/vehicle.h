#pragma once

#include <QElapsedTimer>
#include <QObject>
#include <QTimer>

class Vehicle : public QObject {
  Q_OBJECT

  Q_PROPERTY(bool accelerating MEMBER accelerating_ NOTIFY controlsChanged)
  Q_PROPERTY(bool braking MEMBER braking_ NOTIFY controlsChanged)
  Q_PROPERTY(bool seatBeltFastened MEMBER seat_belt_fastened_ NOTIFY controlsChanged)
  Q_PROPERTY(double speedKmh READ speedKmh NOTIFY stateChanged)
  Q_PROPERTY(double powerKw READ powerKw NOTIFY stateChanged)
  Q_PROPERTY(double batteryPercent READ batteryPercent NOTIFY stateChanged)
  Q_PROPERTY(double rangeKm READ rangeKm NOTIFY stateChanged)

 public:
  explicit Vehicle(QObject* parent = nullptr);

  double speedKmh() const;
  double powerKw() const;
  double batteryPercent() const;
  double rangeKm() const;

 signals:
  void controlsChanged();
  void stateChanged();

 private:
  void step(double seconds);

  bool accelerating_ = false;
  bool braking_ = false;
  bool seat_belt_fastened_ = false;
  double speed_mps_ = 0;
  double power_w_ = 0;
  double energy_j_;
  QElapsedTimer clock_;
  QTimer timer_;
};
