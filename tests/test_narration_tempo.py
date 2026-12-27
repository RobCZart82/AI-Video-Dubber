# SPDX-License-Identifier: GPL-3.0-or-later
import json
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from source.dub import narrate, narration_text


class TempoTests(unittest.TestCase):
    def test_negated_phrases_keep_their_scope(self):
        from source.narration_compact import compact_hungarian
        for sentence in ("Nem azt gondolom, hogy rossz.", "Nem abban az esetben, ha zajos.",
                         "Én sem azt hiszem, hogy rossz.", "NEM csak annak érdekében, hogy jó legyen."):
            self.assertEqual(compact_hungarian(sentence), sentence)
        self.assertEqual(compact_hungarian("Azt gondolom, hogy nem rossz."), "Szerintem nem rossz.")
        self.assertEqual(compact_hungarian("Nem rossz. Abban az esetben, ha jó."),
                         "Nem rossz. Ha jó.")

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.srt = self.root / "text.srt"
        self.srt.write_text("1\n00:00:00,000 --> 00:00:01,000\nTest\n")
        self.voice = self.root / "voice.wav"

    def synth(self, samples, fitted=None, cap=1.0):
        with patch("source.dub.sp.run"), patch("source.dub.sp.check_output",
                side_effect=[b"\x01\x00" * samples, b"\x01\x00" * (fitted or 0)]) as ff:
            narrate(self.srt, self.root / "model", self.voice, self.root, max_tempo=cap)
            return ff

    def test_overlong_pool_retries_once_without_moving_cues(self):
        self.srt.write_text("1\n00:00:00,000 --> 00:00:01,000\nOne\n\n"
                            "2\n00:00:01,000 --> 00:00:02,000\nTwo\n")
        report = self.root / "fallback.json"
        long = b"\x01\x00" * 150000
        short = b"\x02\x00" * 24000
        with patch("source.dub.sp.run"), patch("source.dub.sp.check_output",
                                              side_effect=[long, long, short]):
            narrate(self.srt, self.root / "model", self.voice, self.root, share_time=True,
                    protect_gaps=True, fallback_report=report, max_tempo=1.25, explain_fallbacks=True)
        result = json.loads(report.read_text())
        self.assertEqual(result["adjustments"], [])
        self.assertEqual(result["intervals"], [[0, 1000]])
        self.assertEqual(result["details"], [{
            "start_ms": 0, "end_ms": 1000, "required_tempo": 3.125,
            "full_frames_48k": 150000,
            "max_tempo": 1.25, "reason": "tempo_limit"}])
        with wave.open(str(self.voice)) as audio:
            self.assertEqual(audio.readframes(72000), bytes(96000) + short)

    def test_no_fit_still_reports_the_required_tempo(self):
        report = self.root / "failed.json"
        with patch("source.dub.sp.run"), patch("source.dub.sp.check_output",
                                              return_value=b"\x01\x00" * 72000):
            with self.assertRaisesRegex(ValueError, "No narration fits"):
                narrate(self.srt, self.root / "model", self.voice, self.root,
                        fallback_report=report, protect_gaps=True, max_tempo=1.25,
                        explain_fallbacks=True)
        result = json.loads(report.read_text())
        self.assertEqual(result["status"], "no_narration_fits")
        self.assertEqual(result["intervals"], [[0, 1000]])
        self.assertEqual(result["details"][0]["required_tempo"], 1.5)

    def test_usb_retry_only_above_cap_with_protected_gaps(self):
        self.srt.write_text("1\n00:00:00,000 --> 00:00:01,000\nUSB-C\n\n"
                            "2\n00:00:02,000 --> 00:00:03,000\nUSB-n\n", encoding="utf-8")
        report = self.root / "fallback.json"
        clips = [b"\x01\x00" * count for count in (61000, 46000, 60000)]
        with patch("source.dub.sp.run") as synth, \
                patch("source.dub.sp.check_output", side_effect=clips), \
                patch("source.dub.change_tempo", return_value=clips[1]) as tempo:
            narrate(self.srt, self.root / "model", self.voice, self.root,
                    max_tempo=1.25, protect_gaps=True, compact_hu=True, fallback_report=report)
        self.assertEqual([c.kwargs["input"].decode().strip() for c in synth.call_args_list],
                         ["ú es bé cé", "úesbécé", "ú es bén"])
        tempo.assert_called_once_with(clips[2], 1.25)
        self.assertEqual(json.loads(report.read_text()), [])
        with wave.open(str(self.voice)) as audio:
            audio.setpos(48000)
            self.assertFalse(any(audio.readframes(48000)))

    def test_strict_default(self):
        with self.assertRaisesRegex(ValueError, "required tempo"):
            self.synth(50000)

    def test_fitting(self):
        ff = self.synth(55000, 47000, 1.25)
        self.assertIn("atempo=", str(ff.call_args.args[0]))
        with wave.open(str(self.voice), "rb") as audio:
            self.assertEqual(audio.getnframes(), 47000)

    def test_excessive_tempo_rejected(self):
        with self.assertRaisesRegex(ValueError, "exceeds"):
            self.synth(65000, 47000, 1.25)

    def test_filter_overrun_rejected(self):
        with self.assertRaisesRegex(ValueError, "Shorten"):
            self.synth(55000, 48001, 1.25)

    def test_adaptive_filter_overrun_retries_original_pcm_once(self):
        self.srt.write_text("1\n00:00:00,000 --> 00:00:00,120\nOne\n\n"
                            "2\n00:00:00,200 --> 00:00:00,300\nTwo\n")
        original = b"\x01\x00" * 6912
        overrun = b"\x02\x00" * 5819
        second = b"\x04\x00" * 4800
        for frames, value in [(5601, 3), (5760, 3), (5761, 3), (5500, 0)]:
            with self.subTest(frames=frames, value=value):
                retry = bytes([value, 0]) * frames
                report = self.root / f"report-{frames}.json"
                with patch("source.dub.sp.run"), patch("source.dub.sp.check_output",
                        side_effect=[original, second]), patch("source.dub.change_tempo",
                        side_effect=[overrun, retry]) as fit:
                    narrate(self.srt, self.root / "model", self.voice, self.root,
                            max_tempo=1.25, protect_gaps=True, fallback_report=report,
                            explain_fallbacks=True)
                self.assertEqual(fit.call_count, 2)
                fit.assert_called_with(original, 1.25)
                data = json.loads(report.read_text())
                fits = frames <= 5760 and value != 0
                self.assertEqual(data["intervals"], [] if fits else [[0, 120]])
                if fits:
                    self.assertEqual(data["adjustments"][0]["tempo"], 1.25)
                    self.assertEqual(data["adjustments"][0]["output_frames_48k"], frames)
                else:
                    self.assertEqual(data["details"][0]["reason"], "still_too_long")
                with wave.open(str(self.voice)) as audio:
                    expected = retry if fits else b""
                    self.assertEqual(audio.readframes(14400), expected.ljust(19200, b"\0") + second)

    def test_no_acceleration_if_fits(self):
        ff = self.synth(47000, cap=1.25)
        self.assertEqual(ff.call_count, 1)

    def test_invalid_cap(self):
        for cap in (0.9, 2.1, float("nan")):
            with self.assertRaisesRegex(ValueError, "Maximum"):
                self.synth(47000, cap=cap)

    def test_ellipsis_normalization(self):
        for mark in ("...", "…", "....", "……"):
            self.assertEqual(narration_text("Várj" + mark), "Várj.")
            self.assertEqual(narration_text("Várj" + mark + " folytasd"), "Várj, folytasd")
        self.assertEqual(narration_text("1.25 dB. A. B."), "1.25 dB. A. B.")
        self.assertEqual(narration_text("pont pont pont"), "pont pont pont")
        with self.assertRaises(ValueError):
            narration_text("...")

    def test_piper_receives_normalized_text(self):
        original = "1\n00:00:00,000 --> 00:00:01,000\nVárj…\n"
        self.srt.write_text(original, encoding="utf-8")
        with patch("source.dub.sp.run") as piper, patch("source.dub.sp.check_output",
                return_value=b"\x01\x00" * 1000):
            narrate(self.srt, self.root / "model", self.voice, self.root)
        self.assertEqual(piper.call_args.kwargs["input"], "Várj.\n".encode())
        self.assertEqual(self.srt.read_text(encoding="utf-8"), original)

    def test_compaction_before_tempo_and_preserves_subtitle(self):
        original = "1\n00:00:00,000 --> 00:00:01,000\nAbban az esetben, ha nem 2.\n"
        self.srt.write_text(original, encoding="utf-8")
        with patch("source.dub.sp.run") as piper, patch("source.dub.sp.check_output",
                side_effect=[b"\x01\x00" * 65000, b"\x01\x00" * 45000]):
            narrate(self.srt, self.root / "model", self.voice, self.root,
                    max_tempo=1.25, compact_hu=True)
        self.assertEqual(piper.call_args.kwargs["input"], "Ha nem 2.\n".encode())
        self.assertEqual(self.srt.read_text(encoding="utf-8"), original)
        with wave.open(str(self.voice), "rb") as audio:
            self.assertEqual(audio.getnframes(), 45000)

    def test_compaction_never_drops_content(self):
        from source.narration_compact import compact_hungarian
        self.assertEqual(compact_hungarian("Jelen pillanatban nem 2 dB."), "Most nem 2 dB.")
        self.assertEqual(compact_hungarian('Azt mondta: "jelen pillanatban".'),
                         'Azt mondta: "jelen pillanatban".')
        self.assertEqual(compact_hungarian("A gitár 6 húros."), "A gitár 6 húros.")

    def test_hungarian_guitar_pronunciation(self):
        self.assertEqual(narration_text("STRATOCASTER, Humbucker…"),
                         "sztratokaszter, hámbákör.")
        self.assertEqual(narration_text("Stratocasterrel, humbucker-ekkel"),
                         "sztratokaszterrel, hámbákörekkel")
        untouched = "SuperHumbucker StratocasterX humbucker.wav 1.25 dB"
        self.assertEqual(narration_text(untouched), untouched)

    def test_guitar_spelling_only_changes_for_piper(self):
        original = "1\n00:00:00,000 --> 00:00:01,000\nStratocaster és humbucker.\n"
        self.srt.write_text(original, encoding="utf-8")
        with patch("source.dub.sp.run") as piper, patch("source.dub.sp.check_output",
                return_value=b"\x01\x00" * 1000):
            narrate(self.srt, self.root / "model", self.voice, self.root)
        self.assertEqual(piper.call_args.kwargs["input"], "sztratokaszter és hámbákör.\n".encode())
        self.assertEqual(self.srt.read_text(encoding="utf-8"), original)

