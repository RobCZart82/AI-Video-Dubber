import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from source.translation_review import review, difference, negation_markers, narration_fallback_details


class TranslationReviewTests(unittest.TestCase):
    def test_grouped_cues_and_gap(self):
        report = review([(0, 100, "a"), (200, 300, "b")], [(0, 300, "c")])
        self.assertEqual(report["coverage_percent"], 100)
        self.assertEqual(report["target_outside_source_intervals_ms"], [(100, 200)])

    def test_missing_and_partial(self):
        report = review([(0, 100, "a"), (200, 300, "b")], [(25, 75, "x")])
        self.assertEqual(report["uncovered_source_ms"], 150)
        self.assertEqual(report["coverage_percent"], 25)
        self.assertEqual(report["uncovered_source_intervals_ms"], [(0, 25), (75, 100), (200, 300)])

    def test_empty_target(self):
        self.assertEqual(review([(0, 100, "a")], [])["coverage_percent"], 0)

    def test_spanning_interval(self):
        self.assertEqual(difference([(0, 10), (20, 30), (40, 50)], [(0, 45)]), [(45, 50)])

    def test_adjacent(self):
        self.assertEqual(difference([(0, 100)], [(0, 50), (50, 100)]), [])

    def test_numeric_grouped_and_repeated(self):
        report = review([(0, 100, "2"), (200, 300, "2 and 50")],
                        [(0, 300, "2 és 50")])
        self.assertEqual(report["numeric_token_warnings"],
                         [{"interval_ms": [0, 300], "source_only": {"2": 1},
                           "target_only": {}}])

    def test_numeric_not_cancelled_across_adjacent_cues(self):
        report = review([(0, 100, "12"), (100, 200, "24")],
                        [(0, 100, "24"), (100, 200, "12")])
        self.assertEqual(len(report["numeric_token_warnings"]), 2)

    def test_reversed_numeric_range_order_is_reported(self):
        report = review([(0, 100, "Raise from 20 Hz to 40 Hz.")],
                        [(0, 100, "Emeld 40 Hz-ről 20 Hz-re.")])
        self.assertEqual(report["numeric_token_warnings"], [{
            "interval_ms": [0, 100],
            "source_only": {},
            "target_only": {},
            "order_mismatch": True,
        }])

    def test_range_endpoints_and_progress(self):
        from source.pipeline import report_translation_checks

        for left, right in (
            ("Raise from 20 to 40.", "Emeld 40-ről 20-ra."),
            ("From 20 Hz to 40 Hz", "40 Hz-től 20 Hz-ig"),
            ("Lower from 80 to 30", "Csökkentsd 30-ról 80-ra"),
            ("From −6 dB to +3 dB", "+3 dB-ről -6 dB-re"),
            ("From 10% to 15%", "15%-ról 10%-ra"),
        ):
            with self.subTest(right=right):
                result = review([(0, 100, left)], [(0, 100, right)])
                messages = []
                report_translation_checks(result, messages.append)
                self.assertTrue(result["numeric_token_warnings"][0]["order_mismatch"])
                self.assertTrue(json.loads(messages[0].split(" ", 5)[5])["order_mismatch"])

    def test_range_order_local_to_endpoints(self):
        for left, right in (
            ("From 20 Hz to 40 Hz", "20 Hz-től 40 Hz-ig"),
            ("From 80 to 30", "80-ról 30-ra"),
            ("5%: from 20 Hz to 40 Hz", "20 Hz-ről 40 Hz-re, 5%"),
            ("From 20 to 40", "40-re emeld 20-ról"),
        ):
            with self.subTest(right=right):
                self.assertEqual(review([(0, 100, left)], [(0, 100, right)])
                                 ["numeric_token_warnings"], [])

    def test_numeric_locale_is_advisory(self):
        report = review([(0, 100, "1.5 mm")], [(0, 100, "1,5 mm")])
        self.assertEqual(report["numeric_token_warnings"][0]["source_only"], {"1.5": 1})

    def test_numeric_matching_split(self):
        report = review([(0, 100, "12 and 50")],
                        [(0, 50, "12"), (50, 100, "50")])
        self.assertEqual(report["numeric_token_warnings"], [])

    def test_numeric_missing_target(self):
        self.assertEqual(review([(0, 100, "42")], [])["numeric_token_warnings"][0]["source_only"],
                         {"42": 1})

    def test_negation_warnings_are_advisory_and_local(self):
        cases = (
            ("Don't raise the pickup.", "Emeld meg a hangszedőt.", "possible_missing_negation"),
            ("Raise the pickup.", "Ne emeld meg a hangszedőt.", "possible_added_negation"),
            ("Don’t raise the pickup.", "Ne emeld meg a hangszedőt.", None),
            ("Neither deal went forward.", "Egyik üzlet sem haladt előre.", None),
            ("None of them worked.", "Mind működött.", "possible_missing_negation"),
            ("Nobody played.", "Senki sem játszott.", None),
            ("Nowhere to play.", "Van hol játszani.", "possible_missing_negation"),
            ("Nor did he.", "Ő sem.", None),
            ("Nonetheless, play.", "Mégis játssz.", None),
            ("It is never loud.", "Sosem hangos.", None),
            ("Play without a pick.", "Pengető nélkül játssz.", None),
            ("Not only the thumb.", "Nemcsak a hüvelykujj.", None),
            ("No. 3 is here.", "A 3. itt van.", None),
            ("Practice this, right?", "Gyakorold ezt, nem?", None),
        )
        for english, hungarian, flag in cases:
            with self.subTest(english=english):
                result = review([(0, 100, english)], [(0, 100, hungarian)])
                self.assertEqual(result["language_warnings"],
                                 [{"interval_ms": [0, 100], "flags": [flag]}] if flag else [])
                self.assertEqual(result["coverage_percent"], 100)
        self.assertEqual(negation_markers("No doubt, it works.", "Kétségtelenül működik."), (False, False))

    def test_song_title_warning_requires_guitar_context_and_missing_title(self):
        for context, target, warn in [
            ("Guitar technique", "Pénz a semmiért", True),
            ("Guitar technique", "A Money for Nothing című dal", False),
            ("They got", "Ingyenpénzt kaptak", False),
        ]:
            result = review([(0, 100, context + " money for nothing.")], [(0, 100, target)])
            flags = [flag for row in result["language_warnings"] for flag in row["flags"]]
            self.assertEqual("check_term:money_for_nothing" in flags, warn)

    def test_negation_is_checked_per_overlapping_group(self):
        result = review([(0, 100, "Don't play."), (100, 200, "Play now.")],
                        [(0, 100, "Játssz."), (100, 200, "Ne játssz.")])
        self.assertEqual(result["language_warnings"], [
            {"interval_ms": [0, 100], "flags": ["possible_missing_negation"]},
            {"interval_ms": [100, 200], "flags": ["possible_added_negation"]},
        ])

    def test_negation_warning_does_not_fail_or_modify_cli_inputs(self):
        with tempfile.TemporaryDirectory() as folder:
            source, target = Path(folder) / "en.srt", Path(folder) / "hu.srt"
            source.write_text("1\n00:00:00,000 --> 00:00:01,000\nDon't play.\n", encoding="utf-8")
            target.write_text("1\n00:00:00,000 --> 00:00:01,000\nJátssz.\n", encoding="utf-8")
            original = target.read_bytes()
            result = subprocess.run([sys.executable, "-m", "source.translation_review", str(source),
                                     str(target), "--strict-timing"], capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(result.stdout)["language_warnings"][0]["flags"],
                             ["possible_missing_negation"])
            self.assertEqual(target.read_bytes(), original)


