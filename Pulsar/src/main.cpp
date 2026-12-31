#include "audio.h"
#include "colors.h"
#include "desktop.h"
#include "face.h"
#include "prompt.h"
#include "ring.h"
#include <QLocalServer>
#include <QLocalSocket>

class Clock : public QWidget {
    QSettings prefs{"WeckPilotQt", "WeckPilot"};
    QList<Alarm> alarms;
    Face *face = new Face(this);
    QPushButton *addBtn = new QPushButton("+", this), *next = new QPushButton(this),
                *settings = new QPushButton(this), *hideBtn = new QPushButton("⌄", this),
                *quitBtn = new QPushButton("×", this);
    QLabel *manageTitle = new QLabel(next), *nextTime = new QLabel(next);
    QGraphicsOpacityEffect *dim = new QGraphicsOpacityEffect(this);
    QTimer ticker;
    QSystemTrayIcon tray;
    QMenu menu;
    QAction *openAction, *quitAction;
    Inhibitor inhibit;
    Audio audio;
    bool testing, ringing = false;
    QPointer<QDialog> trialDialog;
    QPointer<Audio> previewAudio;
    QString lastWake;
    const QList<int> sizes{50, 75, 100, 125};
    QString t(const char *de, const char *en) const {
        if (centralLanguage()=="custom") {
            auto text=velLanguage().value("translations").toObject().value(QString::fromUtf8(de)).toString();
            if (!text.isEmpty()) return text;
        }
        return QString::fromUtf8(face->english ? en : de);
    }
    QStringList days() const {
        return face->english ? QStringList{"Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"}
                             : QStringList{"Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"};
    }
    const Alarm *first() const {
        const Alarm *best = nullptr;
        for (const auto &a : alarms)
            if (a.next().isValid() && (!best || a.next() < best->next()))
                best = &a;
        return best;
    }
    QString repeatText(const Alarm &a) const {
        QStringList selected;
        for (int i = 0; i < 7; i++)
            if (a.days & (1 << i))
                selected << days()[i];
        return a.once ? t("Einmalig", "Once") : selected.join(" ");
    }
    bool canPosition() const { return QGuiApplication::platformName() == "xcb"; }

    QTimer dragWindow, placement;
    QString positionKey(QScreen *monitor) const {
        const auto size = monitor->geometry().size();
        return QString("positions/%1/%2x%3")
            .arg(QString::fromLatin1(monitor->name().toUtf8().toHex()))
            .arg(size.width()).arg(size.height());
    }

    void rememberPosition() {
        if (!canPosition() || !isVisible() || isMinimized() || !prefs.value("rememberPosition").toBool())
            return;
        auto *monitor = QGuiApplication::screenAt(frameGeometry().center());
        if (!monitor) return;
        const QPoint offset = pos() - monitor->geometry().topLeft();
        prefs.setValue(positionKey(monitor), offset);
        prefs.setValue("monitor", monitor->name());
        prefs.setValue("offset", pos() - monitor->availableGeometry().topLeft());
        prefs.setValue("lastOffset", offset);
        prefs.setValue("lastSize", monitor->geometry().size());
    }

    void beginDrag() {
        placement.stop();
        dragWindow.start(1500);
    }

    void moveEvent(QMoveEvent *event) override {
        QWidget::moveEvent(event);
        // Ignore placements by the window manager during login and monitor changes.
        if (dragWindow.isActive()) {
            dragWindow.start();
            rememberPosition();
        }
    }

    void restorePosition() {
        if (!canPosition() || dragWindow.isActive() || !prefs.value("rememberPosition").toBool() ||
            !prefs.contains("offset"))
            return;
        auto *monitor = QGuiApplication::primaryScreen();
        for (auto *candidate : QGuiApplication::screens())
            if (candidate->name() == prefs.value("monitor").toString()) {
                monitor = candidate;
                break;
            }
        if (!monitor) return;
        const QRect area = monitor->availableGeometry();
        const QRect full = monitor->geometry();
        const QString key = positionKey(monitor);
        QPoint target = area.topLeft() + prefs.value("offset").toPoint();
        if (prefs.contains(key)) {
            target = full.topLeft() + prefs.value(key).toPoint();
        } else if (prefs.contains("lastSize")) {
            const QSize previous = prefs.value("lastSize").toSize();
            auto offset = prefs.value("lastOffset").toPoint();
            // Preserve the nearer edge on a display without a saved position.
            if (2 * offset.x() + width() > previous.width())
                offset.rx() += full.width() - previous.width();
            if (2 * offset.y() + height() > previous.height())
                offset.ry() += full.height() - previous.height();
            target = full.topLeft() + offset;
        }
        target.setX(qBound(area.x(), target.x(), area.x() + qMax(0, area.width() - width())));
        target.setY(qBound(area.y(), target.y(), area.y() + qMax(0, area.height() - height())));
        if (pos() != target) move(target);
    }

    void showEvent(QShowEvent *event) override {
        QWidget::showEvent(event);
        if (canPosition() && prefs.value("rememberPosition").toBool())
            placement.start(250);
    }

    void hideEvent(QHideEvent *event) override {
        dragWindow.stop();
        placement.stop();
        prefs.sync();
        QWidget::hideEvent(event);
    }

