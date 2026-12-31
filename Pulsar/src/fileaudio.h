#pragma once
#include <QtCore>
#include <mpg123.h>
#include <sndfile.h>

// Resolve codecs at runtime so an absent codec never prevents the clock from starting.
class FileAudio {
    QLibrary snd{"sndfile", 1}, mpg{"mpg123", 0};
    SNDFILE *sf = nullptr;
    mpg123_handle *mp = nullptr;
    decltype(&sf_readf_short) readFrames = nullptr;
    decltype(&sf_seek) seekFrames = nullptr;
    decltype(&sf_close) closeFile = nullptr;
    decltype(&mpg123_read) readMp = nullptr;
    decltype(&mpg123_seek) seekMp = nullptr;
    decltype(&mpg123_delete) closeMp = nullptr;
    bool valid() const { return rate >= 8000 && rate <= 192000 && channels >= 1 && channels <= 2; }
    bool openMp(const QByteArray &path) {
        auto init = reinterpret_cast<decltype(&mpg123_init)>(mpg.resolve("mpg123_init"));
        auto create = reinterpret_cast<decltype(&mpg123_new)>(mpg.resolve("mpg123_new"));
        auto start = reinterpret_cast<decltype(&mpg123_open)>(mpg.resolve("mpg123_open"));
        auto format = reinterpret_cast<decltype(&mpg123_getformat)>(mpg.resolve("mpg123_getformat"));
        readMp = reinterpret_cast<decltype(readMp)>(mpg.resolve("mpg123_read"));
        seekMp = reinterpret_cast<decltype(seekMp)>(mpg.resolve("mpg123_seek"));
        closeMp = reinterpret_cast<decltype(closeMp)>(mpg.resolve("mpg123_delete"));
        if (!init || !create || !start || !format || !readMp || !seekMp || !closeMp || init() != MPG123_OK)
            return false;
        mp = create(nullptr, nullptr);
        long freq = 0;
        int encoding = 0;
        if (!mp || start(mp, path.constData()) != MPG123_OK ||
            format(mp, &freq, &channels, &encoding) != MPG123_OK || encoding != MPG123_ENC_SIGNED_16)
            return false;
        rate = int(freq);
        return valid();
    }

  public:
    int rate = 0, channels = 0;
    bool open(const QString &name) {
        close();
        QFileInfo file(name);
        QString ext = file.suffix().toLower();
        if (!file.isAbsolute() || !file.isFile() || !file.isReadable() || (ext != "wav" && ext != "mp3"))
            return false;
        auto path = QFile::encodeName(name);
        auto start = reinterpret_cast<decltype(&sf_open)>(snd.resolve("sf_open"));
        readFrames = reinterpret_cast<decltype(readFrames)>(snd.resolve("sf_readf_short"));
        seekFrames = reinterpret_cast<decltype(seekFrames)>(snd.resolve("sf_seek"));
        closeFile = reinterpret_cast<decltype(closeFile)>(snd.resolve("sf_close"));
        if (start && readFrames && seekFrames && closeFile) {
            SF_INFO info{};
            sf = start(path.constData(), SFM_READ, &info);
            if (sf) {
                rate = info.samplerate;
                channels = info.channels;
                if (info.frames > 0 && info.seekable && valid())
                    return true;
                close();
            }
        }
        if (ext == "mp3" && openMp(path))
            return true;
        close();
        return false;
    }
    void close() {
        if (sf)
            closeFile(sf);
        if (mp)
            closeMp(mp);
        sf = nullptr;
        mp = nullptr;
    }
    ~FileAudio() { close(); }
    bool active() const { return sf || mp; }
    QByteArray block(int frames, double volume, double fade, qint64 offset) {
        if (!active())
            return {};
        QByteArray data(frames * channels * 2, 0);
        int done = 0;
        bool rewound = false;
        while (done < frames) {
            auto out = reinterpret_cast<short *>(data.data()) + done * channels;
            int n = 0;
            if (sf)
                n = int(readFrames(sf, out, frames - done));
            else {
                size_t bytes = 0;
                int status = readMp(mp, reinterpret_cast<unsigned char *>(out),
                                    (frames - done) * channels * 2, &bytes);
                if (status != MPG123_OK && status != MPG123_DONE)
                    return {};
                n = int(bytes) / (channels * 2);
            }
            if (n > 0) {
                done += n;
                rewound = false;
                continue;
            }
            if (rewound || n < 0 || (sf ? seekFrames(sf, 0, SEEK_SET) : seekMp(mp, 0, SEEK_SET)) < 0)
                return {};
            rewound = true;
        }
        for (int i = 0; i < frames * channels; i++) {
            double gain = fade > 0 ? qMin(1., .1 + .9 * (offset + i / channels) / (rate * fade)) : 1.;
            auto ptr = data.data() + 2 * i;
            short value;
            memcpy(&value, ptr, 2);
            qToLittleEndian<qint16>(qRound(value * volume * gain), ptr);
        }
        return data;
    }
};