class AdaptiveTests(unittest.TestCase):
    def test_borrow_and_restore_original(self):
        from source.pipeline import fallback_mask
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            text, report, audio = root/"test.srt", root/"report", root/"out.wav"
            text.write_text("1\n00:00:00,000 --> 00:00:01,000\nOne\n\n"
                            "2\n00:00:01,300 --> 00:00:02,300\nTwo\n\n"
                            "3\n00:00:02,300 --> 00:00:03,300\nThree\n")
            samples = [b"\x01\x00" * n for n in (60000, 96000, 48000)]
            with patch("source.dub.sp.run"), patch("source.dub.sp.check_output", side_effect=samples):
                narrate(text, root/"model", audio, root, fallback_report=report, max_tempo=1.25)
            missed = json.loads(report.read_text())
            self.assertEqual(missed, [[1300, 2300]])
            with wave.open(str(audio)) as stream:
                self.assertEqual(stream.getnframes(), 3300*48)
                stream.setpos(1300*48)
                self.assertFalse(any(stream.readframes(48000)))
            messages = []
            fallback_mask(text, missed, root/"mask", messages.append)
            self.assertNotIn("Two", (root/"mask").read_text())
            self.assertEqual(messages, ["AVD_ORIGINAL 00:00:01,300 - 00:00:02,300"])

