#pragma once
#include <QtWidgets>

inline const QJsonObject &velLanguage() {
    static const auto data = [] {
        QFile f(QStandardPaths::writableLocation(QStandardPaths::ConfigLocation)
                + "/aphenaris/language.json");
        if (!f.open(QIODevice::ReadOnly) || f.size()>2097152) return QJsonObject{};
        return QJsonDocument::fromJson(f.readAll()).object();
    }();
    return data;
}

inline QString centralLanguage() {
    auto mode = velLanguage().value("language").toString();
    return mode=="de" || mode=="en" || mode=="custom" ? mode : QString();
}

inline bool useEnglish(const QSettings &prefs) {
    if (!centralLanguage().isEmpty()) return centralLanguage()!="de";
    auto lang = prefs.value("language", "auto").toString();
    auto language = QLocale::system().language();
    if (language == QLocale::C)
        language = QLocale(qEnvironmentVariable("LANG")).language();
    return lang == "en" || (lang == "auto" && language != QLocale::German);
}

class Prompt : public QDialog {
  public:
    QPushButton *action;
    Prompt(QWidget *parent, QString title, QString detail = {}, QString accept = {}, QString cancel = {},
           bool destructive = false)
        : QDialog(parent, Qt::Dialog | Qt::FramelessWindowHint) {
        setWindowTitle(title);
        setObjectName("prompt");
        setFixedWidth(380);
        setStyleSheet(R"(
            #prompt { background: #142c31; border: 1px solid #416067; }
            QLabel { color: #bfd3d5; background: transparent; }
            QLabel#heading { color: #f3fbfb; font-size: 19px; font-weight: bold; }
            QPushButton { color: #effafa; background: #254349; border: 1px solid #45656b;
                          border-radius: 7px; padding: 8px 16px; }
            QPushButton#accept { color: #102924; background: #abed8b; }
            QPushButton#delete { color: #391616; background: #ffaaa3; }
            QPushButton:focus { border-color: #b7e5ef; }
        )");
        auto layout = new QVBoxLayout(this);
        layout->setContentsMargins(23, 21, 23, 20);
        layout->setSpacing(10);
        auto heading = new QLabel(title, this);
        heading->setObjectName("heading");
        heading->setTextFormat(Qt::PlainText);
        heading->setWordWrap(true);
        layout->addWidget(heading);
        if (!detail.isEmpty()) {
            if (detail.contains('\n') || detail.size() > 180) {
                auto text = new QPlainTextEdit(detail, this);
                text->setReadOnly(true);
                text->setFixedHeight(120);
                layout->addWidget(text);
            } else {
                auto text = new QLabel(detail, this);
                text->setTextFormat(Qt::PlainText);
                text->setWordWrap(true);
                layout->addWidget(text);
            }
        }
        layout->addSpacing(10);
        auto row = new QHBoxLayout;
        layout->addLayout(row);
        row->addStretch();
        if (!cancel.isEmpty()) {
            auto back = new QPushButton(cancel, this);
            back->setDefault(true);
            back->setFocus();
            connect(back, &QPushButton::clicked, this, &QDialog::reject);
            row->addWidget(back);
        }
        action = new QPushButton(accept.isEmpty() ? "OK" : accept, this);
        action->setObjectName(destructive ? "delete" : "accept");
        action->setAutoDefault(false);
        action->setDefault(cancel.isEmpty());
        connect(action, &QPushButton::clicked, this, &QDialog::accept);
        row->addWidget(action);
    }
};