    void paintEvent(QPaintEvent *) override {
        QPainter p(this);
        auto &c = face->colors;
        if (c.transparent) {
            // Clear previous frames so opacity cannot accumulate on a partial repaint.
            p.setCompositionMode(QPainter::CompositionMode_Source);
            p.fillRect(rect(), Qt::transparent);
            p.setRenderHint(QPainter::Antialiasing);
            const double scale = width() / 690.;
            QPainterPath outline;
            outline.addRoundedRect(QRectF(rect()).adjusted(.7,.7,-.7,-.7), 18*scale, 18*scale);
            QColor body=c.housing;
            body.setAlpha(183);
            p.fillPath(outline, body);
            p.setClipPath(outline);
            QColor sky=c.top, base=c.bottom;
            sky.setAlpha(92);
            base.setAlpha(144);
            QLinearGradient glass(0,0,width()*.38,face->height());
            glass.setColorAt(0,sky);
            glass.setColorAt(1,base);
            p.fillRect(face->geometry(),glass);
            p.setClipping(false);
            p.setCompositionMode(QPainter::CompositionMode_SourceOver);
            p.setPen(QPen(QColor(160,218,255,90),1.2));
            p.drawPath(outline);
            return;
        }
        if (!c.wood) {
            p.fillRect(rect(), c.housing);
            p.fillRect(face->geometry(), Qt::black);
            return;
        }
        p.setRenderHint(QPainter::SmoothPixmapTransform);
        p.drawImage(rect(), walnut());
        p.fillRect(face->geometry(), Qt::black);
        p.setPen(QColor("#bc8d63"));
        p.drawRect(face->geometry().adjusted(-2, -2, 1, 1));
        p.setPen(QColor("#20160f"));
        p.drawRect(face->geometry().adjusted(-1, -1, 0, 0));
    }
    void scale(int percent) {
        const double s = percent / 100.;
        bool remap = isVisible() && width() != qRound(690 * s) &&
                     QGuiApplication::platformName().startsWith("wayland");
        if (remap)
            hide();
        setFixedSize(qRound(690 * s), qRound(354 * s));
        int inset = (face->colors.wood || face->colors.frame) ? qRound(12 * s) : 0;
        face->setGeometry(inset, inset, width() - 2 * inset, qRound(280 * s) - inset);
        update();
        auto place = [s](QPushButton *b, int x, int w) {
            b->setGeometry(qRound(x * s), qRound(295 * s), qRound(w * s), qRound(44 * s));
            QFont f = b->font();
            f.setPixelSize(qRound(16 * s));
            b->setFont(f);
        };
        place(next, 18, 288);
        next->setGeometry(qRound(18 * s), qRound(289 * s), qRound(288 * s), qRound(56 * s));
        for (auto line : {manageTitle, nextTime}) {
            bool title = line == manageTitle;
            line->setGeometry(0, qRound((title ? 4 : 24) * s), next->width(), qRound((title ? 21 : 28) * s));
            QFont f = next->font();
            f.setPixelSize(qRound((title ? 14 : 18) * s));
            f.setBold(!title);
            line->setFont(f);
        }
        place(addBtn, 318, 48);
        place(settings, 378, 174);
        place(hideBtn, 564, 48);
        place(quitBtn, 624, 48);
        if (remap)
            show();
    }
    void appearance() {
        face->english = useEnglish(prefs);
        face->twelve = prefs.value("twelve", false).toBool();
        face->colors = customColors(prefs.value("variant", "pulsar").toString(),
                                    prefs.value("light", 1).toInt(), prefs.value("customColors").toMap());
        const auto &c = face->colors;
        setStyleSheet(
            QString("#clock > QPushButton {color:%1; background:%2; border:1px solid %3; border-radius:8px;}"
                    "#clock > QPushButton#next {background:%4;}")
                .arg(c.text.name(), c.button.name(), c.edge.name(),
                     c.bottom.darker(qGray(c.bottom.rgb()) > 95 ? 175 : 100).name()));
        manageTitle->setStyleSheet(QString("background:transparent;color:%1;")
                                       .arg(qGray(c.top.rgb()) > 145 ? "#edf3f4" : c.muted.name()));
        nextTime->setStyleSheet(QString("background:transparent;color:%1;").arg(c.light.name()));
        addBtn->setToolTip(t("Wecker hinzufügen", "Add alarm"));
        settings->setText(t("Einstellungen", "Settings"));
        hideBtn->setToolTip(t("Ausblenden · Erneut starten zum Anzeigen", "Hide · Launch again to show"));
        quitBtn->setToolTip(t("Aphenaris Pulsar beenden", "Quit Aphenaris Pulsar"));
        quitBtn->setAccessibleName(quitBtn->toolTip());
        hideBtn->setAccessibleName(t("Ausblenden", "Hide"));
        openAction->setText(t("Anzeigen", "Show"));
        quitAction->setText(t("Beenden", "Quit"));
        int s = prefs.value("scale", 100).toInt();
        scale(sizes.contains(s) ? s : 100);
        night();
        face->update();
    }
    void night() {
        auto from = prefs.value("from", QTime(22, 0)).toTime(), to = prefs.value("to", QTime(6, 0)).toTime();
        auto n = QTime::currentTime();
        bool dark =
            prefs.value("night").toBool() && (from < to ? (n >= from && n < to) : (n >= from || n < to));
        dim->setOpacity(!ringing && dark ? prefs.value("brightness", 20).toInt() / 100. : 1.);
    }
    void refresh(const Alarm *sounding = nullptr) {
        auto a = first();
        bool failed = false;
        if (!testing) {
            inhibit.enable(a && prefs.value("prevent").toBool());
            failed = prefs.value("share").toBool() && !publish(a, prefs.value("rtc").toBool());
        }
        if (sounding)
            a = sounding;
        QString title =
            alarms.isEmpty() ? t("Wecker hinzufügen", "Add alarm") : t("Wecker verwalten", "Manage alarms");
        if (failed)
            title.prepend("⚠ ");
        QString text = t("Kein aktiver Wecker", "No active alarm");
        if (a) {
            auto when = a->next().toLocalTime();
            text = days().at(when.date().dayOfWeek() - 1) + "  " +
                   when.toString(face->twelve ? "dd.MM.  ·  hh:mm AP" : "dd.MM.  ·  HH:mm");
        }
        if (sounding)
            title = t("Weckalarm", "Alarm");
        if (a && !a->label.isEmpty())
            title += "  ·  " + a->label;
        manageTitle->setText(
            manageTitle->fontMetrics().elidedText(title, Qt::ElideRight, manageTitle->width() - 12));
        nextTime->setText(text);
        next->setAccessibleName(title + ", " + text);
        QString tip = a && !a->label.isEmpty() ? text + "  ·  " + a->label : text;
        if (failed)
            tip += "\n" + t("Zeitplan nicht geschrieben", "Schedule not written");
        next->setToolTip(Qt::convertFromPlainText(tip));
    }
    void persistAlarms() {
        QJsonArray rows;
        for (const auto &a : alarms)
            rows.append(a.json());
        prefs.setValue("alarms", QJsonDocument(rows).toJson(QJsonDocument::Compact));
        prefs.sync();
        if (prefs.status() != QSettings::NoError)
            Prompt(this, t("Speichern fehlgeschlagen", "Save failed")).exec();
    }
    void store(const Alarm *sounding = nullptr) {
        persistAlarms();
        refresh(sounding);
    }
    void load() {
        alarms.clear();
        for (const auto &row : QJsonDocument::fromJson(prefs.value("alarms").toByteArray()).array()) {
            auto a = Alarm::read(row.toObject(), soundKeys());
            if (a.time.isValid() && a.days)
                alarms.append(a);
        }
        if (!prefs.contains("alarms") && prefs.value("due").toDateTime().isValid()) {
            Alarm a;
            a.due = prefs.value("due").toDateTime();
            a.time = a.due.time();
            a.label = prefs.value("label").toString();
            a.snooze = 5;
            alarms.append(a);
        }
        const auto cutoff = prefs.value("AphenarisRecovery/cutoff").toLongLong();
        if (cutoff > 0) {
            const auto restoredAt = QDateTime::fromMSecsSinceEpoch(cutoff);
            for (auto &a : alarms)
                a.fired(restoredAt);
            prefs.remove("AphenarisRecovery/cutoff");
            persistAlarms();
        }
    }
    void testSound(QWidget *parent, const Alarm &a) {
        QDialog dialog(parent, Qt::Dialog | Qt::FramelessWindowHint);
        dialog.setWindowTitle(t("Testalarm", "Test alarm"));
        dialog.setMinimumWidth(360);
        QVBoxLayout layout(&dialog);
        layout.setContentsMargins(22, 18, 22, 18);
        QLabel heading(t("Testalarm", "Test alarm"));
        auto f = heading.font();
        f.setBold(true);
        f.setPointSize(14);
        heading.setFont(f);
        QLabel source(a.audioFile.isEmpty() ? t("Eingebauter Klang", "Built-in sound")
                                            : QFileInfo(a.audioFile).fileName());
        source.setTextFormat(Qt::PlainText);
        source.setWordWrap(true);
        QLabel output(t("Audioausgabe wird gesucht …", "Finding audio output…")), remaining;
        QPushButton stop(t("Test beenden", "Stop test"));
        layout.addWidget(&heading);
        layout.addWidget(&source);
        layout.addWidget(&output);
        layout.addWidget(&remaining);
        layout.addWidget(&stop);
        connect(&stop, &QPushButton::clicked, &dialog, &QDialog::reject);
        Audio test;
        test.output = [&](QString name) { output.setText(t("Ausgabe: ", "Output: ") + name); };
        test.fallback = [&] {
            source.setText(
                t("Datei nicht abspielbar · Ersatzton aktiv", "File unavailable · using built-in sound"));
        };
        QTimer timer;
        QElapsedTimer elapsed;
        elapsed.start();
        auto update = [&] {
            int seconds = a.playSeconds - int(elapsed.elapsed() / 1000);
            if (a.playSeconds && seconds <= 0) {
                dialog.accept();
                return;
            }
            remaining.setText(QString::number(a.volume) + " %   ·   " +
                              (a.playSeconds ? QTime(0, 0).addSecs(seconds).toString("HH:mm:ss")
                                             : t("Bis zum Stoppen", "Until stopped")));
        };
        connect(&timer, &QTimer::timeout, &dialog, update);
        update();
        timer.start(100);
        test.failed = [&] {
            timer.stop();
            output.setText(t("Keine Audioausgabe verfügbar", "No audio output available"));
            remaining.setText("PipeWire / PulseAudio / ALSA");
        };
        connect(&dialog, &QDialog::finished, &dialog, [&] { test.stop(); });
        if (!testing)
            test.play(a);

        trialDialog = &dialog;
        dialog.exec();
        test.stop();
    }
    void edit(int index = -1) {
        Alarm a;
        if (index >= 0)
            a = alarms.at(index);
        QDialog d(QApplication::activeModalWidget() ? QApplication::activeModalWidget() : this);
        d.setWindowTitle(index < 0 ? t("Wecker hinzufügen", "Add alarm")
                                   : t("Wecker bearbeiten", "Edit alarm"));
        QFormLayout form(&d);
        QTimeEdit time(a.time);
        time.setDisplayFormat(face->twelve ? "hh:mm AP" : "HH:mm");
        QLineEdit label(a.label);
        label.setMaxLength(120);
        QCheckBox once(t("Nur einmal", "Once only"));
        once.setChecked(a.once);
        QHBoxLayout weekdays;
        QList<QCheckBox *> boxes;
        for (int i = 0; i < 7; i++) {
            auto box = new QCheckBox(days()[i], &d);
            box->setChecked(a.days & (1 << i));
            weekdays.addWidget(box);
            boxes.append(box);
        }
        QComboBox sound;
        const QStringList german{
            "Sanfter Morgen", "Vogelgezwitscher",  "Meeresrauschen",     "Windspiel",    "Sanftes Klavier",
            "Zen-Glocken",    "Digitaler Piepton", "Klassischer Wecker", "Hahnenschrei", "Harfe"};
        for (const auto &tone : tones)
            sound.addItem(face->english ? tone.name : german.at(sound.count()));
        const int custom = sound.count();
        sound.addItem(t("Eigene Datei", "Custom file"));
        sound.setCurrentIndex(a.audioFile.isEmpty() ? a.tone : custom);
        QString path = a.audioFile;
        QPushButton choose(t("Datei wählen …", "Choose file…"));
        QLabel filename;
        filename.setTextFormat(Qt::PlainText);
        QHBoxLayout files;
        files.addWidget(&filename, 1);
        files.addWidget(&choose);
        auto updateFile = [&] {
            filename.setText(path.isEmpty() ? t("Keine Datei gewählt", "No file selected")
                                            : filename.fontMetrics().elidedText(QFileInfo(path).fileName(),
                                                                                Qt::ElideMiddle, 180));
            filename.setToolTip(path);
        };
        updateFile();
        QCheckBox unlimited(t("Bis zum Stoppen", "Until stopped"));
        unlimited.setChecked(!a.playSeconds);
        QTimeEdit duration(QTime(0, 0).addSecs(a.playSeconds ? a.playSeconds : 300));
        duration.setMinimumTime(QTime(0, 0, 1));
        duration.setDisplayFormat("HH:mm:ss");
        duration.setDisabled(unlimited.isChecked());
        duration.setToolTip(t("Stunden : Minuten : Sekunden", "Hours : minutes : seconds"));
        connect(&unlimited, &QCheckBox::toggled, &duration, &QWidget::setDisabled);
        QHBoxLayout playback;
        playback.addWidget(&duration);
        playback.addWidget(&unlimited);
        QPushButton preview(t("Anhören", "Preview"));
        QHBoxLayout sounds;
        sounds.addWidget(&sound);
        sounds.addWidget(&preview);
        QSpinBox volume;
        volume.setRange(0, 100);
        volume.setSuffix(" %");
        volume.setValue(a.volume);
        QCheckBox fade(t("Langsam lauter werden (bis zu 30 s)", "Fade in (up to 30 s)"));
        fade.setChecked(a.fade);
        QSpinBox nap;
        nap.setRange(0, 30);
        nap.setSpecialValueText(t("Aus", "Off"));
        nap.setSuffix(" min");
        nap.setValue(a.snooze);
        form.addRow(t("Weckzeit", "Time"), &time);
        form.addRow(t("Name", "Label"), &label);
        form.addRow(&once);
        form.addRow(&weekdays);
        form.addRow(t("Klang", "Sound"), &sounds);
        form.addRow(t("Audiodatei", "Audio file"), &files);
        form.addRow(t("Abspieldauer", "Play duration"), &playback);
        form.addRow(t("Lautstärke", "Volume"), &volume);
        form.addRow(&fade);
        form.addRow(t("Schlummern", "Snooze"), &nap);
        QDialogButtonBox buttons;
        buttons.addButton(t("Abbrechen", "Cancel"), QDialogButtonBox::RejectRole);
        buttons.addButton(t("Speichern", "Save"), QDialogButtonBox::AcceptRole);
        form.addRow(&buttons);
        QPushButton trial(t("Testalarm starten", "Start test alarm"));
        buttons.addButton(&trial, QDialogButtonBox::ActionRole);
        Audio sample;
        previewAudio = &sample;
        auto selectFile = [&] {
            sample.stop();
            auto selected = QFileDialog::getOpenFileName(
                &d, t("Weckton auswählen", "Select alarm sound"),
                path.isEmpty() ? QStandardPaths::writableLocation(QStandardPaths::MusicLocation) : path,
                "MP3 / WAV (*.mp3 *.wav *.MP3 *.WAV)");
            if (!selected.isEmpty()) {
                path = selected;
                sound.setCurrentIndex(custom);
                updateFile();
            }
        };
        connect(&choose, &QPushButton::clicked, &d, selectFile);
        connect(&sound, &QComboBox::activated, &d, [&](int i) {
            sample.stop();
            if (i == custom && path.isEmpty())
                selectFile();
        });
        auto readSound = [&] {
            if (sound.currentIndex() == custom && path.isEmpty()) {
                Prompt(&d, t("Bitte eine MP3- oder WAV-Datei wählen.", "Choose an MP3 or WAV file.")).exec();
                return false;
            }
            a.audioFile = sound.currentIndex() == custom ? path : QString();
            if (a.audioFile.isEmpty())
                a.tone = sound.currentIndex();
            a.volume = volume.value();
            a.playSeconds = unlimited.isChecked() ? 0 : QTime(0, 0).secsTo(duration.time());
            a.fade = fade.isChecked();
            return true;
        };
        connect(&trial, &QPushButton::clicked, &d, [&] {
            if (!readSound())
                return;
            sample.stop();
            testSound(&d, a);
        });
        sample.fallback = [&] { preview.setText(t("Ersatzton", "Fallback")); };
        sample.failed = [&] { preview.setText(t("Audiofehler", "Audio error")); };
        connect(&preview, &QPushButton::clicked, &d, [&] {
            if (!readSound())
                return;
            preview.setText(t("Anhören", "Preview"));
            sample.play(a, true);
        });
        connect(&buttons, &QDialogButtonBox::rejected, &d, &QDialog::reject);
        connect(&buttons, &QDialogButtonBox::accepted, &d, [&] {
            if (!readSound())
                return;
            a.days = 0;
            for (int i = 0; i < 7; i++)
                if (boxes[i]->isChecked())
                    a.days |= 1 << i;
            if (!a.days) {
                Prompt(&d, t("Wochentag auswählen", "Select a weekday")).exec();
                return;
            }
            d.accept();
        });
        if (!d.exec())
            return;
        a.time = QTime(time.time().hour(), time.time().minute());
        a.label = label.text().trimmed();
        a.once = once.isChecked();
        a.fade = fade.isChecked();

        a.snooze = nap.value();
        a.enabled = true;
        a.nap = {};
        a.plan(QDateTime::currentDateTime());
        if (index >= 0)
            alarms[index] = a;
        else
            alarms.append(a);
        store();
    }
    void manage() {
        QDialog d(this);
        d.setWindowTitle(t("Wecker", "Alarms"));
        QVBoxLayout layout(&d);
        QListWidget list;
        list.setMinimumSize(440, 180);
        layout.addWidget(&list);
        QHBoxLayout actions;
        layout.addLayout(&actions);
        QPushButton add(t("+ Hinzufügen", "+ Add")), change(t("Bearbeiten", "Edit")),
            del(t("Löschen", "Delete")), close(t("Schließen", "Close"));
        for (auto b : {&add, &change, &del, &close})
            actions.addWidget(b);
        auto fill = [&] {
            int row = list.currentRow();
            QSignalBlocker block(list);
            list.clear();
            for (const auto &a : alarms) {
                auto item = new QListWidgetItem(
                    a.time.toString(face->twelve ? "hh:mm AP" : "HH:mm") + "    " + a.label + "\n" +
                        repeatText(a) +
                        (a.nap.isValid() ? "  ·  " + t("Schlummern", "Snooze") + " " + a.nap.toString("HH:mm")
                                         : ""),
                    &list);
                item->setCheckState(a.next().isValid() ? Qt::Checked : Qt::Unchecked);
            }
            if (!alarms.isEmpty())
                list.setCurrentRow(qBound(0, row, int(alarms.size() - 1)));
            change.setEnabled(!alarms.isEmpty());
            del.setEnabled(!alarms.isEmpty());
        };
        fill();
        connect(&list, &QListWidget::itemChanged, &d, [&](QListWidgetItem *item) {
            auto &a = alarms[list.row(item)];
            a.enabled = item->checkState() == Qt::Checked;
            a.nap = {};
            a.plan(QDateTime::currentDateTime());
            store();
        });
        connect(&add, &QPushButton::clicked, &d, [&] {
            edit();
            fill();
        });
        connect(&change, &QPushButton::clicked, &d, [&] {
            if (list.currentRow() >= 0)
                edit(list.currentRow());
            fill();
        });
        connect(&list, &QListWidget::itemDoubleClicked, &change, &QPushButton::click);
        connect(&del, &QPushButton::clicked, &d, [&] {
            int row = list.currentRow();
            if (row < 0)
                return;
            const auto &a = alarms.at(row);
            Prompt question(&d, t("Wecker löschen?", "Delete alarm?"),
                            a.time.toString(face->twelve ? "hh:mm AP" : "HH:mm") + "   ·   " +
                                (a.label.isEmpty() ? repeatText(a) : a.label),
                            t("Löschen", "Delete"), t("Abbrechen", "Cancel"), true);
            if (question.exec() == QDialog::Accepted) {
                alarms.removeAt(row);
                store();
                fill();
            }
        });
        connect(&close, &QPushButton::clicked, &d, &QDialog::accept);
        connect(&ticker, &QTimer::timeout, &d, [&] {
            if (!ringing && list.count() == alarms.size()) {
                for (int i = 0; i < list.count(); i++)
                    if ((list.item(i)->checkState() == Qt::Checked) != alarms[i].next().isValid()) {
                        fill();
                        break;
                    }
            }
        });
        d.exec();
    }
    bool importOld(QWidget *parent) {
        QProcess reader;
        reader.start("/usr/bin/python3", {"-I", dataDir() + "/import.py"});
        if (!reader.waitForFinished(4000) || reader.exitCode() != 0) {
            Prompt(parent,
                   t("Keine lesbaren Daten der Linux-Version gefunden.", "No readable Linux app data found."))
                .exec();
            return false;
        }
        auto data = QJsonDocument::fromJson(reader.readAllStandardOutput()).object();
        if (!data["alarms"].isArray())
            return false;
        QList<Alarm> imported;
        QStringList summary;
        QSet<QString> ids;
        for (const auto &a : alarms)
            ids.insert(a.id);
        for (const auto &v : data["alarms"].toArray()) {
            auto a = Alarm::read(v.toObject(), soundKeys(), true);
            if (!a.time.isValid() || !a.days || ids.contains(a.id))
                continue;
            ids.insert(a.id);
            imported.append(a);
            summary << a.time.toString("HH:mm") + "  " + a.label + "  " + repeatText(a);
        }
        Prompt confirm(parent,
                       t("%1 neue Wecker und Anzeigeeinstellungen übernehmen?",
                         "Import %1 new alarms and display settings?")
                           .arg(imported.size()),
                       t("Energieoptionen bleiben unverändert.", "Power options stay unchanged.") + "\n" +
                           summary.join("\n"),
                       t("Importieren", "Import"), t("Abbrechen", "Cancel"));
        if (testing)
            QTimer::singleShot(100, confirm.action, &QPushButton::click);
        if (!confirm.exec())
            return false;
        prefs.sync();
        if (QFile::exists(prefs.fileName()) &&
            !QFile::copy(prefs.fileName(), prefs.fileName() + "." +
                                               QString::number(QDateTime::currentMSecsSinceEpoch()) +
                                               ".bak")) {
            Prompt(parent, t("Sicherung fehlgeschlagen", "Backup failed")).exec();
            return false;
        }
        for (auto k : {"scale", "variant", "language", "twelve"})
            prefs.setValue(k, data[k].toVariant());
        auto night = data["night"].toObject();
        prefs.setValue("night", night["enabled"].toBool());
        prefs.setValue("brightness", qBound(5, night["brightness"].toInt(20), 100));
        for (auto k : {"autoStartTime", "autoEndTime"}) {
            auto time = QTime::fromString(night[k].toString(), "HH:mm");
            if (time.isValid())
                prefs.setValue(QString(k) == "autoStartTime" ? "from" : "to", time);
        }
        alarms.append(imported);
        store();
        return true;
    }
    void configure() {
        QDialog d(this);
        d.setWindowTitle(t("Einstellungen", "Settings"));
        QVBoxLayout layout(&d);
        QTabWidget tabs;
        layout.addWidget(&tabs);
        QWidget display, system;
        tabs.addTab(&display, t("Anzeige", "Display"));
        ColorPanel colors(prefs, face->english);
        tabs.addTab(&colors, t("Farben", "Colors"));
        tabs.addTab(&system, t("System && Energie", "System and power"));
        QFormLayout form(&display), power(&system);
        QComboBox size, lang;
        for (int s : sizes)
            size.addItem(QString::number(s) + " %", s);
        size.setCurrentIndex(qMax(0, int(sizes.indexOf(prefs.value("scale", 100).toInt()))));
        lang.addItem("System", "auto");
        lang.addItem("Deutsch", "de");
        lang.addItem("English", "en");
        lang.setCurrentIndex(qMax(0, lang.findData(prefs.value("language", "auto"))));
        if (!centralLanguage().isEmpty()) {
            lang.addItem("Aphenaris Control", "central");
            lang.setCurrentIndex(lang.count()-1);
            lang.setEnabled(false);
        }
        QCheckBox format(t("12-Stunden-Anzeige", "12-hour clock")), nightMode(t("Nachtmodus", "Night mode"));
        format.setChecked(face->twelve);
        nightMode.setChecked(prefs.value("night").toBool());
        QTimeEdit from(prefs.value("from", QTime(22, 0)).toTime()),
            to(prefs.value("to", QTime(6, 0)).toTime());
        from.setDisplayFormat("HH:mm");
        to.setDisplayFormat("HH:mm");
        QSpinBox brightness;
        brightness.setRange(5, 100);
        brightness.setSuffix(" %");
        brightness.setValue(prefs.value("brightness", 20).toInt());
        form.addRow(t("Sprache", "Language"), &lang);

        form.addRow(t("Größe", "Size"), &size);
        form.addRow(&format);
        QCheckBox remember(t("Letzte Fensterposition merken", "Remember last window position"));
        remember.setChecked(prefs.value("rememberPosition").toBool());
        form.addRow(&remember);
        QLabel positionHint;
        positionHint.setWordWrap(true);
        if (!canPosition()) {
            bool available = QGuiApplication::platformName().startsWith("wayland") &&
                             !qEnvironmentVariableIsEmpty("DISPLAY");
            remember.setEnabled(available || remember.isChecked());
            positionHint.setText(available ? t("Nach dem Aktivieren Aphenaris Pulsar neu starten und die Uhr an die "
                                               "gewünschte Stelle ziehen. Die App verwendet dann XWayland.",
                                               "After enabling, restart Aphenaris Pulsar and drag the clock into "
                                               "place. The app will use XWayland.")
                                           : t("Fensterposition erfordert X11 oder XWayland.",
                                               "Window positioning requires X11 or XWayland."));
            form.addRow(&positionHint);
        }
        form.addRow(&nightMode);
        form.addRow(t("Von", "From"), &from);
        form.addRow(t("Bis", "Until"), &to);
        form.addRow(t("Helligkeit", "Brightness"), &brightness);
        QComboBox autostart;
        const int initialStartup = startupMode();
        autostart.addItems({t("Nicht starten", "Do not start"),
                            t("Im Hintergrund starten", "Start in background"),
                            t("Auf dem Desktop anzeigen", "Show on desktop")});
        autostart.setEnabled(initialStartup >= 0);
        QCheckBox prevent(t("Bei aktivem Wecker Standby verhindern", "Prevent sleep while armed"));
        QCheckBox share(t("Desklet-Zeitplan schreiben", "Write desklet schedule"));
        QCheckBox rtc(t("Rechner per Wake-Helper aufwecken", "Wake the computer via wake helper"));
        autostart.setCurrentIndex(initialStartup);
        prevent.setChecked(prefs.value("prevent").toBool());
        share.setChecked(prefs.value("share").toBool());
        rtc.setChecked(prefs.value("rtc").toBool() && helperInstalled());
        power.addRow(t("Bei Anmeldung", "At login"), &autostart);
        power.addRow(&prevent);
        QLabel status(inhibit.active() ? t("Standby-Sperre aktiv", "Sleep blocked")
                                       : t("Standby-Sperre inaktiv", "Sleep not blocked"));
        power.addRow(&status);
        power.addRow(&share);
        power.addRow(&rtc);
        connect(&rtc, &QCheckBox::toggled, &d, [&](bool on) {
            if (on)
                share.setChecked(true);
        });
        connect(&share, &QCheckBox::toggled, &d, [&](bool on) {
            if (!on)
                rtc.setChecked(false);
        });
        QPushButton helper, import(t("Aus WeckPilot Linux importieren", "Import from WeckPilot Linux"));
        auto update = [&] {
            bool installed = helperInstalled();
            helper.setText(installed ? t("Wake-Helper entfernen", "Remove wake helper")
                                     : t("Wake-Helper installieren", "Install wake helper"));
            rtc.setEnabled(installed);
            if (!installed)
                rtc.setChecked(false);
        };
        update();
        power.addRow(&helper);
        power.addRow(&import);
        QPushButton details(t("Helper-Status anzeigen", "Show helper status"));
        power.addRow(&details);
        connect(&details, &QPushButton::clicked, &d, [&] {
            QFile file("/var/lib/weckpilot/schedule.json");
            QString scheduled;
            if (file.open(QIODevice::ReadOnly))
                scheduled = QJsonDocument::fromJson(file.read(4096)).object()["nextWake"].toString();
            QProcess service;
            service.start("systemctl", {"is-active", "weckpilot-wake.path"});
            bool active = service.waitForFinished(1500) && service.exitCode() == 0;
            QString statusText =
                (active ? t("Dienst aktiv", "Service active") : t("Dienst inaktiv", "Service inactive")) +
                "\n" + t("Aufweckauftrag: ", "Scheduled alarm: ") + (scheduled.isEmpty() ? "–" : scheduled);
            QFile log("/var/lib/weckpilot/helper.log");
            if (log.open(QIODevice::ReadOnly)) {
                log.seek(qMax<qint64>(0, log.size() - 4096));
                auto lines = QString::fromUtf8(log.readAll()).trimmed().split('\n');
                statusText += "\n" + lines.mid(qMax(0, int(lines.size()) - 10)).join("\n");
            }
            Prompt(&d, t("Aufweckdienst", "Wake service"), statusText).exec();
        });
        QProcess admin;
        connect(&helper, &QPushButton::clicked, &d, [&] {
            if (oldRunning()) {
                Prompt(&d, t("Alte App zuerst beenden.", "Quit old app first.")).exec();
                return;
            }
            Prompt question(
                &d, helper.text() + "?",
                t("Der Dienst wird mit der alten App geteilt.", "Service shared with the old app."),
                helperInstalled() ? t("Entfernen", "Remove") : t("Installieren", "Install"),
                t("Abbrechen", "Cancel"), helperInstalled());
            if (!question.exec())
                return;
            QString dir = "/usr/share/weckpilot-qt6/helpers";
            helper.setEnabled(false);
            admin.start("/usr/bin/pkexec",
                        {"/bin/bash", dir + (helperInstalled() ? "/uninstall.sh" : "/install.sh"), dir});
        });
        auto finished = [&](bool ok) {
            helper.setEnabled(true);
            update();
            if (!ok)
                Prompt(&d, t("Helper-Aktion fehlgeschlagen", "Helper action failed")).exec();
        };
        connect(&admin, &QProcess::finished, &d, [&](int code, auto) { finished(code == 0); });
        connect(&admin, &QProcess::errorOccurred, &d, [&](auto error) {
            if (error == QProcess::FailedToStart)
                finished(false);
        });
        connect(&import, &QPushButton::clicked, &d, [&] {
            if (importOld(&d))
                d.done(2);
        });
        QDialogButtonBox buttons;
        auto list = buttons.addButton(t("Wecker", "Alarms"), QDialogButtonBox::ActionRole);
        connect(list, &QPushButton::clicked, &d, [&] { manage(); });
        buttons.addButton(t("Abbrechen", "Cancel"), QDialogButtonBox::RejectRole);
        buttons.addButton(t("Übernehmen", "Apply"), QDialogButtonBox::AcceptRole);
        connect(&buttons, &QDialogButtonBox::accepted, &d, &QDialog::accept);
        connect(&buttons, &QDialogButtonBox::rejected, &d, &QDialog::reject);
        layout.addWidget(&buttons);
        int result = d.exec();
        if (!result)
            return;
        if (result == 1) {
            if (autostart.currentIndex() != initialStartup && !startup(autostart.currentIndex()))
                Prompt(this, t("Autostart fehlgeschlagen", "Autostart failed")).exec();
            if ((prefs.value("rtc").toBool() && !rtc.isChecked() && helperInstalled()) ||
                (prefs.value("share").toBool() && !share.isChecked())) {
                if (!publish(nullptr, prefs.value("rtc").toBool() && helperInstalled()))
                    Prompt(this, t("Zeitplan nicht gelöscht", "Schedule not cleared")).exec();
            }
            prefs.setValue("scale", size.currentData());
            if (lang.isEnabled()) prefs.setValue("language", lang.currentData());
            colors.save(prefs);
            const bool wasRemembered = prefs.value("rememberPosition").toBool();
            prefs.setValue("rememberPosition", remember.isChecked());
            if (!remember.isChecked()) {
                prefs.remove("monitor");
                prefs.remove("offset");
                prefs.remove("positions");
                prefs.remove("lastOffset");
                prefs.remove("lastSize");
            } else if (!wasRemembered)
                rememberPosition();
            prefs.sync();
            prefs.setValue("twelve", format.isChecked());
            prefs.setValue("night", nightMode.isChecked());
            prefs.setValue("from", from.time());
            prefs.setValue("to", to.time());
            prefs.setValue("brightness", brightness.value());
            prefs.setValue("prevent", prevent.isChecked());
            prefs.setValue("share", share.isChecked());
            prefs.setValue("rtc", rtc.isChecked());
        }
        appearance();
        refresh();
    }
    void tick() {
        auto n = QDateTime::currentDateTime();
        face->tick(n);
        night();
        if (ringing || testing)
            return;
        ringDue();
    }
    void ringDue() {
        auto n = QDateTime::currentDateTime();
        auto best = first();
        if (!best)
            return;
        if (best->next() > n) {
            if (testing)
                return;
            QString key = best->next().toString(Qt::ISODate);
            if (n.secsTo(best->next()) <= 30 && key != lastWake) {
                lastWake = key;
                wakeScreen();
            }
            return;
        }
        int index = int(best - alarms.constData());
        Alarm a = *best;
        alarms[index].fired(n);
        ringing = true;
        if (previewAudio)
            previewAudio->stop();
        if (trialDialog)
            trialDialog->reject();
        night();
        store(&a);
        if (!testing)
            wakeScreen();
        reveal();
        auto parent = QApplication::activeModalWidget();
        RingDialog ring(parent ? parent : this, a, *face);
        audio.failed = [&] {
            ring.setInformativeText(t("Audioausgabe nicht verfügbar", "Audio output unavailable"));
            QApplication::beep();
        };
        audio.fallback = [&] {
            ring.setInformativeText(
                t("Datei nicht abspielbar · Ersatzton aktiv", "File unavailable · using built-in sound"));
        };
        QTimer limit;
        limit.setSingleShot(true);
        limit.setTimerType(Qt::PreciseTimer);
        connect(&limit, &QTimer::timeout, &ring, [&] { ring.done(0); });
        if (a.playSeconds)
            limit.start(a.playSeconds * 1000);
        if (!testing)
            audio.play(a);
        const auto result = ring.exec();
        audio.stop();
        audio.failed = {};
        audio.fallback = {};
        ringing = false;
        if (a.snooze && result == RingDialog::Snoozed) {
            alarms[index].nap = QDateTime::currentDateTime().addSecs(a.snooze * 60);
            store();
        } else
            refresh();
    }

