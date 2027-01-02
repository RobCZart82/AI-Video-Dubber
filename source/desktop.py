# SPDX-License-Identifier: GPL-3.0-or-later
"""Code-only Qt desktop frontend for the existing offline commands."""

import sys

from pathlib import Path

from .translation_review import review_files
from .dub import cues
from .version import VERSION

from PySide6.QtCore import QProcess, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

ROOT = Path(__file__).resolve().parent.parent
STEPS = [
    ("1    Transcribe English", "video", "English subtitles (*.srt)", "en.srt"),
    ("2    Translate to Hungarian", "english", "Hungarian subtitles (*.srt)", "hu.srt"),
    ("3    Generate narration", "hungarian", "Wave audio (*.wav)", "hu.wav"),
    ("4    Export bilingual MP4", "video", "Video (*.mp4)", "bilingual.mp4"),
    ("Optional: Detect source speech mask", "video", "Subtitles (*.srt)", "speech.srt"),
    ("Optional: Separate background (experimental)", "video", "Wave audio (*.wav)", "background.wav"),
]
FIELDS = {
    "video": ("English video", "Video (*.mp4 *.mov *.mkv)"),
    "assets": ("Models folder", ""),
    "english": ("English subtitles", "Subtitles (*.srt)"),
    "phrases": ("Reviewed phrases (optional)", "JSON (*.json)"),
    "hungarian": ("Hungarian subtitles", "Subtitles (*.srt)"),
    "voice": ("Hungarian narration", "Audio (*.wav)"),
    "bed": ("Background (optional)", "Audio (*.wav *.flac)"),
    "speech_mask": ("Reviewed source speech mask (optional)", "Subtitles (*.srt)"),
    "protected": ("Protected demonstrations (optional)", "Subtitles (*.srt)"),
    "mrx": ("Extracted pinned MERL MRX folder", ""),
}
VISIBLE = [
    ["video", "assets"],
    ["english", "assets", "phrases"],
    ["hungarian", "assets", "english", "protected"],
    ["video", "voice", "speech_mask", "bed", "protected"],
    ["video", "assets"],
    ["video", "mrx"],
]


def command(step, values, out):
    def need(k):
        if not values[k] or not Path(values[k]).exists():
            raise ValueError("Select " + FIELDS[k][0])
        return Path(values[k]).resolve()

    src = need(STEPS[step][1])
    module = "source.dub"
    if step == 0:
        args = ["transcribe", src, need("assets") / "whisper/ggml-base.en.bin", out]
    elif step == 1:
        module = "source.translate"
        args = [src, need("assets") / "opus", out]
        if values["phrases"]:
            args += ["--phrases", need("phrases")]
    elif step == 2:
        args = ["speak", src, need("assets") / "imre/hu_HU-imre-medium.onnx", out]
    elif step == 4:
        args = ["detect-speech", src, need("assets") / "vad/ggml-silero-v5.1.2.bin", out]
    elif step == 5:
        args = ["separate-background", src, need("mrx"), out]
    else:
        args = ["export", src, need("voice"), out]
        if values.get("speech_mask"):
            args += ["--speech-mask", need("speech_mask")]
        if values["bed"]:
            args += ["--bed", need("bed")]
        gain = values.get("bed_gain_db", 0)
        if not isinstance(gain, int) or not -60 <= gain <= 0:
            raise ValueError("Background gain must be between -60 and 0 dB")
        if gain:
            if not values.get("speech_mask") or not values.get("bed"):
                raise ValueError("Background gain requires a speech mask and background")
            args += [f"--bed-gain-db={gain}"]
    if step in (2, 3) and values.get("protected"):
        if step == 3 and not values.get("speech_mask"):
            raise ValueError("Protected export requires a reviewed speech mask")
        protected = need("protected")
        if not protected.is_file():
            raise ValueError("Select a protected demonstrations SRT file")
        args += ["--protected-srt", protected]
    return [str(x) for x in ["-m", module, *args]]


