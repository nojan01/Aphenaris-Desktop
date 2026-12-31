#pragma once
#include "alarm.h"
#include "face.h"

class RingDialog : public QDialog {
    QLabel *notice;

  public:
    enum { Snoozed = 2 };
    RingDialog(QWidget *parent, const Alarm &a, const Face &clock)
        : QDialog(parent, Qt::Dialog | Qt::FramelessWindowHint) {
        const bool en = clock.english;
        const QString name = a.label.isEmpty() ? (en ? "Alarm" : "Weckzeit erreicht") : a.label;
        setWindowTitle(name);
        setObjectName("ring");
        setFixedWidth(410);
        setStyleSheet(QString(R"(
            #ring { background:%1; border: 1px solid %2; }
            QLabel { color:%4; background:transparent; }
            QLabel#name { font-weight:bold; font-size:22px; }
            QLabel#notice { color:#ffcf99; }
            QPushButton { background:%3; color:%4; border:1px solid %2;
                          border-radius:9px; font-size:16px; font-weight:bold; min-height:46px; }
            QPushButton#stop { background:%5; color:#152e24; border-color:%5; }
            QPushButton:focus { border:2px solid white; }
            QPushButton:pressed { background:%1; color:%4; }
        )")
                          .arg(clock.colors.bottom.darker(qGray(clock.colors.bottom.rgb())>95 ? 175 : 100).name(), clock.colors.edge.name(),
                               clock.colors.button.name(), clock.colors.text.name(),
                               clock.colors.light.name()));
        auto layout = new QVBoxLayout(this);
        layout->setContentsMargins(21, 19, 21, 21);
        layout->setSpacing(12);
        auto title = new QLabel(name, this);
        title->setTextFormat(Qt::PlainText);
        title->setObjectName("name");
        title->setWordWrap(true);
        title->setAlignment(Qt::AlignCenter);
        layout->addWidget(title);
        auto digits = new Face(this);
        digits->colors = clock.colors;
        digits->compact = true;
        digits->twelve = clock.twelve;
        digits->tick(a.next().toLocalTime());
        digits->setFixedSize(300, 94);
        layout->addWidget(digits, 0, Qt::AlignCenter);
        notice = new QLabel(this);
        notice->setObjectName("notice");
        notice->setAlignment(Qt::AlignCenter);
        notice->setWordWrap(true);
        notice->hide();
        layout->addWidget(notice);
        auto row = new QHBoxLayout;
        layout->addLayout(row);
        if (a.snooze) {
            auto snooze = new QPushButton(
                (en ? "Snooze · " : "Schlummern · ") + QString::number(a.snooze) + " min", this);
            snooze->setObjectName("snooze");
            snooze->setDefault(true);
            connect(snooze, &QPushButton::clicked, this, [this] { done(Snoozed); });
            row->addWidget(snooze, 3);
        }
        auto stop = new QPushButton(en ? "Stop" : "Stopp", this);
        stop->setObjectName("stop");
        connect(stop, &QPushButton::clicked, this, &QDialog::accept);
        row->addWidget(stop, 2);
    }
    void setInformativeText(const QString &text) {
        notice->setText(text);
        notice->show();
        adjustSize();
    }
};