  public:
    void reveal() {
        if (!isVisible())
            restorePosition();
        showNormal();
        raise();
        activateWindow();
        QApplication::alert(this);
    }
    Clock(bool test) : testing(test) {
        dragWindow.setSingleShot(true);
        placement.setSingleShot(true);
        face->onDrag = [this] { beginDrag(); };
        connect(&dragWindow, &QTimer::timeout, this, [this] { prefs.sync(); });
        connect(&placement, &QTimer::timeout, this, [this] {
            if (isVisible() && !isMinimized()) restorePosition();
        });
        auto watch = [this](QScreen *display) {
            auto changed = [this] {
                if (!dragWindow.isActive() && isVisible()) placement.start(250);
            };
            connect(display, &QScreen::geometryChanged, this, changed);
            connect(display, &QScreen::availableGeometryChanged, this, changed);
            changed();
        };
        for (auto *display : QGuiApplication::screens()) watch(display);
        connect(qApp, &QGuiApplication::screenAdded, this, watch);
        connect(qApp, &QGuiApplication::screenRemoved, this, [this] { placement.start(250); });
        setWindowTitle("Aphenaris Pulsar");
        setWindowFlag(Qt::FramelessWindowHint);
        setAttribute(Qt::WA_TranslucentBackground);
        setObjectName("clock");
        next->setObjectName("next");
        for (auto line : {manageTitle, nextTime}) {
            line->setAttribute(Qt::WA_TransparentForMouseEvents);
            line->setAlignment(Qt::AlignCenter);
            line->setTextFormat(Qt::PlainText);
        }
        dim->setOpacity(1.);
        face->setGraphicsEffect(dim);
        openAction = menu.addAction("Aphenaris Pulsar");
        quitAction = menu.addAction("Quit");
        connect(openAction, &QAction::triggered, this, &Clock::reveal);
        connect(quitAction, &QAction::triggered, qApp, &QApplication::quit);
        tray.setIcon(QIcon::fromTheme("alarm-clock", style()->standardIcon(QStyle::SP_ComputerIcon)));
        tray.setContextMenu(&menu);
        tray.setToolTip("Aphenaris Pulsar");
        connect(&tray, &QSystemTrayIcon::activated, this, [this](auto reason) {
            if (reason == QSystemTrayIcon::Trigger)
                reveal();
        });
        if (!test && QSystemTrayIcon::isSystemTrayAvailable())
            tray.show();
        connect(addBtn, &QPushButton::clicked, this, [this] { edit(); });
        connect(next, &QPushButton::clicked, this, [this] {
            if (alarms.isEmpty())
                edit();
            else
                manage();
        });
        connect(settings, &QPushButton::clicked, this, &Clock::configure);
        connect(quitBtn, &QPushButton::clicked, this, &QWidget::close);
        connect(hideBtn, &QPushButton::clicked, this, &QWidget::hide);
        load();
        appearance();
        restorePosition();
        refresh();
        face->tick(QDateTime::currentDateTime());
        connect(&ticker, &QTimer::timeout, this, &Clock::tick);
        ticker.start(1000);
    }
    int testImport() {
        if (!testing || !importOld(this) || !importOld(this))
            return 21;
        load();
        if (alarms.size() != 1 || alarms[0].days != 9 || alarms[0].label != "Frühstück" ||
            prefs.value("scale").toInt() != 75 || prefs.value("variant").toString() != "holz")
            return 22;
        if (QDir(QFileInfo(prefs.fileName()).absolutePath()).entryList({"*.bak"}, QDir::Files).isEmpty())
            return 23;
        return 0;
    }
    int test() {
        if (!windowFlags().testFlag(Qt::FramelessWindowHint))
            return 7;
        auto settle = [] {
            QEventLoop loop;
            QTimer::singleShot(150, &loop, &QEventLoop::quit);
            loop.exec();
        };
        if (canPosition()) {
            settle();
            prefs.setValue("rememberPosition", true);
            auto target = screen()->availableGeometry().topLeft() + QPoint(93, 85);
            beginDrag();
            move(target);
            settle();
            hide();
            move(target + QPoint(41, 36));
            reveal();
            settle();
            if (pos() != target) {
                qWarning() << pos() << target;
                return 30;
            }
            prefs.sync();
            Clock reopened(true);
            reopened.show();
            reopened.move(target + QPoint(40, 50));
            settle();
            settle();
            if (reopened.prefs.value(reopened.positionKey(reopened.screen())).toPoint() !=
                target - reopened.screen()->geometry().topLeft()) return 32;
            if (reopened.pos() != target) {
                qWarning() << reopened.pos() << target;
                return 31;
            }
            reopened.hide();
            prefs.setValue("rememberPosition", false);
        }
        for (int s : sizes) {
            scale(s);
            settle();
            auto before = size();
            if (!rect().contains(quitBtn->geometry()) ||
                hideBtn->geometry().intersects(quitBtn->geometry()) ||
                next->geometry().intersects(addBtn->geometry()))
                return 1;
            for (auto button : {next, settings}) {
                QTimer::singleShot(150, [] {
                    if (auto d = qobject_cast<QDialog *>(QApplication::activeModalWidget()))
                        d->reject();
                });
                button->click();
                settle();
                if (size() != before || width() != qRound(690 * s / 100.))
                    return 2;
            }
        }
        scale(100);
        settle();
        QTimer::singleShot(150, [] {
            auto d = qobject_cast<QDialog *>(QApplication::activeModalWidget());
            if (!d)
                return;
            d->grab().save("editor.png");
            d->findChild<QLineEdit *>(QString(), Qt::FindDirectChildrenOnly)->setText(QString(120, 'W'));
            d->accept();
        });
        edit();
        load();
        if (alarms.size() != 1 || !first() || first()->label.size() != 120)
            return 3;
        for (int s : sizes) {
            scale(s);
            refresh();
            settle();
            if (nextTime->fontMetrics().horizontalAdvance(nextTime->text()) > nextTime->width() ||
                !nextTime->text().contains(first()->next().toString(face->twelve ? "hh:mm AP" : "HH:mm")) ||
                !manageTitle->text().startsWith(t("Wecker verwalten", "Manage alarms")))
                return 4;
        }
        scale(100);
        alarms[0].label = "Meeting 2";

        refresh();
        settle();
        grab().save("clock.png");
        ticker.stop();
        for (const auto &variant : themes) {
            prefs.setValue("variant", variant);
            appearance();
            face->tick(QDateTime(QDate(2026, 12, 28), QTime(10, 25)));
            const auto shot=grab().toImage();
            shot.save(variant + ".png");
            if (variant=="pulsar" && (shot.pixelColor(0,0).alpha()!=0 ||
                shot.pixelColor(20,40).alpha()<=0 || shot.pixelColor(20,40).alpha()>=255))
                return 87;
            if (variant == "holz") {
                dim->setOpacity(0.2);
                grab().save("holz-nacht.png");
                dim->setOpacity(1.0);
            }
        }
        prefs.setValue("variant", "space");
        for (int i = 1; i <= 2; ++i) {
            prefs.setValue("light", i);
            appearance();
            grab().save(i == 1 ? "cyan.png" : "gelb.png");
        }
        QTimer::singleShot(150, [] {
            auto d = qobject_cast<QDialog *>(QApplication::activeModalWidget());
            d->findChild<QTabWidget *>()->setCurrentIndex(1);
            d->findChild<QPushButton *>("light1")->click();
            auto pick = [d](QString key, QColor value) {
                QTimer::singleShot(100, [value] {
                    auto picker = qobject_cast<QColorDialog *>(QApplication::activeModalWidget());
                    picker->setCurrentColor(value);
                    picker->accept();
                });
                d->findChild<QPushButton *>(key)->click();
            };
            pick("housing", QColor("#50395e"));
            pick("glass", QColor("#241936"));
            d->grab().save("colors.png");
            d->accept();
        });
        configure();
        if (face->colors.light != neon.at(1) || face->colors.housing != QColor("#50395e") ||
            face->colors.tint.name() != "#241936")
            return 13;
        grab().save("custom.png");
        QTimer::singleShot(150, [] {
            auto d = qobject_cast<QDialog *>(QApplication::activeModalWidget());
            d->findChild<QTabWidget *>()->setCurrentIndex(1);
            d->findChild<QPushButton *>("light0")->click();
            d->reject();
        });
        configure();
        if (prefs.value("light").toInt() != 1)
            return 14;
        prefs.setValue("variant", "petrol");
        prefs.setValue("customColors", QVariantMap{{"petrol/glass", "#f7f7f7"}, {"petrol/body", "#dce5ec"}});
        appearance();
        grab().save("bright.png");
        prefs.remove("customColors");
        prefs.setValue("light", 0);
        appearance();
        ticker.start();
        QTimer::singleShot(150, [] {
            if (auto d = qobject_cast<QDialog *>(QApplication::activeModalWidget()))
                d->reject();
        });
        manage();
        for (bool english : {false, true}) {
            face->english = english;
            bool verified = false;
            QTimer::singleShot(100, [&] {
                auto list = QApplication::activeModalWidget();
                for (auto button : list->findChildren<QPushButton *>())
                    if (button->text() == t("Löschen", "Delete")) {
                        QTimer::singleShot(120, [&] {
                            auto prompt = QApplication::activeModalWidget();
                            auto buttons = prompt->findChildren<QPushButton *>();
                            verified = prompt->windowFlags().testFlag(Qt::FramelessWindowHint) &&
                                       buttons.size() == 2 && buttons[0]->isDefault() &&
                                       buttons[0]->text() == t("Abbrechen", "Cancel") &&
                                       buttons[1]->text() == t("Löschen", "Delete");
                            if (!english)
                                prompt->grab().save("delete.png");
                            buttons[0]->click();
                        });
                        button->click();
                        break;
                    }
                list->close();
            });
            manage();
            if (!verified || alarms.size() != 1)
                return 8;
        }
        auto due = QDateTime::currentDateTime().addSecs(-2);
        alarms[0].due = due;
        Alarm second;
        second.due = due;
        alarms.append(second);
        face->english = false;
        bool labelOk = false;
        auto dismiss = [&](QString button) {
            QTimer::singleShot(150, [&, button] {
                auto box = QApplication::activeModalWidget();
                if (button == "snooze") {
                    labelOk = manageTitle->text().contains("Meeting 2");
                    box->grab().save("ring.png");
                }
                box->findChild<QPushButton *>(button)->click();
            });
            ringDue();
        };
        dismiss("snooze");
        if (!labelOk)
            return 12;
        if (!alarms[0].nap.isValid() || first() != &alarms[1])
            return 5;
        dismiss("stop");
        if (alarms[1].enabled || first() != &alarms[0] ||
            !nextTime->text().contains(first()->next().toString("HH:mm")))
            return 6;

        Alarm timed;
        timed.playSeconds = 1;
        QElapsedTimer elapsed;
        elapsed.start();
        testSound(this, timed);
        if (elapsed.elapsed() < 990 || elapsed.elapsed() > 2500)
            return 9;
        alarms.clear();
        timed.due = due;
        alarms.append(timed);
        elapsed.restart();
        ringDue();
        if (elapsed.elapsed() < 990 || elapsed.elapsed() > 2500 || first())
            return 10;
        if (nextTime->text() != t("Kein aktiver Wecker", "No active alarm"))
            return 11;
        return 0;
    }
};

