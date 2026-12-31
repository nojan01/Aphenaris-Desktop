#pragma once
#include "alarm.h"

inline QString dataDir() { return QCoreApplication::applicationDirPath() + "/../share/weckpilot-qt6"; }
inline bool writeFile(const QString &path, const QByteArray &bytes) {
    QSaveFile f(path);
    return f.open(QIODevice::WriteOnly) && f.write(bytes) == bytes.size() && f.commit();
}
inline QString configDir() { return QStandardPaths::writableLocation(QStandardPaths::ConfigLocation); }
inline QString startupFile() { return configDir() + "/autostart/weckpilot-qt6.desktop"; }
inline int startupMode() {
    if (!QFile::exists(startupFile())) return 0;
    QSettings entry(startupFile(), QSettings::IniFormat);
    entry.beginGroup("Desktop Entry");
    if (entry.value("Hidden", false).toBool() ||
        !entry.value("X-GNOME-Autostart-enabled", true).toBool()) return 0;
    const auto command = entry.value("Exec").toString();
    if (command == "weckpilot-qt6") return 2;
    return command == "weckpilot-qt6 --hidden" ? 1 : -1;
}
inline bool startup(int mode) {
    if (mode == 0)
        return !QFile::exists(startupFile()) || QFile::remove(startupFile());
    QDir().mkpath(configDir() + "/autostart");
    return writeFile(startupFile(),
        QByteArray("[Desktop Entry]\nType=Application\nName=Aphenaris Pulsar\nExec=weckpilot-qt6")
        + (mode == 1 ? " --hidden\n" : "\n"));
}
inline bool helperInstalled() {
    return QFileInfo("/usr/local/lib/weckpilot/weckpilot-wake-apply").isExecutable() &&
           QFile::exists("/etc/systemd/system/weckpilot-wake.path");
}
inline bool oldRunning() {
    for (const auto &pid : QDir("/proc").entryList(QDir::Dirs | QDir::NoDotAndDotDot)) {
        QFile f("/proc/" + pid + "/comm");
        if (f.open(QIODevice::ReadOnly) && f.readLine().trimmed() == "weckpilot")
            return true;
    }
    return false;
}
inline void wakeScreen() {
    QProcess::startDetached("gdbus", {"call", "--session", "--dest", "org.freedesktop.ScreenSaver",
                                      "--object-path", "/org/freedesktop/ScreenSaver", "--method",
                                      "org.freedesktop.ScreenSaver.SimulateUserActivity"});
}
inline bool publish(const Alarm *a, bool rtc) {
    if (oldRunning())
        return false;
    QJsonObject out{{"enabled", a != nullptr},
                    {"nextWake", QJsonValue::Null},
                    {"alarmTime", QJsonValue::Null},
                    {"label", QJsonValue::Null}};
    if (a) {
        auto due = a->next().toLocalTime();
        out["nextWake"] = due.toString("yyyy-MM-dd'T'HH:mm:ss");
        out["alarmTime"] = due.toString("HH:mm");
        out["label"] = a->label;
    }
    auto bytes = QJsonDocument(out).toJson();
    QDir().mkpath(configDir() + "/weckpilot");
    if (!writeFile(configDir() + "/weckpilot/next-alarm.json", bytes))
        return false;
    if (!rtc)
        return true;
    QFile file("/var/lib/weckpilot/schedule.json");
    return helperInstalled() &&
           file.open(QIODevice::WriteOnly | QIODevice::ExistingOnly | QIODevice::Truncate) &&
           file.write(bytes) == bytes.size() && file.flush();
}

class Inhibitor {
    QProcess process;

  public:
    void enable(bool on) {
        if (on && process.state() == QProcess::NotRunning)
            process.start("systemd-inhibit", {"--what=idle:sleep", "--mode=block", "--who=Aphenaris Pulsar",
                                              "--why=Alarm", "/bin/cat"});
        if (!on && process.state() != QProcess::NotRunning) {
            process.closeWriteChannel();
            process.waitForFinished(1000);
        }
    }
    bool active() const { return process.state() == QProcess::Running; }
    ~Inhibitor() { enable(false); }
};