class ProtectionEditor(QDialog):
    """Edit a separate SRT draft; never overwrite the selected input."""
    def __init__(self, parent, content="", *, language="en", require_intervals=False):
        super().__init__(parent)
        self.hu = language == "hu"
        self.require_intervals = require_intervals
        self.setWindowTitle(self.text("Protected demonstrations", "Védett bemutatók"))
        self.resize(620, 420)
        layout = QVBoxLayout(self)
        help_text = QLabel(self.text(
            "Enter start/end times and a label for each speech-free example. "
            "Use SRT timestamps; separate entries with blank lines. Save to a new file.",
            "Add meg minden beszédmentes bemutató kezdetét, végét és címkéjét. "
            "Használj SRT-időbélyegeket, a bejegyzéseket üres sor válassza el. "
            "Új fájlba ments."))
        help_text.setWordWrap(True)
        layout.addWidget(help_text)
        self.editor = QPlainTextEdit(content)
        self.editor.setAccessibleName(self.text("Protected interval SRT", "Védett időszakok SRT"))
        self.editor.setPlaceholderText("1\n00:00:10,000 --> 00:00:15,000\nGuitar example")
        layout.addWidget(self.editor)
        self.message = QLabel()
        self.message.setWordWrap(True)
        layout.addWidget(self.message)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save |
                                   QDialogButtonBox.StandardButton.Cancel)
        if self.hu:
            buttons.button(QDialogButtonBox.StandardButton.Save).setText("Mentés")
            buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Mégse")
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.saved_path = None

    def text(self, english, hungarian):
        return hungarian if self.hu else english

    def save(self):
        content = self.editor.toPlainText().strip()
        if self.require_intervals and not content:
            self.message.setText(self.text("Enter at least one interval.", "Adj meg legalább egy időszakot."))
            return
        try:
            if content:
                cues(content)
        except ValueError as exc:
            self.message.setText(str(exc))
            return
        name, _ = QFileDialog.getSaveFileName(
            self, self.text("Save new protection file", "Új védett fájl mentése"),
            "demonstrations.srt", "Subtitles (*.srt)",
            options=QFileDialog.Option.DontConfirmOverwrite)
        if not name:
            return
        path = Path(name)
        if not path.suffix:
            path = path.with_suffix(".srt")
        if path.suffix.lower() != ".srt":
            self.message.setText(self.text("Choose an SRT filename.", "Válassz SRT-fájlnevet."))
            return
        try:
            with path.open("x", encoding="utf-8") as out:
                out.write(content + "\n" if content else "")
        except OSError as exc:
            self.message.setText(self.text("Cannot save new file", "Nem menthető az új fájl") + f": {exc}")
            return
        self.saved_path = path.resolve()
        self.accept()


