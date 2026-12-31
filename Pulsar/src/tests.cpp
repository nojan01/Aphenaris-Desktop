#include "audio.h"
#include <iostream>

#define CHECK(expr)                                                                                          \
    do {                                                                                                     \
        if (!(expr)) {                                                                                       \
            std::cerr << "Failed: " #expr << '\n';                                                           \
            return 1;                                                                                        \
        }                                                                                                    \
    } while (false)

int main(int argc, char **argv) {
    QCoreApplication app(argc, argv);
    auto now = QDateTime(QDate(2026, 12, 27), QTime(23, 59, 59));
    Alarm weekly;
    weekly.once = false;
    weekly.days = 1;
    weekly.time = QTime(0, 0);
    weekly.plan(now);
    CHECK(weekly.next() == now.addSecs(1));
    Alarm single;
    single.time = weekly.time;
    single.plan(now);
    CHECK(single.next() == weekly.next());
    now = now.addSecs(80);
    weekly.fired(now);
    single.fired(now);
    CHECK(!single.enabled && !single.next().isValid());
    CHECK(weekly.next() == QDateTime(QDate(2027, 1, 4), QTime(0, 0)));
    single.nap = now.addSecs(300);
    weekly.nap = single.nap;
    auto restored = Alarm::read(single.json(), soundKeys());
    CHECK(restored.next() == single.nap);
    restored.fired(single.nap);
    CHECK(!restored.next().isValid());
    weekly.fired(single.nap);
    CHECK(weekly.next() == weekly.due);
    CHECK(weekly.next() > now.addSecs(-3600));
    // A profile restore discards expired occurrences only, including snoozes.
    Alarm recovery;
    recovery.once = false;
    recovery.due = now.addDays(-3);
    recovery.nap = now.addSecs(-60);
    recovery.fired(now);
    CHECK(!recovery.nap.isValid() && recovery.due > now);
    recovery.once = true;
    recovery.due = now.addSecs(-1);
    recovery.nap = now.addSecs(10);
    recovery.fired(now);
    CHECK(!recovery.enabled && recovery.next() == now.addSecs(10));
    // Sunday after the DST changes, in local civil time.
    for (QDate day : {QDate(2026, 3, 28), QDate(2026, 10, 24)}) {
        weekly.days = 64;
        weekly.time = QTime(7, 30);
        weekly.plan(QDateTime(day, QTime(20, 0)));
        CHECK(weekly.next().date() == day.addDays(1) && weekly.next().time() == weekly.time);
    }
    auto row =
        QJsonDocument::fromJson(
            R"({"id":"example","time":"06:35","days":["mo","fr"],"sound":"rooster","repeatType":"recurring","snooze":{"enabled":false},"volume":{"end":0.55,"duration":30}})")
            .object();
    auto old = Alarm::read(row, soundKeys(), true);
    CHECK(old.days == 17 && old.tone == 8 && old.snooze == 0 && old.volume == 55 && old.fade && !old.once);
    CHECK(Alarm::read(old.json(), soundKeys()).json() == old.json());
    for (int i = 0; i < tones.size(); ++i) {
        Alarm a;
        a.tone = i;
        Audio audio(a);
        auto raw = audio.render(4800);
        CHECK(raw.size() == 9600 && raw != QByteArray(9600, 0));
    }
}
