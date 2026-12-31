#include <QObject>
#include <QString>
#include <QtTest>

class TestApp : public QObject
{
    Q_OBJECT

private slots:
    void smokeTest()
    {
        const auto name = QStringLiteral("JsonEditor");
        QVERIFY(!name.isEmpty());
    }
};

QTEST_MAIN(TestApp)
#include "test_app.moc"