class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AI Video Dubber")
        self.resize(760, 515)
        self.setStyleSheet("""
        QWidget {background:#14212c;color:#f0f5fa;font-size:14px}
        QLabel#title {font-size:26px;font-weight:bold}
        QPushButton,QLineEdit,QComboBox,QPlainTextEdit,QSpinBox {background:#213442;border:1px solid #536a7b;border-radius:5px;padding:8px}
        QPushButton:hover {border-color:#64e1c4}
        QPushButton#run {background:#64e1c4;color:#102332;font-weight:bold}
        QWidget:disabled {color:#96a4ad}
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(14)
        header = QHBoxLayout()
        title = QLabel("AI Video Dubber")
        title.setObjectName("title")
        header.addWidget(title, 1)
        about = QPushButton("About")
        about.clicked.connect(
            lambda: QMessageBox.about(
                self,
                "About AI Video Dubber",
                f"AI Video Dubber  {VERSION}\nRobCZart\n\nLocal English to Hungarian dubbing\nGPL-3.0-or-later",
            )
        )
        header.addWidget(about)
        layout.addLayout(header)
        self.panel = QWidget()
        layout.addWidget(self.panel)
        self.form = QFormLayout(self.panel)
        self.form.setContentsMargins(0, 0, 0, 0)
        self.step = QComboBox()
        self.step.addItems([s[0] for s in STEPS])
        self.form.addRow("Workflow", self.step)
        self.fields = {}
        for k, (label, _) in FIELDS.items():
            row = QWidget()
            h = QHBoxLayout(row)
            h.setContentsMargins(0, 0, 0, 0)
            field = QLineEdit()
            field.setAccessibleName(label)
            self.fields[k] = field
            h.addWidget(field)
            browse = QPushButton("Browse")
            browse.clicked.connect(lambda checked=False, key=k: self.pick(key))
            h.addWidget(browse)
            self.form.addRow(label, row)
        self.fields["assets"].setText(str(ROOT / "assets"))
        self.bed_gain = QSpinBox()
        self.bed_gain.setRange(-60, 0)
        self.bed_gain.setValue(0)
        self.bed_gain.setSuffix(" dB")
        self.bed_gain.setAccessibleName("Background level during speech")
        self.bed_gain.setToolTip("Only applies with a speech mask and separated background. Music under speech becomes quieter too.")
        self.form.addRow("Background level during speech", self.bed_gain)
        self.fields["speech_mask"].textChanged.connect(self.refresh_gain)
        self.fields["bed"].textChanged.connect(self.refresh_gain)
        self.open = QPushButton("Open Hungarian subtitles for review")
        self.open.clicked.connect(lambda: self.launch(self.fields["hungarian"].text()))
        self.form.addRow(self.open)
        self.check_translation = QPushButton("Check translation timing and numbers")
        self.check_translation.clicked.connect(self.review_translation)
        self.form.addRow(self.check_translation)
        self.edit_protection = QPushButton("Edit protected demonstrations…")
        self.edit_protection.clicked.connect(self.open_protection_editor)
        self.form.addRow(self.edit_protection)
        self.run = QPushButton()
        self.run.setObjectName("run")
        self.run.clicked.connect(self.start)
        self.form.addRow(self.run)
        self.status = QLabel("Ready   ·   Local processing")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(0)
        self.log.setPlaceholderText("Processing details appear here.")
        layout.addWidget(self.log)
        self.process = QProcess(self)
        self.process.setWorkingDirectory(str(ROOT))
        self.process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.process.readyReadStandardOutput.connect(self.read)
        self.process.finished.connect(self.done)
        self.process.errorOccurred.connect(self.error)
        self.step.currentIndexChanged.connect(self.refresh)
        self.refresh()

    def refresh(self):
        i = self.step.currentIndex()
        for k, f in self.fields.items():
            self.form.setRowVisible(f.parentWidget(), k in VISIBLE[i])
        self.form.setRowVisible(self.open, i == 2)
        self.form.setRowVisible(self.edit_protection, i in (2, 3))
        self.form.setRowVisible(self.check_translation, i == 2)
        self.form.setRowVisible(self.bed_gain, i == 3)
        self.refresh_gain()
        self.run.setText(
            [
                "Save English transcript…",
                "Save Hungarian draft…",
                "Save narration…",
                "Save bilingual MP4…",
                "Save source speech mask…",
                "Save separated background…",
            ][i]
        )

    def open_protection_editor(self):
        name = self.fields["protected"].text().strip()
        try:
            content = Path(name).read_text(encoding="utf-8-sig") if name else ""
        except (OSError, ValueError) as exc:
            self.status.setText(f"Cannot read protection file: {exc}")
            return
        dialog = ProtectionEditor(self, content)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.fields["protected"].setText(str(dialog.saved_path))

    def refresh_gain(self):
        available = all(self.fields[k].text().strip() for k in ("speech_mask", "bed"))
        self.bed_gain.setEnabled(available)
        if not available:
            self.bed_gain.setValue(0)

    def pick(self, k):
        label, pattern = FIELDS[k]
        path = (
            QFileDialog.getOpenFileName(self, label, "", pattern)[0]
            if pattern
            else QFileDialog.getExistingDirectory(self, label)
        )
        if path:
            self.fields[k].setText(path)

    def launch(self, path):
        if (
            Path(path).suffix.lower() != ".srt"
            or not Path(path).is_file()
            or not QDesktopServices.openUrl(
                QUrl.fromLocalFile(str(Path(path).resolve()))
            )
        ):
            self.status.setText(
                "Select a Hungarian SRT file and open it in a text editor."
            )

    def review_translation(self):
        try:
            paths = [Path(self.fields[k].text().strip()) for k in ("english", "hungarian")]
            if not all(p.is_file() for p in paths):
                raise ValueError("Select both English and Hungarian subtitle files.")
            report = review_files(*paths)
        except (OSError, ValueError) as exc:
            self.log.clear()
            self.status.setText(f"Translation check failed: {exc}")
            return
        self.log.clear()
        self.log.setMaximumBlockCount(0)
        self.status.setText("Translation check complete. Review any warnings below.")
        lines = [
            f"Source timing coverage: {report['coverage_percent']}%",
            f"Uncovered source: {report['uncovered_source_ms']} ms",
            f"Translation outside source: {report['target_outside_source_ms']} ms",
        ]
        for key, label in (("uncovered_source_intervals_ms", "Missing timing"),
                           ("target_outside_source_intervals_ms", "Outside source")):
            for start, end in report[key]:
                lines.append(f"{label}: {start / 1000:.3f}–{end / 1000:.3f} s")
        for warning in report.get("language_warnings", []):
            start, end = warning["interval_ms"]
            lines.append(f"Language check {start / 1000:.3f}–{end / 1000:.3f} s: "
                         + ", ".join(warning["flags"]))
        for term in report.get("pronunciation_candidates", []):
            start = term["interval_ms"][0]
            lines.append(f"Check pronunciation at {start / 1000:.3f} s: "
                         f"{term['term']} → {term['example']} ({term['windows']} windows)")
        for warning in report["numeric_token_warnings"]:
            start, end = warning["interval_ms"]
            if warning.get("order_mismatch"):
                lines.append(f"Number check {start / 1000:.3f}–{end / 1000:.3f} s: "
                             "Check reversed range endpoints.")
                if not warning["source_only"] and not warning["target_only"]:
                    continue
            lines.append(f"Number check {start / 1000:.3f}–{end / 1000:.3f} s: "
                         f"source only {warning['source_only']}; "
                         f"translation only {warning['target_only']}")
        lines.append("Advisory only: check meaning, units and localized number formats manually.")
        self.log.setPlainText("\n".join(lines))

    def start(self):
        i = self.step.currentIndex()
        values = {k: f.text().strip() for k, f in self.fields.items()}
        values["bed_gain_db"] = self.bed_gain.value()
        _, key, pattern, name = STEPS[i]
        try:
            command(i, values, name)
        except ValueError as exc:
            self.status.setText(str(exc))
            return
        path = QFileDialog.getSaveFileName(
            self,
            "Choose a new output file",
            str(Path(values[key]).with_name(name)),
            pattern,
        )[0]
        if not path:
            return
        out = Path(path)
        if not out.suffix:
            out = out.with_suffix(Path(name).suffix)
        if out.exists() or out.suffix.lower() != Path(name).suffix:
            self.status.setText(
                "Choose an unused filename ending in " + Path(name).suffix
            )
            return
        out = out.resolve()
        self.output = out
        self.panel.setEnabled(False)
        self.log.clear()
        self.log.setMaximumBlockCount(400)
        self.status.setText("Processing locally…")
        self.process.start(sys.executable, ["-u", *command(i, values, out)])

    def read(self):
        self.log.appendPlainText(
            bytes(self.process.readAllStandardOutput())
            .decode("utf-8", "replace")
            .rstrip()
        )

    def error(self, kind):
        if kind == QProcess.ProcessError.FailedToStart:
            self.panel.setEnabled(True)
            self.status.setText(self.process.errorString())

    def done(self, code, status):
        self.read()
        self.panel.setEnabled(True)
        if (
            code
            or status != QProcess.ExitStatus.NormalExit
            or not self.output.is_file()
        ):
            self.status.setText("Processing failed. See details below.")
            return
        i = self.step.currentIndex()
        if i < 3:
            self.fields[["english", "hungarian", "voice"][i]].setText(str(self.output))
            self.step.setCurrentIndex(i + 1)
        if i == 4:
            self.fields["speech_mask"].setText(str(self.output))
            self.step.setCurrentIndex(3)
        if i == 5:
            self.fields["bed"].setText(str(self.output))
            self.step.setCurrentIndex(3)
        self.status.setText(
            (
                "Review the translation and timing before narration. "
                if i == 1
                else "Saved "
            )
            + str(self.output)
        )

    def closeEvent(self, event):
        if self.process.state() != QProcess.ProcessState.NotRunning:
            self.status.setText("Wait for processing to finish before closing.")
            event.ignore()
        else:
            event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = Window()
    window.show()
    sys.exit(app.exec())