int main(int argc, char **argv) {
    // Native Wayland does not provide global window coordinates. Select the
    // X11 backend only for this process and allow a native Wayland fallback.
    const auto platform = qgetenv("QT_QPA_PLATFORM");
    const bool useXwayland = !qEnvironmentVariableIsEmpty("WAYLAND_DISPLAY") &&
                             !qEnvironmentVariableIsEmpty("DISPLAY") &&
                             (platform.isEmpty() || platform.startsWith("wayland")) &&
                             QSettings("WeckPilotQt", "WeckPilot").value("rememberPosition").toBool();
    if (useXwayland)
        qputenv("QT_QPA_PLATFORM", "xcb;wayland");
    QApplication app(argc, argv);
    if (useXwayland) {
        if (platform.isNull())
            qunsetenv("QT_QPA_PLATFORM");
        else
            qputenv("QT_QPA_PLATFORM", platform);
    }
    bool test = app.arguments().contains("--self-test"), hidden = app.arguments().contains("--hidden");
    QTemporaryDir tmp;
    QLocalServer server;
    std::unique_ptr<QLockFile> lock;
    if (test) {
        if (!tmp.isValid())
            return 10;
        QSettings::setPath(QSettings::NativeFormat, QSettings::UserScope, tmp.path());
    } else {
        QString path = QStandardPaths::writableLocation(QStandardPaths::RuntimeLocation) + "/weckpilot-qt6";
        lock = std::make_unique<QLockFile>(path + ".lock");
        if (!lock->tryLock()) {
            if (hidden)
                return 0;
            QLocalSocket client;
            client.connectToServer(path);
            return client.waitForConnected(1500) ? 0 : 1;
        }
        QLocalServer::removeServer(path);
        server.setSocketOptions(QLocalServer::UserAccessOption);
        if (!server.listen(path))
            return 2;
    }
    if (!test && oldRunning()) {
        if (!hidden)
            Prompt(nullptr, useEnglish(QSettings("WeckPilotQt", "WeckPilot"))
                                ? "Please quit WeckPilot Linux first."
                                : "Bitte zuerst WeckPilot Linux beenden.")
                .exec();
        return 1;
    }
    Clock clock(test);
    QObject::connect(&server, &QLocalServer::newConnection, &clock, [&] {
        while (auto client = server.nextPendingConnection())
            client->deleteLater();
        clock.reveal();
    });
    if (!hidden)
        clock.show();
    if (test)
        return app.arguments().contains("--test-import") ? clock.testImport() : clock.test();
    return app.exec();
}