class FullTranslationTests(unittest.TestCase):
    def test_mild_tempo_before_shortening_in_protected_auto_mode(self):
        for fitted_frames in (47000, 48001, 0):
            with self.subTest(fitted_frames=fitted_frames), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                text = root / "text.srt"
                text.write_text("1\n00:00:00,000 --> 00:00:01,000\nJelen pillanatban jó.\n",
                                encoding="utf-8")
                full = b"\x01\x00" * 52000
                fitted = b"\x02\x00" * fitted_frames
                short = b"\x03\x00" * 43000
                with patch("source.dub.sp.run") as piper, patch(
                        "source.dub.sp.check_output", side_effect=[full, fitted, short]) as ff:
                    narrate(text, root / "model", root / "voice.wav", root, compact_hu=True,
                            fallback_report=root / "report", protect_gaps=True, max_tempo=1.25,
                            explain_fallbacks=True)
                summary = json.loads((root / "report").read_text())
                self.assertEqual(summary["adjustments"], [{
                    "start_ms": 0, "end_ms": 1000, "output_start_ms": 0,
                    "output_frames_48k": 47000 if fitted_frames == 47000 else 43000,
                    "full_frames_48k": 52000, "tempo": 1.1 if fitted_frames == 47000 else 1.0,
                    "shortened": fitted_frames != 47000,
                }])
                self.assertIn("atempo=1.10000000", ff.call_args_list[1].args[0])
                self.assertEqual(piper.call_count, 1 if fitted_frames == 47000 else 2)
                with wave.open(str(root / "voice.wav")) as audio:
                    self.assertEqual(audio.readframes(50000), fitted if fitted_frames == 47000 else short)