class AudioReviewTests(unittest.TestCase):
    def test_opposite_audio_level_instructions_require_matching_controls(self):
        for english, hungarian, expected in (
            ("Turn the gain up.", "Csökkentsd az erősítést.", True),
            ("Lower your volume.", "Tekerd fel a hangerőt.", True),
            ("Turn down the gain.", "Növeld a gain-t.", True),
            ("Increase the volume.", "Emeld a hangerőt.", False),
            ("Turn down the gain.", "Emeld a hangerőt.", False),
            ("Do not lower the volume.", "Ne emeld a hangerőt.", False),
            ("Raise the volume and lower the volume.", "Vedd le a hangerőt.", False),
            ("Turn up the volume.", "Növeld a hangerőt, majd vedd le a hangerőt.", False),
        ):
            with self.subTest(english=english, hungarian=hungarian):
                warnings = review([(100, 200, english)], [(100, 200, hungarian)])["language_warnings"]
                self.assertEqual(warnings, [{"interval_ms": [100, 200],
                                             "flags": ["possible_reversed_audio_level"]}]
                                 if expected else [])

    def test_literal_audio_terms(self):
        for english, hungarian, flag in (
            ("Turn down the gain.", "Vedd le a nyereményt.", "check_term:audio_gain"),
            ("The amp cleans up.", "Az erősítő feltakarít.", "check_term:clean_tone"),
            ("He cleans up.", "Feltakarít.", None),
            ("Turn the gain up.", "Növeld az erősítést.", None),
        ):
            warnings = review([(0, 100, english)], [(0, 100, hungarian)])["language_warnings"]
            self.assertEqual(warnings, [{"interval_ms": [0, 100], "flags": [flag]}] if flag else [])

    def test_guitar_false_friends_and_untranslated_terms_are_advisory(self):
        cases = (
            ("Play a sustained note on the guitar.", "Játssz egy tartós jegyzetet.", "musical_note"),
            ("Cut the guitar nut.", "Vágd meg a diót.", "guitar_nut"),
            ("Check the neck relief on the guitar.", "Ellenőrizd a megkönnyebbülést.", "neck_relief"),
            ("Fender guitar.", "Lökhárító gitár.", "fender_brand"),
            ("The Mexican Squires are guitars.", "A mexikói vadászgépek.", "squier_brand"),
            ("A Squire Sonic guitar.", "A Sonic úr.", "squier_brand"),
            ("Guitar pickups.", "A pickups itt vannak.", "untranslated_pickups"),
            ("Guitar frets.", "A frets itt vannak.", "untranslated_frets"),
        )
        for english, hungarian, term in cases:
            with self.subTest(term=term):
                result = review([(0, 100, english)], [(0, 100, hungarian)])
                self.assertEqual(result["coverage_percent"], 100)
                self.assertIn("check_term:" + term, result["language_warnings"][0]["flags"])

    def test_guitar_term_warnings_respect_context(self):
        for english, hungarian in (
            ("The car fender.", "A lökhárító."),
            ("The guitar nut is properly cut.", "A felső nyereg jól van bevágva."),
            ("A guitar plays a sustained note.", "A gitár kitartott hangot játszik."),
            ("The guitarist felt relief.", "A gitáros megkönnyebbült."),
            ("The squire served the knight.", "A földesúr szolgálta a lovagot."),
            ("Mr Squire repaired a Fender guitar.", "Squire úr Fender gitárt javított."),
            ("Collectors hunt for early Japanese Squires.", "A gyűjtők korai japán Squier gitárokra vadásznak."),
            ("The Squier guitar attracted hunters.", "A Squier gitár vadászokat vonzott."),
        ):
            with self.subTest(english=english):
                self.assertEqual(review([(0, 100, english)], [(0, 100, hungarian)])
                                 ["language_warnings"], [])


