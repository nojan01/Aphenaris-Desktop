#pragma once
#include "palette.h"
#include "space.h"

class Face : public QWidget {
  public:
    using QWidget::QWidget;
    std::function<void()> onDrag;
    bool compact = false;
    bool twelve = false;
    bool english = false;
    ClockColors colors = clockColors("petrol");
    QTime now;
    QDate date;

    void tick(const QDateTime &dt) {
        const bool sameMinute =
            date == dt.date() && now.hour() == dt.time().hour() && now.minute() == dt.time().minute();
        date = dt.date();
        now = dt.time();
        if (sameMinute)
            update(width() * 47 / 100, height() / 3, width() * 6 / 100, height() / 2);
        else
            update();
    }

    void mousePressEvent(QMouseEvent *event) override {
        auto handle = window()->windowHandle();
        if (event->button() == Qt::LeftButton && handle && handle->startSystemMove()) {
            if (onDrag) onDrag();
            event->accept();
            return;
        }
        QWidget::mousePressEvent(event);
    }

    void paintEvent(QPaintEvent *) override {
        QPainter p(this);
        p.setRenderHint(QPainter::Antialiasing);
        p.scale(width() / 690., height() / (compact ? 216. : 280.));
        if (compact)
            p.translate(0, -55);
        QLinearGradient bg(0, 0, 0, 280);
        bg.setColorAt(0, colors.top);
        bg.setColorAt(1, colors.bottom);
        if (colors.stars && !compact) {
            p.setRenderHint(QPainter::SmoothPixmapTransform);
            p.drawImage(QRect(0, 0, 690, 280), space::sky());
            if (colors.tint.isValid())
                p.fillRect(QRect(0, 0, 690, 280), colors.tint);
        } else if (!compact && (!colors.transparent || window()->objectName() != "clock"))
            p.fillRect(QRect(0, 0, 690, 280), bg);
        const auto light = colors.light;
        auto tint = [&](int alpha) {
            QColor c = light;
            c.setAlpha(alpha);
            return c;
        };
        const bool bright = qGray(colors.top.rgb()) > 145;
        QFont f = font();
        f.setPixelSize(16);
        f.setBold(true);
        p.setFont(f);
        const QStringList days = english ? QStringList{"MO", "TU", "WE", "TH", "FR", "SA", "SU"}
                                         : QStringList{"MO", "DI", "MI", "DO", "FR", "SA", "SO"};
        for (int i = 0; !compact && i < 7; ++i) {
            bool active = date.dayOfWeek() == i + 1;
            if (active) {
                p.setPen(Qt::NoPen);
                p.setBrush(bright ? QColor(0, 0, 0, 175) : tint(32));
                p.drawRoundedRect(108 + i * 70, 18, 54, 30, 15, 15);
            }
            p.setPen(active ? light : colors.muted);
            p.drawText(108 + i * 70, 18, 54, 30, Qt::AlignCenter, days[i]);
        }
        const int hour = twelve ? (now.hour() + 11) % 12 + 1 : now.hour();
        const QString digits =
            QString("%1%2").arg(hour, 2, 10, QChar('0')).arg(now.minute(), 2, 10, QChar('0'));
        // Seven segments, clockwise from the top, then the middle bar.
        constexpr int mask[] = {63, 6, 91, 79, 102, 109, 125, 7, 127, 111};
        const QLineF bars[] = {{12, 0, 80, 0},  {92, 12, 92, 60}, {92, 84, 92, 132}, {12, 144, 80, 144},
                               {0, 84, 0, 132}, {0, 12, 0, 60},   {12, 72, 80, 72}};
        for (int i = 0; i < 4; i++) {
            p.save();
            p.translate(86 + i * 123 + (i >= 2 ? 57 : 0), 91);
            for (int j = 0; j < 7; j++) {
                const bool on = mask[digits[i].digitValue()] & (1 << j);
                if (on && (bright || colors.stars)) {
                    p.setPen(QPen(QColor(0, 0, 0, 170), 21, Qt::SolidLine, Qt::RoundCap));
                    p.drawLine(bars[j]);
                }
                if (on) {
                    for (int r = 38; r >= 22; r -= 4) {
                        p.setPen(QPen(tint(9), r, Qt::SolidLine, Qt::RoundCap));
                        p.drawLine(bars[j]);
                    }
                }
                p.setPen(QPen(on ? light : QColor(255, 255, 255, 7), 17, Qt::SolidLine, Qt::RoundCap));
                p.drawLine(bars[j]);
            }
            p.restore();
        }
        p.setPen(Qt::NoPen);
        if (bright)
            p.setPen(QPen(QColor(0, 0, 0, 170), 2));
        p.setBrush(!compact && now.second() % 2 ? tint(32) : light);
        for (int y : {128, 198})
            p.drawEllipse(QPoint(345, y), 10, 10);
        if (twelve) {
            if (bright && !compact)
                p.setPen(colors.muted);
            else
                p.setPen(light);
            if (compact) {
                f.setPixelSize(28);
                p.setFont(f);
            }
            p.drawText(632, 168, now.hour() < 12 ? "AM" : "PM");
        }
    }
};
