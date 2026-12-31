#pragma once
#include "alarm.h"
#include "fileaudio.h"
#include <cmath>

// Oscillator settings from WeckPilot's audio-player.js.
struct Tone {
    QString key, name;
    int ms;
    QList<int> hz;
};
inline const QList<Tone> tones{{"gentle-rise", "Gentle Rise", 500, {262, 330, 392, 523}},
                               {"morning-birds", "Morning Birds", 150, {1047, 1175, 1319, 1397, 1319, 1175}},
                               {"ocean-waves", "Ocean Waves", 800, {110, 130, 165, 196}},
                               {"wind-chimes", "Wind Chimes", 300, {523, 659, 784, 880, 1047}},
                               {"soft-piano", "Soft Piano", 400, {262, 294, 330, 349, 392, 440, 494, 523}},
                               {"zen-bells", "Zen Bells", 1200, {440, 554, 659}},
                               {"digital-beep", "Digital Beep", 200, {880, 0, 880, 0, 880}},
                               {"classic-alarm", "Classic Alarm", 150, {660, 880}},
                               {"rooster", "Rooster", 100, {220, 330, 440, 550, 660, 880, 660, 440}},
                               {"harp", "Harp", 120, {262, 294, 330, 349, 392, 440, 494, 523, 587, 659}}};
inline QStringList soundKeys() {
    QStringList keys;
    for (const auto &t : tones)
        keys << t.key;
    return keys;
}

class Audio : public QObject {
    QProcess player;
    FileAudio file;
    QTimer pump, previewLimit;
    Alarm alarm;
    qint64 sample = 0;
    int hz = 0, backend = 0;
    bool running = false, preview = false, announced = false;
    static constexpr int rate = 24000;
    const QStringList programs{"pw-play", "pacat", "aplay"};
    const QStringList names{"PipeWire", "PulseAudio", "ALSA"};
    QElapsedTimer lastWrite;

    double fadeTime() const {
        return !alarm.fade || preview ? 0. : (alarm.playSeconds ? qMin(30., alarm.playSeconds / 2.) : 30.);
    }
    void closePlayer() {
        if (player.state() != QProcess::NotRunning) {
            player.kill();
            player.waitForFinished(1000);
        }
    }
    void startOutput() {
        closePlayer();
        while (backend < programs.size() && QStandardPaths::findExecutable(programs[backend]).isEmpty())
            ++backend;
        if (backend >= programs.size()) {
            stop();
            if (failed)
                failed();
            return;
        }
        auto freq = QString::number(file.active() ? file.rate : rate);
        auto channels = QString::number(file.active() ? file.channels : 1);
        QStringList args;
        if (backend == 0)
            args = {"--raw", "--rate=" + freq, "--channels=" + channels, "--format=s16", "-"};
        if (backend == 1)
            args = {"--playback",     "--raw",
                    "--rate=" + freq, "--channels=" + channels,
                    "--format=s16le", "--latency-msec=100"};
        if (backend == 2)
            args = {"-q", "-t", "raw", "-f", "S16_LE", "-r", freq, "-c", channels};
        player.start(programs[backend], args);
        lastWrite.start();
        announced = false;
    }
    void useDefault() {
        file.close();
        sample = 0;
        if (fallback)
            fallback();
    }
    void feed() {
        if (!running)
            return;
        if (player.state() == QProcess::NotRunning || lastWrite.elapsed() > 2000) {
            ++backend;
            startOutput();
            return;
        }
        int freq = file.active() ? file.rate : rate;
        int channels = file.active() ? file.channels : 1;
        if (player.state() != QProcess::Running || player.bytesToWrite() > freq * channels / 3)
            return;
        int count = freq / 20;
        QByteArray data;
        if (file.active()) {
            data = file.block(count, alarm.volume / 100., fadeTime(), sample);
            if (data.isEmpty()) {
                useDefault();
                startOutput();
                return;
            }
            sample += count;
        } else
            data = render(count);
        if (player.write(data) < 0) {
            ++backend;
            startOutput();
            return;
        }
        lastWrite.restart();
        if (!announced && output) {
            announced = true;
            output(names[backend]);
        }
    }

  public:
    std::function<void()> failed, fallback;
    std::function<void(QString)> output;
    explicit Audio(Alarm initial = {}) : alarm(initial) {
        previewLimit.setSingleShot(true);
        connect(&previewLimit, &QTimer::timeout, this, &Audio::stop);
        connect(&pump, &QTimer::timeout, this, &Audio::feed);
        connect(&player, &QProcess::readyReadStandardError, this, [this] { player.readAllStandardError(); });
    }
    QByteArray render(int count) {
        const auto &tone = tones.at(alarm.tone);
        const int length = rate * tone.ms / 1000;
        QByteArray bytes(count * 2, 0);
        for (int i = 0; i < count; i++, sample++) {
            int pos = sample % length;
            if (!pos) {
                int note = (sample / length) % tone.hz.size();
                if (alarm.tone == 1 || alarm.tone == 3)
                    note = QRandomGenerator::global()->bounded(int(tone.hz.size()));
                hz = tone.hz[note];
            }
            double phase = double(hz) * pos / rate;
            double wave = std::sin(6.28318530718 * phase);
            if (hz && (alarm.tone == 6 || alarm.tone == 7))
                wave = wave > 0 ? .6 : -.6;
            if (alarm.tone == 8)
                wave = 2 * (phase - std::floor(phase)) - 1;
            double env =
                qMin(1., pos / 180.) * qMin(1., (length - pos) / 450.) * std::exp(-2. * pos / length);
            double gain = alarm.volume / 100.;
            if (fadeTime() > 0)
                gain *= qMin(1., .1 + .9 * sample / (fadeTime() * rate));
            qToLittleEndian<qint16>(qRound(18000 * wave * env * gain), bytes.data() + 2 * i);
        }
        return bytes;
    }
    void play(const Alarm &a, bool test = false) {
        stop();
        alarm = a;
        preview = test;
        sample = 0;
        backend = 0;
        if (!alarm.audioFile.isEmpty() && !file.open(alarm.audioFile))
            useDefault();
        running = true;
        pump.start(25);
        if (test)
            previewLimit.start(4000);
        startOutput();
    }
    void stop() {
        running = false;
        previewLimit.stop();
        pump.stop();
        closePlayer();
        file.close();
    }
    ~Audio() override { stop(); }
};
