#pragma once
#include <QtCore>

inline const QStringList dayKeys{"mo", "di", "mi", "do", "fr", "sa", "so"};
inline const QStringList themes{"nebel", "graphit", "holz", "silber", "petrol", "space", "pulsar"};

struct Alarm {
    QString id = QUuid::createUuid().toString(), label;
    QTime time{7, 0};
    QString audioFile;
    int playSeconds = 0; // 0 = until dismissed
    int days = 127, tone = 0, volume = 70, snooze = 9;
    bool enabled = true, once = true, fade = true;
    QDateTime due, nap;

    QDateTime next() const {
        if (nap.isValid() && (!enabled || !due.isValid() || nap < due))
            return nap;
        return enabled ? due : QDateTime();
    }
    void plan(QDateTime now) {
        due = {};
        if (!enabled)
            return;
        for (int i = 0; i <= 7; ++i) {
            auto date = now.date().addDays(i);
            if (!(days & (1 << (date.dayOfWeek() - 1))))
                continue;
            QDateTime candidate(date, time);
            if (candidate.isValid() && candidate > now) {
                due = candidate;
                return;
            }
        }
    }
    void fired(QDateTime now) {
        if (nap.isValid() && nap <= now)
            nap = {};
        if (enabled && due.isValid() && due <= now) {
            if (once)
                enabled = false;
            plan(now);
        }
    }
    QJsonObject json() const {
        return {{"id", id},
                {"label", label},
                {"time", time.toString("HH:mm")},
                {"days", days},
                {"tone", tone},
                {"audioFile", audioFile},
                {"playSeconds", playSeconds},
                {"volume", volume},
                {"snooze", snooze},
                {"enabled", enabled},
                {"once", once},
                {"fade", fade},
                {"due", due.toString(Qt::ISODate)},
                {"nap", nap.toString(Qt::ISODate)}};
    }
    static Alarm read(const QJsonObject &o, const QStringList &sounds, bool legacy = false) {
        Alarm a;
        a.id = o["id"].toString(a.id);
        a.label = o["label"].toString();
        a.time = QTime::fromString(o["time"].toString(), "HH:mm");
        a.enabled = o["enabled"].toBool(true);
        if (legacy) {
            a.days = 0;
            for (auto v : o["days"].toArray()) {
                int i = dayKeys.indexOf(v.toString());
                if (i >= 0)
                    a.days |= 1 << i;
            }
            a.once = o["repeatType"] == "once";
            a.tone = qMax(0, int(sounds.indexOf(o["sound"].toString())));
            auto vol = o["volume"].toObject(), snooze = o["snooze"].toObject();
            a.fade = o["fadeEnabled"].toBool(vol["duration"].toInt() > 0);
            a.volume = qBound(0, qRound(vol["end"].toDouble(.7) * 100), 100);
            a.snooze = snooze["enabled"].toBool(true) ? qBound(1, snooze["duration"].toInt(5), 30) : 0;
        } else {
            a.days = o["days"].toInt() & 127;
            a.once = o["once"].toBool();
            a.audioFile = o["audioFile"].toString();
            a.playSeconds = qBound(0, o["playSeconds"].toInt(), 86399);
            a.tone = qBound(0, o["tone"].toInt(), int(sounds.size() - 1));
            a.volume = qBound(0, o["volume"].toInt(), 100);
            a.snooze = qBound(0, o["snooze"].toInt(), 30);
            a.fade = o["fade"].toBool();
            a.due = QDateTime::fromString(o["due"].toString(), Qt::ISODate);
            a.nap = QDateTime::fromString(o["nap"].toString(), Qt::ISODate);
        }
        if (!a.due.isValid())
            a.plan(QDateTime::currentDateTime());
        return a;
    }
};
