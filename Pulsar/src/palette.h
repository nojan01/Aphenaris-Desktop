#pragma once
#include <QtWidgets>
#include <cmath>

struct ClockColors {
    QColor top, bottom, housing, button, edge, muted, text;
    bool wood = false;
    bool frame = false;
    bool stars = false;
    QColor light{"#abed8b"};
    QColor tint;
    bool transparent = false;
};

inline ClockColors clockColors(const QString &variant) {
    if (variant == "pulsar") {
        ClockColors c{"#0d2843", "#100e2e", "#080e20", "#17273e", "#516582", "#c5e1f6", "#f0f8ff"};
        c.transparent = true;
        return c;
    }
    if (variant == "space")
        return {"#19133d", "#100d23", "#090817", "#211c3b", "#574a79",
                "#d0c8ef", "#f3edff", false,     false,     true};
    if (variant == "holz")
        return {"#29251f", "#141412", "#30231c", "#423128", "#a8805d", "#d3bba0", "#fff2df", true};
    if (variant == "graphit")
        return {"#22232a", "#101115", "#191a20", "#292b33", "#494c55", "#a9acb8", "#eceef5"};
    if (variant == "silber")
        return {"#44515e", "#25303b", "#a9b5bf", "#35424f", "#748596", "#d2dce7", "#f4f8fc"};
    if (variant == "nebel")
        return {"#414b49", "#232b2b", "#303937", "#424e4b", "#65716d", "#c0cdc6", "#f0f5f2"};
    return {"#183b40", "#0b2025", "#0b1c20", "#183b40", "#3e6268", "#a0bdc2", "#e4f3f4"};
}

inline const QList<QColor> neon{QColor("#abed8b"), QColor("#35efff"), QColor("#fff34d")};

inline ClockColors customColors(const QString &variant, int light, const QVariantMap &options) {
    auto c = clockColors(variant);
    c.light = neon.at(qBound(0, light, 2));
    QColor body(options.value(variant + "/body").toString()),
        glass(options.value(variant + "/glass").toString());
    if (body.isValid()) {
        c.wood = false;
        c.frame = true;
        c.housing = body;
        c.button = body.darker(215);
        c.edge = body.lightness() > 110 ? body.darker(125) : body.lighter(155);
        c.text = Qt::white;
    }
    if (glass.isValid()) {
        if (c.stars) {
            c.tint = glass;
            c.tint.setAlpha(78);
            return c;
        }
        c.top = glass;
        c.bottom = glass.darker(175);
        c.muted = qGray(glass.rgb()) > 145 ? QColor("#172027") : QColor("#dce4e6");
    }
    return c;
}

// A fixed grain keeps the walnut frame stable when the display repaints.
inline const QImage &walnut() {
    static const QImage grain = [] {
        QImage image(690, 354, QImage::Format_RGB32);
        QRandomGenerator noise(53);
        for (int y = 0; y < image.height(); ++y) {
            auto row = reinterpret_cast<QRgb *>(image.scanLine(y));
            for (int x = 0; x < image.width(); ++x) {
                double v = y + 3.1 * std::sin(x * .012 + y * .036) + 1.2 * std::sin(x * .031 - y * .09) +
                           8 * std::sin(x * .005 + y * .019);
                double line = std::sin(v * .84 + .7 * std::sin(v * .23));
                double n = 9 * std::sin(v * .19) + 5 * line + 3 * std::sin(v * 3.4) + noise.bounded(11) - 5 -
                           13 * std::pow((1 + line) * .5, 8);
                double light = 1.05 - .17 * y / 354. + .06 * std::sin(x * .017);
                row[x] = qRgb(int(124 * light + n), int(76 * light + .76 * n), int(46 * light + .52 * n));
            }
        }
        return image;
    }();
    return grain;
}
