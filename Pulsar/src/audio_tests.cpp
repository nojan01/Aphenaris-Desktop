#include "audio.h"
#include <iostream>

#define CHECK(expr)                                                                                          \
    do {                                                                                                     \
        if (!(expr)) {                                                                                       \
            std::cerr << "Failed: " #expr << '\n';                                                           \
            return 1;                                                                                        \
        }                                                                                                    \
    } while (false)

static bool program(QString path, QByteArray command) {
    QFile f(path);
    if (!f.open(QIODevice::WriteOnly))
        return false;
    f.write("#!/bin/sh\n" + command + "\n");
    return f.setPermissions(QFile::ReadOwner | QFile::WriteOwner | QFile::ExeOwner);
}
int main(int argc, char **argv) {
    QCoreApplication app(argc, argv);
    QTemporaryDir tmp;
    CHECK(tmp.isValid());
    const QString base = tmp.path() + "/";
    Alarm alarm;
    alarm.playSeconds = 65;
    alarm.audioFile = base + "missing.mp3";
    auto copy = Alarm::read(alarm.json(), soundKeys());
    CHECK(copy.audioFile == alarm.audioFile && copy.playSeconds == 65);
    if (!QStandardPaths::findExecutable("ffmpeg").isEmpty()) {
        for (auto ext : {"wav", "mp3"}) {
            alarm.audioFile = base + "Prüf signal." + ext;
            CHECK(QProcess::execute("ffmpeg",
                                    {"-loglevel", "error", "-f", "lavfi", "-i",
                                     "sine=frequency=384:duration=0.1", "-ac", "2", alarm.audioFile}) == 0);
            FileAudio decoder;
            CHECK(decoder.open(alarm.audioFile));
            auto data = decoder.block(decoder.rate, 0.5, 0, 0);
            CHECK(data.size() == decoder.rate * 4 && data != QByteArray(data.size(), 0));
            CHECK(decoder.block(400, 0, 0, 0) == QByteArray(1600, 0));
        }
    }
    // Never connect a test to an audible device.
    qputenv("PATH", tmp.path().toUtf8());
    QList<QString> outputs;
    bool failed = false, fallback = false;
    Audio audio;
    audio.output = [&](QString out) { outputs << out; };
    audio.failed = [&] { failed = true; };
    audio.fallback = [&] { fallback = true; };
    auto play = [&] {
        QEventLoop loop;
        outputs.clear();
        failed = fallback = false;
        audio.play(alarm);
        QTimer::singleShot(500, &loop, &QEventLoop::quit);
        loop.exec();
        audio.stop();
    };
    const QByteArray consume = "exec /bin/cat >/dev/null";
    CHECK(program(base + "pw-play", consume));
    play();
    CHECK(!failed && outputs.last() == "PipeWire" && fallback == !QFile::exists(alarm.audioFile));
    CHECK(program(base + "pw-play", "exit 1") && program(base + "pacat", consume));
    play();
    CHECK(!failed && outputs.last() == "PulseAudio");
    CHECK(QFile::remove(base + "pw-play") && program(base + "pacat", "exit 1"));
    if (QFile::exists("/usr/bin/aplay"))
        CHECK(program(base + "aplay", R"(exec /usr/bin/aplay -D null "$@")"));
    else
        CHECK(program(base + "aplay", consume));
    alarm.audioFile = base + "missing.wav";
    play();
    CHECK(!failed && fallback && outputs.last() == "ALSA");
    CHECK(QFile::remove(base + "aplay"));
    play();
    CHECK(failed);
}
