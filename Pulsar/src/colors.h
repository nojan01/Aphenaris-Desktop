#pragma once
#include "alarm.h"
#include "face.h"

class ColorPanel : public QWidget {
    bool en;
    QVariantMap overrides;
    QComboBox *theme = new QComboBox(this);
    QButtonGroup *lights = new QButtonGroup(this);
    QPushButton *body = new QPushButton(this), *glass = new QPushButton(this);
    Face *preview = new Face(this);
    QString variant() const { return themes.at(theme->currentIndex()); }
    QString key(bool housing) const { return variant() + (housing ? "/body" : "/glass"); }
    void redraw() {
        auto c = customColors(variant(), lights->checkedId(), overrides);
        preview->colors = c;
        preview->update();
        for (auto b : {body, glass}) {
            const auto color = b == body ? c.housing : (c.tint.isValid() ? c.tint : c.top);
            QPixmap chip(28, 18);
            chip.fill(color);
            if (b == body && c.wood)
                chip = QPixmap::fromImage(walnut().copy(0, 0, 28, 18));
            b->setIcon(QIcon(chip));
            b->setIconSize(chip.size());
            b->setText(b == body && c.wood ? (en ? "Walnut" : "Nussbaum") : color.name().toUpper());
        }
        update();
    }
    void pick(bool housing) {
        auto k = key(housing);
        const auto before = overrides;
        const auto c = preview->colors;
        QTranslator translation;
        if (!en && translation.load("qtbase_de", QLibraryInfo::path(QLibraryInfo::TranslationsPath)))
            qApp->installTranslator(&translation);
        QColorDialog picker(housing ? c.housing : (c.tint.isValid() ? QColor(c.tint.name()) : c.top), this);
        picker.setOption(QColorDialog::DontUseNativeDialog);
        picker.setWindowTitle(housing ? (en ? "Housing" : "Gehäuse") : (en ? "Display" : "Display"));
        connect(&picker, &QColorDialog::currentColorChanged, this, [&](QColor value) {
            overrides[k] = value.name();
            redraw();
        });
        if (picker.exec() == QDialog::Accepted)
            overrides[k] = picker.selectedColor().name();
        else
            overrides = before;
        redraw();
    }
    void paintEvent(QPaintEvent *) override {
        QPainter p(this);
        auto r = preview->geometry().adjusted(-9, -9, 9, 9);
        if (preview->colors.wood)
            p.drawImage(r, walnut());
        else
            p.fillRect(r, preview->colors.housing);
    }

  public:
    ColorPanel(const QSettings &prefs, bool english)
        : en(english), overrides(prefs.value("customColors").toMap()) {
        auto layout = new QVBoxLayout(this);
        layout->setContentsMargins(18, 18, 18, 12);
        preview->setFixedSize(345, 140);
        preview->setAttribute(Qt::WA_TransparentForMouseEvents);
        preview->english = en;
        preview->twelve = prefs.value("twelve").toBool();
        preview->tick(QDateTime(QDate::currentDate(), QTime(10, 25)));
        layout->addWidget(preview, 0, Qt::AlignCenter);
        layout->addSpacing(14);
        auto form = new QFormLayout;
        layout->addLayout(form);
        theme->setObjectName("theme");
        theme->addItems(en ? QStringList{"Fog", "Graphite", "Wood", "Silver", "Teal", "Space", "Pulsar · Transparent"}
                           : QStringList{"Nebel", "Graphit", "Holz", "Silber", "Petrol", "Space", "Pulsar · Transparent"});
        theme->setCurrentIndex(qMax(0, int(themes.indexOf(prefs.value("variant", "pulsar").toString()))));
        form->addRow(en ? "Theme" : "Farbschema", theme);
        auto options = new QHBoxLayout;
        const QStringList labels =
            en ? QStringList{"Green", "Cyan", "Yellow"} : QStringList{"Grün", "Cyan", "Gelb"};
        for (int i = 0; i < 3; i++) {
            auto b = new QPushButton(labels[i], this);
            b->setObjectName("light" + QString::number(i));
            b->setCheckable(true);
            b->setAutoDefault(false);
            b->setStyleSheet(
                QString(
                    "QPushButton {color:%1;background:#192126; border:2px solid #394348; border-radius:6px; "
                    "padding:6px; font-weight:bold;} QPushButton:checked "
                    "{background:%1;color:#121820;border-color:%1;} QPushButton:focus{border-color:white;}")
                    .arg(neon[i].name()));
            lights->addButton(b, i);
            options->addWidget(b);
        }
        lights->button(qBound(0, prefs.value("light", 1).toInt(), 2))->setChecked(true);
        form->addRow(en ? "Neon light" : "Leuchtfarbe", options);
        for (auto b : {body, glass}) {
            bool housing = b == body;
            auto row = new QHBoxLayout;
            b->setObjectName(housing ? "housing" : "glass");
            b->setAutoDefault(false);
            auto clear = new QPushButton(en ? "Reset" : "Zurücksetzen", this);
            clear->setAutoDefault(false);
            row->addWidget(b, 1);
            row->addWidget(clear);
            form->addRow(housing ? (en ? "Housing" : "Gehäuse") : "Display", row);
            connect(b, &QPushButton::clicked, this, [this, housing] { pick(housing); });
            connect(clear, &QPushButton::clicked, this, [this, housing] {
                overrides.remove(key(housing));
                redraw();
            });
        }
        connect(theme, &QComboBox::currentIndexChanged, this, [this] { redraw(); });
        connect(lights, &QButtonGroup::idClicked, this, [this] { redraw(); });
        redraw();
    }
    void save(QSettings &prefs) const {
        prefs.setValue("variant", variant());
        prefs.setValue("customColors", overrides);
        prefs.setValue("light", lights->checkedId());
    }
};
