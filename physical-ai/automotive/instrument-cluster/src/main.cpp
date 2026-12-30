#include <QGuiApplication>
#include <QQmlApplicationEngine>

#include "vehicle.h"

int main(int argc, char* argv[]) {
  QGuiApplication app(argc, argv);

  Vehicle vehicle;
  QQmlApplicationEngine engine;
  engine.setInitialProperties({{"vehicle", QVariant::fromValue(&vehicle)}});
  engine.load(QUrl(QStringLiteral("qrc:/InstrumentCluster/Main.qml")));
  if (engine.rootObjects().isEmpty()) return 1;

  return app.exec();
}