class NarrationFallbackReviewTests(unittest.TestCase):
    def test_pairs_touching_and_partial_cues_without_including_neighbors(self):
        source = [(0, 100, "first"), (100, 200, "second"), (200, 300, "third")]
        target = [(0, 150, "első kettő"), (150, 300, "második rész")]
        details = narration_fallback_details(source, target, [[100, 200], [250, 280]])
        self.assertEqual(details, [
            {"interval_ms": [100, 200],
             "source_cues": [{"interval_ms": [100, 200], "text": "second"}],
             "target_cues": [{"interval_ms": [0, 150], "text": "első kettő"},
                             {"interval_ms": [150, 300], "text": "második rész"}]},
            {"interval_ms": [250, 280],
             "source_cues": [{"interval_ms": [200, 300], "text": "third"}],
             "target_cues": [{"interval_ms": [150, 300], "text": "második rész"}]},
        ])

    def test_missing_cues_and_empty_report(self):
        self.assertEqual(narration_fallback_details([(0, 100, "a")], [], [[150, 200]]),
                         [{"interval_ms": [150, 200], "source_cues": [], "target_cues": []}])
        self.assertEqual(narration_fallback_details([], [], []), [])

    def test_invalid_fallback_intervals(self):
        for value in (None, {}, [[0]], [[0, 0]], [[-1, 2]], [[True, 2]],
                      [[0, 2.5]], [[5, 10], [9, 15]], [[10, 20], [0, 5]]):
            with self.subTest(value=value), self.assertRaises(ValueError):
                narration_fallback_details([], [], value)

    def test_cli_report_is_opt_in_and_does_not_change_inputs(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source, target, fallback = (root / n for n in ("en.srt", "hu.srt", "fallback.json"))
            source.write_text("1\n00:00:00,000 --> 00:00:01,000\nPlay softly.\n", encoding="utf-8")
            target.write_text("1\n00:00:00,000 --> 00:00:01,000\nJátssz halkan.\n", encoding="utf-8")
            fallback.write_text("[[0, 1000]]", encoding="utf-8")
            original = [p.read_bytes() for p in (source, target, fallback)]
            command = [sys.executable, "-m", "source.translation_review", str(source), str(target)]
            plain = subprocess.run(command, capture_output=True, text=True, check=True)
            self.assertNotIn("narration_fallbacks", json.loads(plain.stdout))
            result = subprocess.run(command + ["--narration-fallbacks", str(fallback)],
                                    capture_output=True, text=True, check=True)
            detail = json.loads(result.stdout)["narration_fallbacks"][0]
            self.assertEqual(detail["source_cues"][0]["text"], "Play softly.")
            self.assertEqual(detail["target_cues"][0]["text"], "Játssz halkan.")
            self.assertEqual([p.read_bytes() for p in (source, target, fallback)], original)
            fallback.write_text('{"intervals":[[0,1000]],"details":[],"adjustments":[]}', encoding="utf-8")
            detailed = subprocess.run(command + ["--narration-fallbacks", str(fallback)],
                                      capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(result.stdout), json.loads(detailed.stdout))
            fallback.write_text("{}", encoding="utf-8")
            invalid = subprocess.run(command + ["--narration-fallbacks", str(fallback)],
                                     capture_output=True, text=True)
            self.assertEqual(invalid.returncode, 2)


class ExpressionTests(unittest.TestCase):
    def test_swapped_attachments(self):
        for left, right in [("1/2", "2/1"), ("C# then D", "C majd D♯"),
                            ("5% then 10", "5 majd 10%"), ("48 kHz, 96 Hz", "48 Hz, 96 kHz"),
                            ("250 kΩ, 22 nF", "250 nF, 22 kΩ"), ("+6 dB, +12", "+6, +12 dB")]:
            with self.subTest(left=left):
                data = review([(0, 100, left)], [(0, 100, right)])
                self.assertEqual(data["numeric_token_warnings"][0]["interval_ms"], [0, 100])

    def test_equivalent_expression_format(self):
        data = review([(0, 100, "C# 48 kHz 5% 1/2")], [(0, 100, "1 / 2 5 % 48kHz C♯")])
        self.assertFalse(data["numeric_token_warnings"])


class MotivationTests(unittest.TestCase):
    def test_optional_action_and_prohibition_are_distinct(self):
        for left, right, warn in [
            ("You don’t have to unplug it.", "Nem szabad kihúznod.", True),
            ("You do not need to play.", "Tilos játszanod.", True),
            ("You mustn't unplug it.", "Nem kell kihúznod.", True),
            ("You must not play.", "Nem kötelező játszanod.", True),
            ("You don't need to play.", "Nem kell játszanod.", False),
            ("You must not only play but also sing. Never stop.", "Nem kell csak játszanod. Soha ne állj meg.", False),
            ("You must not play.", "Tilos játszanod.", False),
            ("You don't have to play but must not leave.", "Nem kell játszanod, de tilos elmenned.", False),
            ("You must not play.", "Nem kell és nem szabad játszanod.", False),
        ]:
            with self.subTest(left=left, right=right):
                result = review([(0, 100, left)], [(0, 100, right)])
                expected = [{"interval_ms": [0, 100], "flags": ["check_obligation"]}] if warn else []
                self.assertEqual(result["language_warnings"], expected)

    def test_motivation_is_not_obligation(self):
        source = [(0, 100, "You've got to really want to learn.")]
        result = review(source, [(0, 100, "Muszáj tanulnod.")])
        self.assertIn("check_motivation", result["language_warnings"][0]["flags"])
        self.assertFalse(review(source, [(0, 100, "Nagyon kell akarnod a tanulást.")])["language_warnings"])
        self.assertFalse(review([(0, 100, "You have to learn.")],
                                [(0, 100, "Muszáj tanulnod.")])["language_warnings"])


class NarrationCoverageTests(unittest.TestCase):
    def test_partial_fallback_excludes_gap_and_reports_mismatch(self):
        cues = [(100, 400, "A"), (600, 800, "B")]
        data = review(cues, cues, narration_fallbacks=[[300, 700]])
        self.assertEqual(data["coverage_percent"], 100)
        self.assertEqual(data["narration_coverage"], {
            "target_ms": 500, "narrated_window_ms": 300, "retained_window_ms": 200,
            "fallback_outside_target_ms": 200, "percent": 60.0})

    def test_draft_empty_and_complete_are_distinct(self):
        cue = [(0, 100, "A")]
        self.assertNotIn("narration_coverage", review(cue, cue))
        for target, missed, expected in [([], [], None), (cue, [], 100), (cue, [[0, 100]], 0)]:
            data = review(cue, target, narration_fallbacks=missed)
            self.assertEqual(data["narration_coverage"]["percent"], expected)