class TailRetryTests(unittest.TestCase):
    def test_only_required_tail_removed_and_guard_retained(self):
        from source.dub import trim_quiet_tail
        speech = b"\x00\x01" * (1130 * 48)
        quiet = b"\xe0\xff" * (220 * 48)
        self.assertEqual(trim_quiet_tail(speech + quiet, 96000, 1.25),
                         speech + quiet[:120 * 96])
        for data in (speech + b"\xdf\xff" + quiet[2:], speech + quiet + quiet,
                     b"\x01\x00" * 64800, speech):
            self.assertEqual(trim_quiet_tail(data, 96000, 1.25), data)

    def test_opt_in_records_recovery_without_crossing_window(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            text = root / "text.srt"
            text.write_text("1\n00:00:00,000 --> 00:00:01,000\nTest\n")
            full = b"\x00\x01" * 40800 + bytes(12000 * 2)
            with patch("source.dub.sp.run"), patch("source.dub.sp.check_output", return_value=full):
                narrate(text, root / "model", root / "voice.wav", root, protect_gaps=True,
                        fallback_report=root / "report", explain_fallbacks=True, retry_quiet_tail=True)
            result = json.loads((root / "report").read_text())
            self.assertEqual(result["intervals"], [])
            self.assertEqual(result["adjustments"][0]["quiet_tail_frames_removed"], 4800)
            with wave.open(str(root / "voice.wav")) as audio:
                self.assertEqual(audio.readframes(50000), full[:96000])


class ApprovedGapTests(unittest.TestCase):
    def test_only_approved_silence_can_extend_a_full_cue(self):
        for case in ("both", "sound", "protected", "unlabelled"):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                srt, labels = root / "text.srt", root / "labels.srt"
                srt.write_text("1\n00:00:01,000 --> 00:00:02,000\nTest\n")
                label = "protected" if case == "protected" else "safe"
                start = "250" if case == "unlabelled" else "000"
                labels.write_text("1\n00:00:00,000 --> 00:00:01,000\nsafe\n\n"
                                  f"2\n00:00:02,{start} --> 00:00:03,000\n{label}\n")
                pcm = bytearray(4000 * 4)
                if case == "sound":
                    pcm[2050 * 4 + 2] = 1
                with wave.open(str(root / "original.wav"), "wb") as stream:
                    stream.setparams((2, 2, 1000, 0, "NONE", "not compressed"))
                    stream.writeframes(pcm)
                full = b"\x01\x00" * 96000
                with patch("source.dub.sp.run"), patch("source.dub.sp.check_output", return_value=full):
                    def run():
                        narrate(srt, root / "model", root / "voice.wav", root,
                                fallback_report=root / "report", explain_fallbacks=True,
                                protect_gaps=True, gap_audio=root / "original.wav", gap_labels=labels)
                    if case != "both":
                        with self.assertRaisesRegex(ValueError, "No narration fits"):
                            run()
                        continue
                    run()
                adjustment = json.loads((root / "report").read_text())["adjustments"][0]
                self.assertEqual(adjustment["approved_after_ms"], 700)
                self.assertEqual(adjustment["approved_before_ms"], 300)
                with wave.open(str(root / "voice.wav")) as audio:
                    self.assertEqual(audio.readframes(200000), bytes(700 * 96) + full)

    def test_protected_label_checks_original_cue_and_final_pcm(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            srt, labels = root / "text.srt", root / "labels.srt"
            srt.write_text("1\n00:00:01,000 --> 00:00:02,000\nTest\n")
            with wave.open(str(root / "original.wav"), "wb") as stream:
                stream.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
                stream.writeframes(bytes(3000 * 96))

            def run():
                narrate(srt, root / "model", root / "voice.wav", root,
                        fallback_report=root / "report", explain_fallbacks=True,
                        protect_gaps=True, gap_audio=root / "original.wav", gap_labels=labels)

            with patch("source.dub.sp.run") as piper, patch(
                    "source.dub.sp.check_output", return_value=b"\x01\x00" * 48000):
                labels.write_text("1\n00:00:00,000 --> 00:00:01,001\nprotected\n")
                with self.assertRaisesRegex(ValueError, "overlaps protected"):
                    run()
                piper.assert_not_called()
                labels.write_text("1\n00:00:00,000 --> 00:00:01,000\nprotected\n")
                # Even an erroneous plan must not publish narration over a protected segment.
                with patch("source.silence_audit.approved_capacity", return_value={(1000, 2000): (100, 0)}), \
                        patch("source.dub.sp.check_output", return_value=b"\x01\x00" * 52800):
                    with self.assertRaisesRegex(ValueError, "not silent"):
                        run()
                self.assertFalse((root / "report").exists())
                run()
                with wave.open(str(root / "voice.wav")) as audio:
                    self.assertEqual(audio.readframes(48000), bytes(96000))


class ReviewedAlternativeTests(unittest.TestCase):
    def test_only_rescue_missed_cue_inside_original_boundaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            text, short = root / "text.srt", root / "short.srt"
            text.write_text("1\n00:00:00,000 --> 00:00:01,000\nLong\n\n"
                            "2\n00:00:02,000 --> 00:00:03,000\nFits\n")
            short.write_text(text.read_text().replace("Long", "Short").replace("Fits", "Unused"))
            options = dict(fallback_report=root / "report", max_tempo=1.25, protect_gaps=True,
                           explain_fallbacks=True, reviewed_short=short, include_script=True)
            samples = [b"\x01\x00" * n for n in (72000, 54000, 47500, 46000)]
            with patch("source.dub.sp.run") as piper, patch("source.dub.sp.check_output", side_effect=samples):
                narrate(text, root / "model", root / "voice.wav", root, **options)
            self.assertEqual([c.kwargs["input"] for c in piper.call_args_list],
                             [b"Long\n", b"Short\n", b"Fits\n"])
            report = json.loads((root / "report").read_text())
            self.assertEqual(report["intervals"], [])
            self.assertEqual([(r["choice"], r["spoken"]) for r in report["script"]],
                             [("reviewed", "Short"), ("full", "Fits")])
            self.assertEqual(report["adjustments"][0]["reviewed_alternative_frames_48k"], 54000)
            self.assertLessEqual(report["adjustments"][0]["tempo"], 1.25)
            with wave.open(str(root / "voice.wav"), "rb") as wav:
                wav.setpos(48000)
                self.assertFalse(any(wav.readframes(48000)))
            short.write_text(short.read_text().replace("01,000", "01,001"))
            with self.assertRaisesRegex(ValueError, "match an original cue"):
                narrate(text, root / "model", root / "bad.wav", root, **options)

    def test_reviewed_filter_overrun_uses_unmodified_alternative(self):
        for frames, value in [(5760, 3), (5761, 3), (5601, 0)]:
            with self.subTest(frames=frames, value=value), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                text, short = root / "text.srt", root / "short.srt"
                text.write_text("1\n00:00:00,000 --> 00:00:00,120\nLong\n\n"
                                "2\n00:00:00,200 --> 00:00:00,300\nNext\n")
                short.write_text("1\n00:00:00,000 --> 00:00:00,120\nShort\n")
                alternative = bytes([1, 0]) * 6912
                retry = bytes([value, 0]) * frames
                following = bytes([4, 0]) * 4800
                with patch("source.dub.sp.run"), patch("source.dub.sp.check_output",
                        side_effect=[bytes([5, 0]) * 9000, alternative, following]), patch(
                        "source.dub.change_tempo", side_effect=[bytes([2, 0]) * 5819, retry]) as fit:
                    narrate(text, root / "model", root / "out.wav", root, reviewed_short=short,
                            fallback_report=root / "report", max_tempo=1.25,
                            protect_gaps=True, explain_fallbacks=True)
                self.assertEqual(fit.call_count, 2)
                fit.assert_called_with(alternative, 1.25)
                data = json.loads((root / "report").read_text())
                fits = frames <= 5760 and value != 0
                self.assertEqual(data["intervals"], [] if fits else [[0, 120]])
                if fits:
                    change = data["adjustments"][0]
                    self.assertEqual(change["reviewed_alternative_frames_48k"], 6912)
                    self.assertEqual(change["tempo"], 1.25)
                else:
                    self.assertEqual(data["adjustments"], [])
                with wave.open(str(root / "out.wav")) as audio:
                    expected = retry if fits else b""
                    self.assertEqual(audio.readframes(14400), expected.ljust(19200, b"\0") + following)

    def test_silent_or_long_alternative_does_not_replace_original(self):
        for frames, value in [(47000, 0), (65000, 1)]:
            with self.subTest(frames=frames), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                text, short = root / "text.srt", root / "short.srt"
                text.write_text("1\n00:00:00,000 --> 00:00:01,000\nLong\n")
                short.write_text(text.read_text().replace("Long", "Short"))
                with patch("source.dub.sp.run"), patch("source.dub.sp.check_output",
                        side_effect=[b"\x01\x00" * 72000, bytes([value, 0]) * frames]):
                    with self.assertRaisesRegex(ValueError, "No narration fits"):
                        narrate(text, root / "model", root / "out.wav", root, reviewed_short=short,
                                fallback_report=root / "report", max_tempo=1.25,
                                protect_gaps=True, explain_fallbacks=True)
                self.assertEqual(json.loads((root / "report").read_text())["intervals"], [[0, 1000]])
