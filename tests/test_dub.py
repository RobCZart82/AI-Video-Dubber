import hashlib
import re
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from source.assets import check
from source.dub import cues, export, ff, probe, preserved_bed, language_code, main as dub_main
from source.translate import key, stamp


class Tests(unittest.TestCase):
    def test_distinct_manual_phrases(self):
        self.assertNotEqual(key("Turn it on?"), key("Turn it on!"))
        self.assertNotEqual(key("1:2"), key("1 2"))
        self.assertEqual(key("1:2"), key("1 : 2"))

    def test_wrong_default_track_rejected(self):
        picture = {"codec_type": "video", "index": 0, "disposition": {"attached_pic": 0}, "duration": "3"}
        original = {"codec_type": "audio", "index": 1, "duration": "3",
                    "tags": {"language": "eng"}, "disposition": {"default": 1}}
        dubbed = dict(original, tags={"language": "hun"}, disposition={"default": 0})
        with patch("source.media_preflight._probe", return_value={"streams": [picture, original]}), \
                patch("source.dub.probe", side_effect=[[original], [picture, original, dubbed]]), \
                patch("source.dub.ff"):
            with self.assertRaisesRegex(ValueError, "default audio"):
                export(Path("in.mp4"), Path("voice.wav"), Path("out.mp4"))

    def test_times(self):
        self.assertEqual(stamp(3600005), "01:00:00,005")
        self.assertEqual(
            cues("1\n00:00:01,100 --> 00:00:02,000\n<b>Húr</b>\npróba"),
            [(1100, 2000, "Húr próba")],
        )

    def test_bad(self):
        for text in [
            "",
            "1\n00:00:00,900 --> 00:00:00,100\nx",
            "00:00:00,000 --> 00:00:02,000\na\n\n00:00:01,000 --> 00:00:03,000\nb",
        ]:
            with self.assertRaises(ValueError):
                cues(text)

    def test_phrases(self):
        self.assertEqual(key("Fret, HEIGHT!"), key("fret height"))
        self.assertNotEqual(key("fret 12"), key("fret 13"))

    def test_hash(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "data"
            e = {"size": 1, "sha256": hashlib.sha256(b"a").hexdigest()}
            p.write_bytes(b"a")
            check(p, e)
            p.write_bytes(b"b")
            with self.assertRaises(ValueError):
                check(p, e)

    def test_export(self):
        with tempfile.TemporaryDirectory() as d:
            v, w, o = [Path(d) / n for n in ("in.mp4", "húr 1.wav", "out.mp4")]
            ff(
                "-f",
                "lavfi",
                "-i",
                "color=s=128x72:d=2",
                "-f",
                "lavfi",
                "-i",
                "sine=d=2",
                "-c:v",
                "mpeg4",
                "-c:a",
                "aac",
                v,
            )
            ff("-f", "lavfi", "-i", "sine=frequency=800:d=1", w)
            export(v, w, o, w)
            a, b = [t for t in probe(o) if t["codec_type"] == "audio"]
            self.assertEqual(
                [a["tags"]["language"], b["tags"]["language"]], ["eng", "hun"]
            )
            self.assertEqual(b["disposition"]["default"], 1)
            self.assertAlmostEqual(float(b["duration"]), 2, places=2)

            def digest(p, track):
                return sp.check_output(
                    [
                        "ffmpeg",
                        "-nostdin",
                        "-v",
                        "error",
                        "-i",
                        p,
                        "-map",
                        track,
                        "-c",
                        "copy",
                        "-f",
                        "hash",
                        "-",
                    ]
                )

            for track in ["0:v:0", "0:a:0"]:
                self.assertEqual(digest(v, track), digest(o, track))
            old = o.read_bytes()
            self.assertNotEqual(
                sp.run(
                    [sys.executable, "-m", "source.dub", "export", v, w, o],
                    check=False,
                    capture_output=True,
                ).returncode,
                0,
            )
            self.assertEqual(o.read_bytes(), old)

    def test_export_selected_audio_stream(self):
        with tempfile.TemporaryDirectory() as d:
            v, w, o = [Path(d) / n for n in ("multi.mp4", "voice.wav", "selected.mp4")]
            ff("-f", "lavfi", "-i", "color=s=128x72:d=2",
               "-f", "lavfi", "-i", "sine=frequency=440:d=2",
               "-f", "lavfi", "-i", "sine=frequency=880:d=2",
               "-map", "0:v:0", "-map", "1:a:0", "-map", "2:a:0",
               "-metadata:s:a:0", "language=fra", "-metadata:s:a:1", "language=eng",
               "-c:v", "mpeg4", "-c:a", "aac", v)
            ff("-f", "lavfi", "-i", "sine=frequency=800:d=1", w)
            source_audio = [t for t in probe(v) if t["codec_type"] == "audio"]
            selected = source_audio[1]
            export(v, w, o, audio_stream_index=selected["index"])
            output_audio = [t for t in probe(o) if t["codec_type"] == "audio"]
            self.assertEqual(len(output_audio), 2)
            self.assertEqual(output_audio[0]["tags"]["language"], "eng")
            self.assertEqual(output_audio[1]["tags"]["language"], "hun")

            def digest(path, stream):
                return sp.check_output(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path),
                    "-map", stream, "-c", "copy", "-f", "hash", "-"])

            self.assertEqual(digest(v, f"0:{selected['index']}"), digest(o, "0:a:0"))

    def test_transcribe_receives_selected_audio_stream(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            video, expected, output = (root / "multi.mp4", root / "expected.wav",
                                       root / "selected.srt")
            ff("-f", "lavfi", "-i", "color=s=128x72:d=2",
               "-f", "lavfi", "-i", "sine=frequency=440:d=2",
               "-f", "lavfi", "-i", "sine=frequency=880:d=2",
               "-map", "0:v:0", "-map", "1:a:0", "-map", "2:a:0",
               "-metadata:s:a:0", "language=fra", "-metadata:s:a:1", "language=eng",
               "-c:v", "mpeg4", "-c:a", "aac", video)
            selected = [track for track in probe(video) if track["codec_type"] == "audio"][1]
            ff("-i", video, "-map", f"0:{selected['index']}", "-ar", "16000", "-ac", "1",
               "-c:a", "pcm_s16le", expected)
            observed = {}
            real_run = sp.run

            def run(command, *args, **kwargs):
                if command[0] == "whisper-cli":
                    base = Path(command[command.index("-of") + 1])
                    observed["pcm"] = Path(command[command.index("-f") + 1]).read_bytes()
                    base.with_suffix(".srt").write_text(
                        "1\n00:00:00,000 --> 00:00:01,000\nhello\n", encoding="utf-8")
                    return None
                return real_run(command, *args, **kwargs)

            with patch("source.dub.sp.run", side_effect=run), \
                 patch("sys.argv", ["source.dub", "transcribe", str(video), "unused-model",
                                    str(output), "--audio-stream-index", str(selected["index"])]):
                dub_main()
            self.assertEqual(observed["pcm"], expected.read_bytes())
            self.assertIn("hello", output.read_text(encoding="utf-8"))

    def test_preserved_export(self):
        import wave
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            video = root / "in.mp4"
            voice = root / "voice.wav"
            mask = root / "speech.srt"
            out = root / "out.mp4"
            ff("-f", "lavfi", "-i", "color=s=128x72:d=2",
               "-f", "lavfi", "-i", "sine=d=2",
               "-c:v", "mpeg4", "-c:a", "aac", video)
            ff("-f", "lavfi", "-i", "sine=d=0.5", voice)
            mask.write_text("1\n00:00:00,000 --> 00:00:01,000\nSpeech\n")
            bed = root / "bed.wav"
            preserved_bed(video, mask, bed, root)
            with wave.open(str(bed), "rb") as b, wave.open(str(root / "original.wav"), "rb") as a:
                rate = a.getframerate()
                b.setpos(rate)
                a.setpos(rate)
                self.assertEqual(a.readframes(rate), b.readframes(rate))
                b.setpos(rate // 2)
                self.assertEqual(b.readframes(100), bytes(200))
            export(video, voice, out, bed)
            self.assertEqual(probe(out)[-1]["tags"]["language"], "hun")

    def test_language_codes(self):
        self.assertEqual(language_code("deu"), "deu")
        for invalid in ("en", "ENG", "en-US", "", "ééé", None):
            with self.assertRaises(ValueError):
                language_code(invalid)

    def test_custom_export_languages(self):
        with tempfile.TemporaryDirectory() as d:
            v, w, o = [Path(d) / n for n in ("in.mp4", "voice.wav", "out.mp4")]
            ff("-f", "lavfi", "-i", "color=s=128x72:d=2",
               "-f", "lavfi", "-i", "sine=d=2", "-c:v", "mpeg4", "-c:a", "aac", v)
            ff("-f", "lavfi", "-i", "sine=d=1", w)
            export(v, w, o, source_language="deu", target_language="fra")
            a = [t for t in probe(o) if t["codec_type"] == "audio"]
            self.assertEqual([t["tags"]["language"] for t in a], ["deu", "fra"])
            self.assertEqual(a[1]["disposition"]["default"], 1)
            with self.assertRaises(ValueError):
                export(v, w, Path(d) / "bad.mp4", target_language="fr")
            self.assertFalse((Path(d) / "bad.mp4").exists())

    def test_gain_cli_requires_mask_and_bed(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            out = root / "out.mp4"
            for options in (["--bed-gain-db=-12"], ["--bed-gain-db=nan"], ["--bed-gain-db=1"]):
                result = sp.run([sys.executable, "-m", "source.dub", "export", str(root / "in.mp4"),
                                 str(root / "voice.wav"), str(out), *options],
                                capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Background gain", result.stderr)
                self.assertFalse(out.exists())

    def test_aac_mix_leaves_true_peak_headroom(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            video, voice, bed, out = [root / name for name in
                                      ("in.mp4", "voice.wav", "bed.wav", "out.mp4")]
            ff("-f", "lavfi", "-i", "color=s=128x72:d=2",
               "-f", "lavfi", "-i", "sine=d=2", "-c:v", "mpeg4", "-c:a", "aac", video)
            ff("-f", "lavfi", "-i", "aevalsrc=0.8*sin(2*PI*660*t):s=44100:d=1.5",
               "-c:a", "pcm_s16le", voice)
            ff("-f", "lavfi", "-i", "aevalsrc=0.8*sin(2*PI*440*t):s=44100:d=2",
               "-c:a", "pcm_s16le", bed)
            export(video, voice, out, bed)
            self.assert_peak_headroom(out)

    def test_voice_only_aac_leaves_true_peak_headroom(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            video, voice, out = root / "in.mp4", root / "voice.wav", root / "out.mp4"
            ff("-f", "lavfi", "-i", "color=s=128x72:d=2",
               "-f", "lavfi", "-i", "sine=d=2", "-c:v", "mpeg4", "-c:a", "aac", video)
            ff("-f", "lavfi", "-i", "aevalsrc=0.999*sin(2*PI*660*t):s=48000:d=1.5",
               "-c:a", "pcm_s16le", voice)
            export(video, voice, out)
            self.assert_peak_headroom(out)

    def assert_peak_headroom(self, out):
        measured = sp.run(["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-i", str(out),
                           "-map", "0:a:1", "-af", "ebur128=peak=true", "-f", "null", "-"],
                          capture_output=True, text=True, check=True)
        peak = re.search(r"True peak:\s+Peak:\s+(-?\d+(?:\.\d+)?) dBFS", measured.stderr)
        self.assertIsNotNone(peak)
        self.assertGreater(float(peak[1]), -4.0)
        self.assertLess(float(peak[1]), -0.7)

    def test_stereo_background_stays_stereo(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            video, voice, bed, out = [root / name for name in
                                      ("in.mp4", "voice.wav", "bed.wav", "out.mp4")]
            ff("-f", "lavfi", "-i", "color=s=128x72:d=2",
               "-f", "lavfi", "-i", "sine=d=2",
               "-c:v", "mpeg4", "-c:a", "aac", video)
            ff("-f", "lavfi", "-i", "sine=frequency=800:d=1", voice)
            # Deliberately different L/R frequencies so a dual-mono result fails.
            ff("-f", "lavfi", "-i", "aevalsrc=0.15*sin(2*PI*440*t)|0.15*sin(2*PI*660*t):d=2",
               "-c:a", "pcm_s16le", bed)
            export(video, voice, out, bed)
            streams = [t for t in probe(out) if t["codec_type"] == "audio"]
            self.assertEqual(streams[1]["channels"], 2)
            self.assertEqual(streams[1]["disposition"]["default"], 1)
            # Decode both channels after narration ended; they must remain distinct.
            def channel(index):
                return sp.check_output(["ffmpeg", "-nostdin", "-v", "error", "-ss", "1.2",
                    "-i", str(out), "-map", "0:a:1", "-af", f"pan=mono|c0=c{index}",
                    "-f", "s16le", "-"])
            self.assertNotEqual(channel(0), channel(1))
            for mapping in ("0:a:0", "0:v:0"):
                def digest(path):
                    return sp.check_output(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path),
                        "-map", mapping, "-c", "copy", "-f", "hash", "-"])
                self.assertEqual(digest(video), digest(out))
