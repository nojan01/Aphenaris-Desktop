#pragma once
#include <QtWidgets>
#include <cmath>

namespace space {
// Cache the sky once. Even a partial repaint of the colon sees the same stars.
inline const QImage &sky() {
    static const QImage image = [] {
        QImage img(1380, 560, QImage::Format_RGB32);
        QRandomGenerator random(4517);
        std::array<double, 65536> field{};
        for (auto &v : field)
            v = random.generateDouble() - .5;
        auto noise = [&](double x, double y) {
            int i = int(std::floor(x)), j = int(std::floor(y));
            auto at = [&](int a, int b) { return field[(a & 255) + 256 * (b & 255)]; };
            auto smooth = [](double t) { return t * t * (3 - 2 * t); };
            double u = smooth(x - i), v = smooth(y - j);
            return (1 - v) * ((1 - u) * at(i, j) + u * at(i + 1, j)) +
                   v * ((1 - u) * at(i, j + 1) + u * at(i + 1, j + 1));
        };
        auto cloud = [&](double x, double y) {
            double value = 0, amp = 1;
            for (int i = 0; i < 7; i++) {
                value += amp * noise(x, y);
                double nx = 1.72 * x + 1.14 * y;
                y = 1.72 * y - 1.14 * x;
                x = nx;
                amp *= .56;
            }
            return value;
        };
        for (int j = 0; j < img.height(); j++) {
            auto row = reinterpret_cast<QRgb *>(img.scanLine(j));
            for (int i = 0; i < img.width(); i++) {
                double x = i * .5, y = j * .5;
                double n = cloud(x / 90, y / 80);
                double m = cloud(x / 49 + n, y / 38 + n);
                double d = y - 248 + .36 * x + 54 * n + 18 * m;
                double pink = std::exp(-std::pow((x - 432) / 122, 2));
                double mist = std::exp(-d * d / 8000) * qBound(.05, .52 + n * .48 + m * .64, 1.3);
                double filament = std::exp(-std::abs(d + 12 * m) / 13) * (.48 + .42 * m);
                double lum = (mist + filament) * (1.03 + .24 * std::sin(.014 * x));
                double haze = std::exp(-std::pow((x - 275) / 250, 2) - std::pow((y - 102) / 160, 2));
                row[i] = qRgb(qBound(0, int(6 + 17 * haze + lum * (81 + 93 * pink)), 255),
                              qBound(0, int(6 + 10 * haze + lum * (69 + 18 * pink)), 255),
                              qBound(0, int(18 + 38 * haze + lum * 158), 255));
            }
        }
        QPainter p(&img);
        p.scale(2, 2);
        p.setRenderHint(QPainter::Antialiasing);
        for (int i = 0; i < 3900; i++) {
            double x = random.generateDouble() * 690, y = random.generateDouble() * 280;
            double r = .17 + .78 * std::pow(random.generateDouble(), 6);
            p.setPen(Qt::NoPen);
            p.setBrush(QColor(225, 227, 255, random.bounded(65, 235)));
            p.drawEllipse(QPointF(x, y), r, r);
        }
        for (const auto &star : {QPointF(54, 75), QPointF(169, 203), QPointF(353, 91), QPointF(491, 56),
                                 QPointF(642, 184), QPointF(294, 252)}) {
            QRadialGradient glow(star, 12);
            glow.setColorAt(0, Qt::white);
            glow.setColorAt(.10, QColor(200, 201, 255, 151));
            glow.setColorAt(.32, QColor(172, 168, 255, 40));
            glow.setColorAt(1, Qt::transparent);
            p.setBrush(glow);
            p.setPen(Qt::NoPen);
            p.drawEllipse(star, 12, 12);
            p.setBrush(Qt::white);
            p.drawEllipse(star, 1.15, 1.15);
            p.setPen(QPen(QColor(240, 232, 255, 190), .65));
            p.drawLine(star - QPointF(0, 7), star + QPointF(0, 7));
            p.drawLine(star - QPointF(5, 0), star + QPointF(5, 0));
        }
        QLinearGradient veil(0, 0, 0, 280);
        veil.setColorAt(0, QColor(5, 4, 22, 120));
        veil.setColorAt(.24, QColor(5, 4, 22, 25));
        veil.setColorAt(.54, QColor(5, 4, 22, 132));
        veil.setColorAt(1, QColor(5, 4, 22, 55));
        p.fillRect(QRect(0, 0, 690, 280), veil);
        QPointF center(622, 40);
        QRadialGradient rim(center, 39);
        rim.setColorAt(0, QColor("#070618"));
        rim.setColorAt(.62, QColor("#070618"));
        rim.setColorAt(.64, QColor(181, 150, 255, 150));
        rim.setColorAt(1, Qt::transparent);
        p.setPen(Qt::NoPen);
        p.setBrush(rim);
        p.drawEllipse(center, 39, 39);
        QRadialGradient planet(center + QPointF(8, -6), 35);
        planet.setColorAt(0, QColor("#060515"));
        planet.setColorAt(.79, QColor("#16112c"));
        planet.setColorAt(.96, QColor("#7258a0"));
        planet.setColorAt(1, QColor("#ffe6ff"));
        p.setBrush(planet);
        p.drawEllipse(center, 25, 25);
        p.end();
        return img;
    }();
    return image;
}
} // namespace space
