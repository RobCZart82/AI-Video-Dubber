# SPDX-License-Identifier: GPL-3.0-or-later
"""Experimental compact desktop frontend; developer setup still required."""
from pathlib import Path
import sys
import os
import codecs
import re
import tempfile
import uuid

from PySide6.QtCore import QLocale, QProcess, QProcessEnvironment, QSettings, QUrl, QStandardPaths
from PySide6.QtGui import QDesktopServices
from PySide6.QtSvgWidgets import QSvgWidget
from PySide6.QtCore import QEvent, Qt
from PySide6.QtWidgets import (QApplication, QWidget, QLabel, QPushButton, QToolButton,
                               QMenu, QVBoxLayout, QHBoxLayout, QFileDialog, QDialog,
                               QFormLayout, QComboBox, QDialogButtonBox, QMessageBox,
                               QPlainTextEdit, QProgressBar, QGridLayout, QLineEdit,
                               QInputDialog)

from .bundled_runtime import bundled_engine
from .local_engine import load_engine, tool_path, validate_engine
from .engine_setup_dialog import EngineSetupDialog
from .version import VERSION

ROOT = Path(__file__).resolve().parent.parent
BUSY_STATES = ("running", "preparing", "drafting")
DRAFT_FILES = ("source-en.srt", "source-en-grouped.srt", "target-hu.srt",
               "translation-review.json", "transcription-audit.json")

STRINGS = {
    "engine": ("Local dubbing engine", "Helyi szinkronmotor"),
    "create_engine": ("Create connection file…", "Kapcsolatfájl létrehozása…"),
    "create_connect": ("Create and connect", "Létrehozás és csatlakoztatás"),
    "engine_setup_hint": ("Select your prepared Python, models and tools. These programs run "
                          "when dubbing starts. Choose only locations you trust. The connection "
                          "lasts until you quit.",
                          "Válaszd ki az előkészített Pythont, modelleket és eszközöket. "
                          "A programok a szinkron indításakor futnak. Csak megbízható "
                          "helyeket válassz. A kapcsolat bezárásig él."),
    "python_path": ("Python executable", "Python futtatható fájl"),
    "tool_folder": ("folder", "mappája"),
    "dialog_cancel": ("Cancel", "Mégse"),
    "fill_engine_paths": ("Select all required paths.", "Válaszd ki az összes szükséges útvonalat."),
    "connection_folder": ("Choose a folder for local-runtime.json", "Válassz mappát a local-runtime.json fájlnak"),
    "connection_exists": ("This folder already contains local-runtime.json. Choose another folder or use Connect.",
                          "Ebben a mappában már van local-runtime.json. Válassz másik mappát, vagy használd a Csatlakoztatás lehetőséget."),
    "connect": ("Connect…", "Csatlakoztatás…"),
    "disconnect": ("Disconnect", "Leválasztás"),
    "trust": ("Only select your own trusted local-runtime.json. Dubbing runs programs "
              "from the paths it specifies. This connection lasts until you quit.",
              "Csak a saját, megbízható local-runtime.json fájlodat válaszd ki. "
              "A szinkronizálás az abban megadott programokat futtatja. "
              "A kapcsolat az alkalmazás bezárásáig él."),
    "invalid_engine": ("Missing or invalid engine component", "Hiányzó vagy hibás motorösszetevő"),
    "source_path": ("Source video", "Forrásvideó"),
    "save_path": ("Save as", "Mentés helye"),
    "browse": ("Browse…", "Tallózás…"),
    "bad_source": ("Choose an existing MP4 file.", "Válassz létező MP4-fájlt."),
    "bad_target": ("Choose a new MP4 filename in an existing folder.",
                   "Adj meg új MP4-fájlnevet egy létező mappában."),
    "video": ("Choose English MP4…", "Angol MP4 kiválasztása…"),
    "audio_track": ("Choose source audio", "Forráshangsáv kiválasztása"),
    "choose_audio_track": ("Choose the English source audio track:", "Válaszd ki az angol forráshangsávot:"),
    "target": ("Target language: Hungarian", "Célnyelv: magyar"),
    "start": ("Dub video…", "Videó szinkronizálása…"),
    "settings": ("Settings", "Beállítások"),
    "review_files": ("Choose reviewed subtitles…", "Lektorált feliratok kiválasztása…"),
    "review_source": ("Choose reviewed English SRT", "Lektorált angol SRT kiválasztása"),
    "review_target": ("Choose reviewed Hungarian SRT", "Lektorált magyar SRT kiválasztása"),
    "short_choose": ("Choose shorter Hungarian alternatives…", "Rövidített magyar felirat kiválasztása…"),
    "short_clear": ("Remove shorter alternatives", "Rövidített felirat mellőzése"),
    "short_error": ("Use exact Hungarian cue times.", "Az időpontok egyezzenek a magyar feliratéival."),
    "short_active": ("Short alternatives", "Rövidített változat"),
    "review_auto": ("Use automatic subtitles", "Automatikus feliratok használata"),
    "review_active": ("Reviewed subtitles selected", "Lektorált feliratok kiválasztva"),
    "review_invalid": ("The subtitle pair could not be used.", "A feliratpár nem használható."),
    "protect_choose": ("Choose protected intervals…", "Védett időszakok kiválasztása…"),
    "protect_edit": ("Edit protected intervals…", "Védett időszakok szerkesztése…"),
    "protect_clear": ("Clear protected intervals", "Védett időszakok törlése"),
    "protect_active": ("Protected intervals selected", "Védett időszakok kiválasztva"),
    "protect_invalid": ("The protected intervals could not be used.",
                        "A védett időszakok nem használhatók."),
    "draft_action": ("Prepare subtitle drafts…", "Feliratvázlatok előkészítése…"),
    "draft_parent": ("Choose where to save private drafts", "Válassz helyet a privát vázlatoknak"),
    "draft_name": ("Enter a new review folder name:", "Adj nevet az új lektori mappának:"),
    "draft_invalid": ("Choose a new folder name in an existing location.",
                      "Létező helyen adj meg új mappanevet."),
    "drafting": ("Preparing subtitle drafts…", "Feliratvázlatok készülnek…"),
    "drafts_ready": ("Subtitle drafts ready", "A feliratvázlatok elkészültek"),
    "draft_failed": ("Draft preparation failed. See details.",
                     "A vázlatok előkészítése sikertelen. Lásd a részleteket."),
    "draft_open": ("Open review folder", "Lektori mappa megnyitása"),
    "draft_open_failed": ("Could not open the review folder.", "A lektori mappa nem nyitható meg."),
    "report_action": ("Save narration report during dubbing…", "Narrációs jelentés mentése szinkronizáláskor…"),
    "report_clear": ("Clear narration report destination", "Jelentés mentési helyének törlése"),
    "report_title": ("New local JSON with source, translation and spoken text",
                     "Új helyi JSON az eredeti, a fordított és a felolvasott szöveggel"),
    "report_invalid": ("Choose a new .json file in an existing folder.",
                       "Válassz új .json fájlt egy létező mappában."),
    "report_recovered": ("Report saved under a new name", "A jelentés új néven készült el"),
    "report_failed": ("Video exported, but the report could not be saved.",
                      "A videó elkészült, de a jelentés mentése sikertelen."),
    "report_path": ("Narration report", "Narrációs jelentés"),
    "save_review_action": ("Save review files during dubbing…", "Lektori fájlok mentése szinkronizáláskor…"),
    "clear_save_review": ("Clear review file destination", "Lektori mentési hely törlése"),
    "open_saved_review": ("Open saved review folder", "Mentett lektori mappa megnyitása"),
    "save_review_selected": ("Review files folder", "Lektori fájlok mappája"),
    "about": ("About", "Névjegy"),
    "language": ("Interface language", "Felület nyelve"),
    "assets": ("Local models folder", "Helyi modellek mappája"),
    "mrx": ("Extracted MRX folder", "Kicsomagolt MRX mappa"),
    "ready": ("Ready", "Indításra kész"),
    "running": ("Processing…", "Feldolgozás…"),
    "done": ("Video created", "Videó elkészült"),
    "failed": ("Processing failed. See details.", "A feldolgozás sikertelen. Lásd a részleteket."),
    "output": ("Save dubbed MP4", "Szinkronizált MP4 mentése"),
    "open": ("Open video", "Videó megnyitása"),
    "busy": ("Wait for processing to finish before closing.", "Bezárás előtt várd meg a feldolgozás végét."),
    "notice": ("Experimental: English → Hungarian. All speakers use the same voice.",
               "Kísérleti: angol → magyar. Minden beszélő ugyanazt a hangot kapja."),
    "stage1": ("Recognizing speech", "Beszéd felismerése"),
    "stage2": ("Translating", "Fordítás"),
    "stage3": ("Checking timing", "Időzítés ellenőrzése"),
    "stage4": ("Generating voice", "Szinkronhang készítése"),
    "stage5": ("Mixing original audio", "Eredeti hang dinamikus keverése"),
    "stage6": ("Exporting video", "Videó exportálása"),
    "coverage_recognized": ("Recognized / detected speech", "Felismert / észlelt beszéd"),
    "coverage_translated": ("Translated / recognized speech", "Lefordított / felismert beszéd"),
    "recognition_review": ("Unrecognized intervals to review", "Ellenőrizendő felismerési szakaszok"),
    "translation_review": ("Translation checks to review", "Ellenőrizendő fordítási jelzések"),
    "cancel": ("Stop after current stage", "Leállítás a jelenlegi lépés után"),
    "stopping": ("Stopping after current stage…", "Leállítás a jelenlegi lépés után…"),
    "cancelled": ("Processing cancelled", "Feldolgozás megszakítva"),
    "stop_failed": ("Could not request cancellation.", "Nem sikerült kérni a leállítást."),
    "setup": ("Prepare AI models…", "AI-modellek előkészítése…"),
    "setup_prompt": ("Download missing models (up to approximately 1 GB) from their original sources and verify them? Existing files are checked, not replaced.",
                     "Letöltsük a hiányzó modelleket (legfeljebb körülbelül 1 GB) az eredeti forrásokból, és ellenőrizzük őket? A meglévő fájlokat ellenőrizzük, nem cseréljük le."),
    "preparing": ("Preparing AI models…", "AI-modellek előkészítése…"),
    "models_ready": ("AI models ready", "Az AI-modellek készen állnak"),
    "setup_failed": ("Model preparation failed. See details.", "A modellek előkészítése sikertelen. Lásd a részleteket."),
    "bundle_failed": ("The installed runtime bundle is incomplete. See details.",
                      "A telepített feldolgozócsomag hiányos. Lásd a részleteket."),
    "yes": ("Prepare", "Előkészítés"),
    "no": ("Cancel", "Mégse"),
    "voice": ("Test Imre’s voice", "Imre hangpróba"),
    "sample_hint": ("Save a short Hungarian voice sample as a WAV file.",
                    "Ments el egy rövid magyar hangmintát WAV-fájlként."),
    "sample_create": ("Create voice sample…", "Hangminta készítése…"),
    "sample_open": ("Open voice sample", "Hangminta megnyitása"),
    "sample_running": ("Creating voice sample…", "Hangminta készül…"),
    "sample_ready": ("Voice sample ready.", "Elkészült a hangminta."),
    "sample_failed": ("Could not create sample. Check the Imre model and save location.",
                      "A hangpróba sikertelen. Ellenőrizd az Imre modellt és a mentési helyet."),
    "video_open_failed": ("Could not open the video.", "A videót nem sikerült megnyitni."),
    "sample_open_failed": ("Cannot open this WAV file.", "A WAV-fájl nem nyitható meg."),
    "new_wav": ("Choose an unused WAV filename.", "Adj meg új WAV-fájlnevet."),
    "close_voice": ("Close", "Bezárás"),
    "details": ("Technical details", "Műszaki részletek"),
}


class AboutDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle(parent.tr_key("about"))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 18)
        layout.setSpacing(12)
        self.logo = QSvgWidget()
        self.logo.setAccessibleName("AI Video Dubber")
        self.logo.setFixedSize(324, 74)
        layout.addWidget(self.logo, alignment=Qt.AlignmentFlag.AlignCenter)
        info = QLabel(f'{VERSION} · RobCZart<br>GPL-3.0-or-later<br><br>'
                      '<a href="https://github.com/RobCZart82/AI-Video-Dubber">GitHub</a>')
        info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        info.setOpenExternalLinks(True)
        layout.addWidget(info)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        buttons.setCenterButtons(True)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)
        self.update_logo()

    def update_logo(self):
        variant = "Light" if self.palette().window().color().lightness() < 128 else "Dark"
        path = Path(__file__).with_name("branding") / f"AI-Video-Dubber-{variant}.svg"
        self.logo.load(str(path))
        if not self.logo.renderer().isValid():
            self.logo.hide()
            self.setWindowTitle("AI Video Dubber")

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange and hasattr(self, "logo"):
            self.update_logo()


class VoiceDialog(QDialog):
    """Keep the sample process independent of video progress and output."""
    def __init__(self, parent):
        super().__init__(parent)
        self.sample = None
        self.busy = False
        self.state = "sample_hint"
        self.worker = QProcess(self)
        self.worker.setWorkingDirectory(str(ROOT))
        self.worker.finished.connect(self.finished_sample)
        self.worker.errorOccurred.connect(self.worker_error)
        layout = QVBoxLayout(self)
        self.setMinimumWidth(340)
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.create = QPushButton()
        self.listen = QPushButton()
        self.dismiss = QPushButton()
        for widget in (self.status, self.create, self.listen, self.dismiss):
            layout.addWidget(widget)
        self.create.clicked.connect(self.generate)
        self.listen.clicked.connect(self.open_sample)
        self.dismiss.clicked.connect(self.reject)

    def refresh(self):
        tr = self.parent().tr_key
        self.setWindowTitle(tr("voice"))
        self.status.setText(tr(self.state))
        self.create.setText(tr("sample_create"))
        self.listen.setText(tr("sample_open"))
        self.dismiss.setText(tr("close_voice"))
        self.create.setEnabled(not self.busy)
        self.dismiss.setEnabled(not self.busy)
        self.listen.setEnabled(not self.busy and self.sample is not None and self.sample.is_file())

    def reject(self):
        if not self.busy:
            super().reject()

    def generate(self):
        window = self.parent()
        assets = (window.runtime["assets"] if window.runtime else
                  window.settings.value("assets", str(window.model_root / "assets")))
        model = Path(assets) / "imre/hu_HU-imre-medium.onnx"
        if not model.is_file():
            selected, _ = QFileDialog.getOpenFileName(self, "Imre", "", "Imre (*.onnx)")
            if not selected:
                return
            model = Path(selected)
        path, _ = QFileDialog.getSaveFileName(
            self, self.windowTitle(), "Imre.wav", "WAV (*.wav)",
            options=QFileDialog.Option.DontConfirmOverwrite)
        if not path:
            return
        target = Path(path)
        if not target.suffix:
            target = target.with_suffix(".wav")
        if target.suffix.lower() != ".wav" or target.exists() or target.is_symlink():
            QMessageBox.warning(self, self.windowTitle(), window.tr_key("new_wav"))
            return
        self.sample = None
        self.pending = target
        self.busy = True
        self.state = "sample_running"
        self.refresh()
        self.worker.start(sys.executable, ["-m", "source.voice_preview", str(model), str(target)])

    def worker_error(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self.busy = False
            self.state = "sample_failed"
            self.refresh()

    def finished_sample(self, code, status):
        self.busy = False
        self.state = "sample_failed"
        if code == 0 and status == QProcess.ExitStatus.NormalExit and self.pending.is_file():
            self.sample = self.pending
            self.state = "sample_ready"
        self.refresh()

    def open_sample(self):
        if not self.sample or not self.sample.is_file() or not QDesktopServices.openUrl(
                QUrl.fromLocalFile(str(self.sample))):
            self.state = "sample_open_failed"
            self.refresh()


class SimpleWindow(QWidget):
    def __init__(self, settings=None, *, preview=False, runtime=None, bundle=None, candidate=False, model_root=None):
        super().__init__()
        self.preview = preview
        self.candidate = candidate
        self.runtime = runtime
        self.embedded_runtime = runtime is not None or bundle is not None
        self.voice_dialog = None
        self.settings = settings if settings is not None else QSettings("RobCZart", "AI Video Dubber")
        default = "hu" if QLocale.system().language() == QLocale.Language.Hungarian else "en"
        self.lang = self.settings.value("language", default)
        self.report_result = None
        self.video = None
        self.report_path = None
        self.reviewed_pair = None
        self.reviewed_short = None
        self.protected_file = None
        self.draft_folder = None
        self.save_review_folder = None
        self.saved_review_ready = False
        self.output = None
        self.state = "ready"
        self.model_root = (Path(model_root) if model_root is not None else
                           Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation)))
        self.bundled_config = None
        self.bundle_error = None
        if bundle is not None:
            try:
                self.bundled_config = bundled_engine(bundle, self.model_root)
            except (OSError, ValueError) as exc:
                self.bundle_error = str(exc)
                self.state = "bundle_failed"
            else:
                try:
                    validate_engine(self.bundled_config)
                except (OSError, ValueError):
                    pass
                else:
                    self.runtime = self.bundled_config
        self.cancel_dir = None
        self.stop_requested = False
        self.original_times = []
        self.retained_summary = None
        self.missed_windows = []
        self.review_warnings = []
        self.stage = 0
        self.pending = ""
        self.decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
        self.process = QProcess(self)
        self.process.setWorkingDirectory(str(ROOT))
        self.process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.process.readyReadStandardOutput.connect(self.read_output)
        self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(self.process_error)
        self.setWindowTitle("AI Video Dubber")
        self.resize(540, 300)
        layout = QVBoxLayout(self)
        header = QHBoxLayout()
        title = QLabel("<b>AI Video Dubber</b>")
        title.setStyleSheet("font-size: 18px")
        header.addWidget(title)
        header.addStretch()
        self.gear = QToolButton()
        self.gear.setText("⚙")
        self.gear.setStyleSheet("QToolButton {font-size: 24px; padding: 4px; border: none} QToolButton::menu-indicator {image: none}")
        self.menu = QMenu(self.gear)
        self.settings_action = self.menu.addAction("", self.preferences)
        self.voice_action = self.menu.addAction("", self.show_voice)
        self.draft_action = self.menu.addAction("", self.prepare_review_drafts)
        self.save_review_action = self.menu.addAction("", self.choose_save_review_folder)
        self.clear_save_review_action = self.menu.addAction("", self.clear_save_review_folder)
        self.open_saved_review_action = self.menu.addAction("", self.open_saved_review_folder)
        self.report_action = self.menu.addAction("", self.choose_report)
        self.report_clear = self.menu.addAction("", self.clear_report)
        self.review_action = self.menu.addAction("", self.choose_reviewed_subtitles)
        self.short_action = self.menu.addAction("", self.choose_short)
        self.clear_short_action = self.menu.addAction("", self.clear_short)
        self.auto_action = self.menu.addAction("", self.use_automatic_subtitles)
        self.protect_action = self.menu.addAction("", self.choose_protected_intervals)
        self.edit_protect_action = self.menu.addAction("", self.edit_protected_intervals)
        self.clear_protect_action = self.menu.addAction("", self.clear_protected_intervals)
        self.about_action = self.menu.addAction("", self.about)
        self.gear.setMenu(self.menu)
        self.gear.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        header.addWidget(self.gear)
        layout.addLayout(header)
        self.notice = QLabel()
        self.notice.setWordWrap(True)
        layout.addWidget(self.notice)
        self.setup_button = QPushButton()
        self.setup_button.clicked.connect(self.prepare_models)
        layout.addWidget(self.setup_button)
        self.setup_button.setVisible(not preview)
        paths = QGridLayout()
        paths.setColumnStretch(1, 1)
        self.source_label, self.save_label = QLabel(), QLabel()
        self.source_edit, self.save_edit = QLineEdit(), QLineEdit()
        self.choose, self.browse_save = QPushButton(), QPushButton()
        for row, (label, field, button) in enumerate((
                (self.source_label, self.source_edit, self.choose),
                (self.save_label, self.save_edit, self.browse_save))):
            label.setBuddy(field)
            paths.addWidget(label, row, 0)
            paths.addWidget(field, row, 1)
            paths.addWidget(button, row, 2)
        layout.addLayout(paths)
        self.suggested_path = ""
        self.source_edit.textChanged.connect(self.source_changed)
        self.save_edit.textChanged.connect(self.paths_changed)
        self.choose.clicked.connect(self.choose_video)
        self.browse_save.clicked.connect(self.choose_output)
        self.target = QLabel()
        layout.addWidget(self.target)
        self.start = QPushButton()
        self.start.clicked.connect(self.start_job)
        layout.addWidget(self.start)
        self.status = QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.progress = QProgressBar()
        self.progress.setRange(0, 6)
        self.progress.setTextVisible(False)
        layout.addWidget(self.progress)
        self.cancel_button = QPushButton()
        self.cancel_button.clicked.connect(self.request_stop)
        layout.addWidget(self.cancel_button)
        self.open_button = QPushButton()
        self.open_button.clicked.connect(self.open_video)
        layout.addWidget(self.open_button)
        self.details_button = QPushButton()
        self.details_button.setCheckable(True)
        layout.addWidget(self.details_button)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(500)
        self.log.hide()
        if self.bundle_error:
            self.log.appendPlainText(self.bundle_error)
        self.details_button.toggled.connect(self.toggle_details)
        layout.addWidget(self.log)
        self.refresh()

    def toggle_details(self, visible):
        if visible:
            self.compact_height = self.height()
        self.log.setVisible(visible)
        self.layout().activate()
        if self.isMaximized() or self.isFullScreen():
            return
        height = self.compact_height
        if visible:
            height += self.log.sizeHint().height() + self.layout().spacing()
            screen = self.screen()
            if screen:
                room = screen.availableGeometry().bottom() - self.frameGeometry().bottom()
                height = min(height, self.compact_height + max(0, room))
        self.resize(self.width(), height)

    def tr_key(self, key):
        return STRINGS[key][self.lang == "hu"]

    def refresh(self):
        for widget, key in ((self.notice, "notice"), (self.target, "target"),
                            (self.start, "start"), (self.setup_button, "setup"),
                            (self.open_button, "draft_open" if self.state == "drafts_ready" else "open"),
                            (self.cancel_button, "cancel"), (self.details_button, "details"), (self.status, self.state),
                            (self.settings_action, "settings"), (self.about_action, "about")):
            widget.setText(self.tr_key(key))
        self.gear.setAccessibleName(self.tr_key("settings"))
        for label, field, button, key, dialog in (
                (self.source_label, self.source_edit, self.choose, "source_path", "video"),
                (self.save_label, self.save_edit, self.browse_save, "save_path", "output")):
            label.setText(self.tr_key(key))
            field.setAccessibleName(label.text())
            field.setPlaceholderText(self.tr_key(dialog))
            field.setToolTip(field.text())
            button.setText(self.tr_key("browse"))
            button.setAccessibleName(self.tr_key(dialog))
        ready = self.video is not None and bool(self.save_edit.text().strip())
        busy = self.state in BUSY_STATES
        self.setup_button.setEnabled(not busy and not self.bundle_error)
        for control in (self.choose, self.source_edit, self.browse_save, self.save_edit):
            control.setEnabled(not busy)
        self.gear.setEnabled(not busy)
        self.start.setEnabled(not busy and ready)
        self.open_button.setEnabled(self.state in ("done", "drafts_ready"))
        hu = self.lang == "hu"
        self.voice_action.setText(self.tr_key("voice"))
        self.voice_action.setEnabled(not busy)
        self.draft_action.setText(self.tr_key("draft_action"))
        self.draft_action.setEnabled(not busy and self.video is not None
                                     and (not self.preview or bool(self.runtime)) and not self.bundle_error)
        for action, key in ((self.save_review_action, "save_review_action"),
                            (self.clear_save_review_action, "clear_save_review"),
                            (self.open_saved_review_action, "open_saved_review")):
            action.setText(self.tr_key(key))
        self.save_review_action.setEnabled(not busy and self.video is not None and not self.reviewed_pair
                                           and (not self.preview or bool(self.runtime)) and not self.bundle_error)
        self.clear_save_review_action.setEnabled(not busy and self.save_review_folder is not None)
        self.open_saved_review_action.setEnabled(not busy and self.saved_review_ready)
        self.report_action.setText(self.tr_key("report_action"))
        self.report_action.setEnabled(not busy and self.video is not None)
        self.report_clear.setText(self.tr_key("report_clear"))
        self.report_clear.setEnabled(not busy and self.report_path is not None)
        self.review_action.setText(self.tr_key("review_files"))
        self.review_action.setEnabled(not busy and self.video is not None)
        self.short_action.setText(self.tr_key("short_choose"))
        self.short_action.setEnabled(not busy and self.reviewed_pair is not None)
        self.clear_short_action.setText(self.tr_key("short_clear"))
        self.clear_short_action.setEnabled(not busy and self.reviewed_short is not None)
        self.auto_action.setText(self.tr_key("review_auto"))
        self.auto_action.setEnabled(not busy and self.reviewed_pair is not None)
        for action, key in ((self.protect_action, "protect_choose"),
                            (self.edit_protect_action, "protect_edit"),
                            (self.clear_protect_action, "protect_clear")):
            action.setText(self.tr_key(key))
        self.protect_action.setEnabled(not busy and self.video is not None)
        self.edit_protect_action.setEnabled(not busy and self.video is not None)
        self.clear_protect_action.setEnabled(not busy and self.protected_file is not None)
        if self.preview:
            self.setup_button.setVisible(not self.runtime and not self.bundle_error)
            self.notice.setText(("Helyi teszt · Angol → magyar · Minden beszélő ugyanazt a hangot kapja" if hu else
                                 "Local test · English → Hungarian · All speakers use the same voice") if self.runtime else
                                ("Telepítési próba · A videószinkron még nem érhető el." if hu else
                                 "Installer test · Video dubbing is unavailable."))
            if self.candidate and self.runtime:
                self.notice.setText("Kiadási jelölt · Angol → magyar · Minden beszélő ugyanazt a hangot kapja" if hu else
                                    "Release candidate · English → Hungarian · All speakers use the same voice")
            if self.bundled_config and not self.runtime:
                self.notice.setText("A helyi motor készen áll. Készítsd elő a modelleket az induláshoz." if hu else
                                    "The local engine is included. Prepare the models to start.")
            if self.bundle_error:
                self.notice.setText("A telepített feldolgozócsomag hiányos. Lásd a részleteket." if hu else
                                    "The installed runtime bundle is incomplete. See details.")
            self.start.setEnabled(bool(self.runtime) and not busy and ready)
            self.open_button.setVisible(self.state in ("done", "drafts_ready"))
        drafting = self.state in ("drafting", "drafts_ready", "draft_failed")
        self.progress.setRange(0, 0 if self.state == "preparing" else (2 if drafting else 6))
        self.progress.setValue(6 if self.state == "done" else
                               2 if self.state == "drafts_ready" else max(0, self.stage - 1))
        if self.state == "running" and self.stage:
            self.status.setText(f"{self.stage}/6 — {self.tr_key('stage' + str(self.stage))}")
        if self.state == "drafting" and self.stage:
            self.status.setText(f"{self.stage}/2 — {self.tr_key('stage' + str(self.stage))}")
        if self.state == "drafts_ready" and self.draft_folder:
            self.status.setText(f"{self.tr_key('drafts_ready')}\n{self.draft_folder}")
        if self.state == "done" and self.original_times:
            label = "Eredeti hang maradt" if hu else "Original audio retained"
            self.status.setText(f"{label} ({len(self.original_times)}) · {self.original_times[0].split(',')[0]}")
            if self.retained_summary:
                retained, total = self.retained_summary
                duration = f"{retained / 1000:.3f}".rstrip("0").rstrip(".")
                percent = f"{100 * retained / total:.2f}"
                if hu:
                    detail = f"{duration} mp · feliratozott időből {percent}%".replace(".", ",")
                else:
                    detail = f"{duration} s · {percent}% of subtitled time"
                self.status.setText(f"{self.status.text()}\n{detail}")
        if self.state in ("done", "failed") and self.missed_windows:
            first = self.missed_windows[0][1].split(",")[0]
            self.status.setText(f"{self.status.text()}\n{self.tr_key('recognition_review')} "
                                f"({len(self.missed_windows)}) · {first}")
        if self.state in ("done", "failed") and self.review_warnings:
            first = self.review_warnings[0][0].split(",")[0]
            self.status.setText(f"{self.status.text()}\n{self.tr_key('translation_review')} "
                                f"({len(self.review_warnings)}) · {first}")
        self.progress.setVisible(busy or self.state in ("done", "drafts_ready"))
        self.cancel_button.setVisible(self.state in ("running", "drafting"))
        self.cancel_button.setEnabled(self.state in ("running", "drafting") and not self.stop_requested
                                      and self.stage < (2 if self.state == "drafting" else 6))
        if self.state in ("running", "drafting") and self.stop_requested:
            self.status.setText(self.tr_key("stopping"))
        if self.reviewed_pair and not busy:
            self.status.setText(f"{self.status.text()}\n{self.tr_key('review_active')}")
        if self.protected_file and not busy:
            self.status.setText(f"{self.status.text()}\n{self.tr_key('protect_active')}")
        if self.reviewed_short and not busy:
            self.status.setText(f"{self.status.text()}\n{self.tr_key('short_active')}: {self.reviewed_short.name}")
        if self.state == "done" and self.report_result:
            self.status.setText(f"{self.status.text()}\n{self.tr_key(self.report_result)}")
        if self.report_path and not busy and self.report_result != "report_failed":
            self.status.setText(f"{self.status.text()}\n{self.tr_key('report_path')} · {self.report_path}")
        if self.save_review_folder and not busy:
            self.status.setText(f"{self.status.text()}\n{self.tr_key('save_review_selected')} · "
                                f"{self.save_review_folder}")

    def preferences(self):
        dialog = QDialog(self)
        dialog.setWindowTitle(self.tr_key("settings"))
        form = QFormLayout(dialog)
        languages = QComboBox()
        languages.addItem("English", "en")
        languages.addItem("Magyar", "hu")
        languages.setCurrentIndex(1 if self.lang == "hu" else 0)
        form.addRow(self.tr_key("language"), languages)
        selected = self.runtime
        if self.preview and not self.embedded_runtime and (ROOT / "worker/source/pipeline.py").is_file():
            engine = QPushButton(self.tr_key("disconnect" if selected else "connect"))
            form.addRow(self.tr_key("engine"), engine)
            setup = QPushButton(self.tr_key("create_engine"))
            setup.setEnabled(not selected)
            form.addRow(setup)

            def create_engine_file():
                nonlocal selected
                assets = self.settings.value("assets", str(self.model_root / "assets"))
                mrx = self.settings.value("mrx", str(self.model_root / "mrx"))
                wizard = EngineSetupDialog(dialog, self.tr_key, assets, mrx)
                if wizard.exec() != QDialog.DialogCode.Accepted:
                    return
                try:
                    selected = load_engine(wizard.created_path)
                except (OSError, ValueError, RecursionError) as exc:
                    QMessageBox.warning(dialog, self.tr_key("engine"),
                                        self.tr_key("invalid_engine") + "\n" + str(exc))
                    return
                engine.setText(self.tr_key("disconnect"))
                setup.setEnabled(False)

            setup.clicked.connect(create_engine_file)

            def connect_engine():
                nonlocal selected
                if selected:
                    selected = None
                else:
                    if QMessageBox.question(dialog, self.tr_key("engine"), self.tr_key("trust"),
                                            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                            QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
                        return
                    path, _ = QFileDialog.getOpenFileName(dialog, self.tr_key("engine"), "",
                                                          "Engine (*.json)")
                    if not path:
                        return
                    try:
                        selected = load_engine(Path(path))
                    except (OSError, ValueError, RecursionError) as exc:
                        QMessageBox.warning(dialog, self.tr_key("engine"),
                                            self.tr_key("invalid_engine") + "\n" + str(exc))
                        return
                engine.setText(self.tr_key("disconnect" if selected else "connect"))
                setup.setEnabled(not selected)

            engine.clicked.connect(connect_engine)
        paths = {}
        for key in (() if self.preview else ("assets", "mrx")):
            button = QPushButton(str(self.settings.value(key, self.model_root / key)))
            paths[key] = button
            def browse(_checked=False, b=button):
                path = QFileDialog.getExistingDirectory(dialog, self.tr_key("browse"), b.text())
                if path:
                    b.setText(path)
            button.clicked.connect(browse)
            form.addRow(self.tr_key(key), button)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok |
                                   QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(
            "Mégse" if self.lang == "hu" else "Cancel")
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.runtime = selected
            self.lang = languages.currentData()
            self.settings.setValue("language", self.lang)
            for key, button in paths.items():
                self.settings.setValue(key, button.text())
            self.refresh()

    def about(self):
        dialog = AboutDialog(self)
        dialog.exec()
        dialog.deleteLater()

    def show_voice(self):
        if self.voice_dialog is None:
            self.voice_dialog = VoiceDialog(self)
        self.voice_dialog.refresh()
        self.voice_dialog.open()

    def source_changed(self, value):
        source = Path(value) if value.strip() else None
        video = source if source and source.suffix.lower() == ".mp4" else None
        if video != self.video:
            self.report_result = None
            self.report_path = None
            self.reviewed_pair = None
            self.reviewed_short = None
            self.protected_file = None
            self.save_review_folder = None
            self.saved_review_ready = False
        self.video = video
        auto = self.save_edit.text() in ("", self.suggested_path)
        self.suggested_path = (str(self.video.with_name(self.video.stem + "-HU.mp4"))
                               if self.video else "")
        if auto:
            self.save_edit.setText(self.suggested_path)
        self.paths_changed()

    def paths_changed(self):
        self.output = None
        self.draft_folder = None
        self.state = "bundle_failed" if self.bundle_error else "ready"
        self.refresh()

    def choose_reviewed_subtitles(self):
        if self.video is None or self.state in BUSY_STATES:
            return
        if self.state == "drafts_ready" and self.draft_folder:
            initial = (self.draft_folder / "source-en-grouped.srt", self.draft_folder / "target-hu.srt")
        else:
            initial = self.reviewed_pair or (self.video, self.video)
        source, _ = QFileDialog.getOpenFileName(self, self.tr_key("review_source"),
                                               str(initial[0]), "SRT (*.srt)")
        if not source:
            return
        target, _ = QFileDialog.getOpenFileName(self, self.tr_key("review_target"),
                                               str(initial[1]), "SRT (*.srt)")
        if not target:
            return
        try:
            pair = tuple(Path(p).expanduser().resolve() for p in (source, target))
            if pair[0] == pair[1] or any(p.suffix.lower() != ".srt" for p in pair):
                raise ValueError("Choose two different SRT files")
            from .pipeline import reviewed_subtitles
            reviewed_subtitles(*pair, None)
            if self.protected_file:
                from .pipeline import check_demonstration_overlap
                check_demonstration_overlap(*pair, self.read_protected_intervals(self.protected_file))
        except (OSError, ValueError, RuntimeError) as exc:
            QMessageBox.warning(self, self.tr_key("review_files"), self.tr_key("review_invalid") + "\n" + str(exc))
            return
        self.reviewed_pair = pair
        self.reviewed_short = None
        self.save_review_folder = None
        self.saved_review_ready = False
        self.paths_changed()

    def choose_short(self):
        if not self.reviewed_pair or self.state in BUSY_STATES:
            return
        selected, _ = QFileDialog.getOpenFileName(self, self.tr_key("short_choose"),
                                                  str(self.reviewed_pair[1].parent), "SRT (*.srt)")
        if not selected:
            return
        try:
            from .pipeline import reviewed_subtitles, short_subtitles
            path = Path(selected).resolve()
            short_subtitles(path, reviewed_subtitles(*self.reviewed_pair, None), self.reviewed_pair)
        except (OSError, ValueError, RuntimeError) as exc:
            QMessageBox.warning(self, self.tr_key("short_choose"), self.tr_key("short_error") + "\n" + str(exc))
            return
        self.reviewed_short = path
        self.paths_changed()

    def clear_short(self):
        if self.state not in BUSY_STATES:
            self.reviewed_short = None
            self.paths_changed()

    def use_automatic_subtitles(self):
        if self.state in BUSY_STATES:
            return
        self.reviewed_pair = None
        self.reviewed_short = None
        self.paths_changed()

    @staticmethod
    def read_protected_intervals(path):
        from .dub import read_intervals
        if path.suffix.lower() != ".srt" or not path.is_file():
            raise ValueError("Choose an existing SRT file")
        intervals = read_intervals(path)
        if not intervals:
            raise ValueError("Enter at least one protected interval")
        return intervals

    def set_protected_intervals(self, path):
        try:
            path = Path(path).expanduser().resolve()
            intervals = self.read_protected_intervals(path)
            if self.reviewed_pair:
                from .pipeline import check_demonstration_overlap
                check_demonstration_overlap(*self.reviewed_pair, intervals)
        except (OSError, ValueError, RuntimeError) as exc:
            QMessageBox.warning(self, self.tr_key("protect_choose"), self.tr_key("protect_invalid") + "\n" + str(exc))
            return False
        self.protected_file = path
        self.paths_changed()
        return True

    def choose_protected_intervals(self):
        if self.video is None or self.state in BUSY_STATES:
            return
        initial = self.protected_file or self.video
        path, _ = QFileDialog.getOpenFileName(self, self.tr_key("protect_choose"), str(initial), "SRT (*.srt)")
        if path:
            self.set_protected_intervals(path)

    def edit_protected_intervals(self):
        if self.video is None or self.state in BUSY_STATES:
            return
        from .desktop import ProtectionEditor
        try:
            content = self.protected_file.read_text(encoding="utf-8-sig") if self.protected_file else ""
        except OSError as exc:
            QMessageBox.warning(self, self.tr_key("protect_edit"), str(exc))
            return
        dialog = ProtectionEditor(self, content, language=self.lang, require_intervals=True)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.saved_path:
            self.set_protected_intervals(dialog.saved_path)

    def clear_protected_intervals(self):
        if self.state not in BUSY_STATES:
            self.protected_file = None
            self.paths_changed()

    def choose_video(self):
        path, _ = QFileDialog.getOpenFileName(self, self.tr_key("video"),
                                              self.source_edit.text(), "MP4 (*.mp4)")
        if path:
            self.source_edit.setText(path)

    def choose_output(self):
        path, _ = QFileDialog.getSaveFileName(
            self, self.tr_key("output"), self.save_edit.text() or self.suggested_path,
            "MP4 (*.mp4)", options=QFileDialog.Option.DontConfirmOverwrite)
        if path:
            self.save_edit.setText(path if Path(path).suffix else path + ".mp4")

    def prepare_models(self):
        if self.state in BUSY_STATES or self.bundle_error:
            return
        dialog = QMessageBox(self)
        dialog.setWindowTitle(self.tr_key("setup"))
        dialog.setText(self.tr_key("setup_prompt"))
        yes = dialog.addButton(self.tr_key("yes"), QMessageBox.ButtonRole.AcceptRole)
        dialog.addButton(self.tr_key("no"), QMessageBox.ButtonRole.RejectRole)
        dialog.exec()
        if dialog.clickedButton() != yes:
            return
        self.reset_log()
        self.pending = ""
        self.decoder.reset()
        self.stage = 0
        self.stop_requested = False
        self.state = "preparing"
        self.refresh()
        assets = (self.bundled_config["assets"] if self.bundled_config else
                  self.settings.value("assets", str(self.model_root / "assets")))
        mrx = (self.bundled_config["mrx"] if self.bundled_config else
               self.settings.value("mrx", str(self.model_root / "mrx")))
        python = sys.executable
        if self.bundled_config:
            python = self.bundled_config["python"]
            self.configure_runtime_process(self.bundled_config)
        self.process.start(python, ["-m", "source.model_setup",
                           str(Path(assets).resolve()), str(Path(mrx).resolve())])

    def configure_runtime_process(self, runtime):
        env = QProcessEnvironment.systemEnvironment()
        env.remove("PYTHONPATH")
        env.remove("PYTHONHOME")
        env.insert("PATH", os.pathsep.join(runtime["bins"] + [env.value("PATH")]))
        env.insert("PYTHONUNBUFFERED", "1")
        env.insert("PYTHONDONTWRITEBYTECODE", "1")
        if self.bundled_config:
            env.insert("PYINSTALLER_RESET_ENVIRONMENT", "1")
        self.process.setProcessEnvironment(env)
        self.process.setWorkingDirectory(str(ROOT / "worker"))

    def select_audio_stream(self, source):
        from .media_preflight import english_track, probe_audio_tracks, source_language
        ffprobe = "ffprobe"
        if self.runtime:
            ffprobe = str(tool_path(self.runtime["bins"], "ffprobe") or ffprobe)
        tracks = probe_audio_tracks(source, ffprobe)
        supported = [track for track in tracks if track["channels"] in (1, 2)]
        if not supported:
            raise ValueError("No mono or stereo audio track is available")
        selected = english_track(supported)
        if selected is None:
            labels = [
                f"Track {track['ordinal']} · {track['language']} · "
                f"{track['title'] or track['codec']} · {track['channels']} ch"
                for track in supported
            ]
            default = next((i for i, track in enumerate(supported)
                            if source_language(track["language"]) == "eng"), 0)
            label, accepted = QInputDialog.getItem(
                self, self.tr_key("audio_track"), self.tr_key("choose_audio_track"),
                labels, default, False)
            if not accepted:
                return None
            selected = supported[labels.index(label)]
        return selected["index"]

    def pipeline_runtime(self):
        if self.runtime:
            self.configure_runtime_process(self.runtime)
            return self.runtime["python"], self.runtime["assets"], self.runtime["mrx"]
        return (sys.executable, self.settings.value("assets", str(self.model_root / "assets")),
                self.settings.value("mrx", str(self.model_root / "mrx")))

    def select_new_review_folder(self, source, title):
        parent = QFileDialog.getExistingDirectory(self, self.tr_key("draft_parent"), str(source.parent))
        if not parent:
            return None
        name, accepted = QInputDialog.getText(self, title, self.tr_key("draft_name"),
                                              text=source.stem + "-review")
        if not accepted:
            return None
        name = name.strip()
        parent_folder = Path(parent).absolute()
        folder = parent_folder / name
        if (not name or name in (".", "..") or "/" in name or "\\" in name or "\0" in name
                or folder.parent != parent_folder or folder.name != name or not parent_folder.is_dir()
                or folder.exists() or folder.is_symlink()):
            QMessageBox.warning(self, self.windowTitle(), self.tr_key("draft_invalid"))
            return None
        return folder

    def valid_report(self, path):
        if (path.suffix.lower() != ".json" or path.exists() or path.is_symlink()
                or not path.parent.is_dir() or path == self.save_review_folder):
            QMessageBox.warning(self, self.windowTitle(), self.tr_key("report_invalid"))
            return False
        return True

    def choose_report(self):
        if self.video is None or self.state in BUSY_STATES:
            return
        suggested = self.video.with_name(self.video.stem + "-HU.json")
        name, _ = QFileDialog.getSaveFileName(
            self, self.tr_key("report_title"), str(self.report_path or suggested), "JSON (*.json)",
            options=QFileDialog.Option.DontConfirmOverwrite)
        if name:
            path = Path(name)
            if not path.suffix:
                path = path.with_suffix(".json")
            if self.valid_report(path):
                self.report_result = None
                self.report_path = path
                self.refresh()

    def clear_report(self):
        if self.state not in BUSY_STATES:
            self.report_result = None
            self.report_path = None
            self.refresh()

    def choose_save_review_folder(self):
        if self.video is None or self.state in BUSY_STATES or self.reviewed_pair:
            return
        source = self.video.expanduser().absolute()
        if not source.is_file():
            QMessageBox.warning(self, self.windowTitle(), self.tr_key("bad_source"))
            return
        folder = self.select_new_review_folder(source, self.tr_key("save_review_action"))
        if folder:
            self.save_review_folder = folder
            self.saved_review_ready = False
            self.refresh()

    def clear_save_review_folder(self):
        if self.state not in BUSY_STATES:
            self.save_review_folder = None
            self.saved_review_ready = False
            self.refresh()

    def open_saved_review_folder(self):
        folder = self.save_review_folder
        if (not self.saved_review_ready or not folder or not folder.is_dir()
                or not QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))):
            QMessageBox.warning(self, self.windowTitle(), self.tr_key("draft_open_failed"))

    def prepare_review_drafts(self):
        if (self.video is None or self.state in BUSY_STATES or self.bundle_error
                or (self.preview and not self.runtime)):
            return
        try:
            source = self.video.expanduser().absolute()
            if not source.is_file():
                raise ValueError(self.tr_key("bad_source"))
            audio_index = self.select_audio_stream(source)
            if audio_index is None:
                return
        except (OSError, ValueError, KeyError) as exc:
            QMessageBox.warning(self, self.windowTitle(), str(exc))
            return
        folder = self.select_new_review_folder(source, self.tr_key("draft_action"))
        if not folder:
            return
        try:
            self.cancel_dir = tempfile.TemporaryDirectory(prefix="avd-stop-")
        except OSError as exc:
            QMessageBox.warning(self, self.windowTitle(), str(exc))
            return
        self.output = None
        self.draft_folder = folder
        self.stop_requested = False
        self.reset_log()
        self.stage = 0
        self.pending = ""
        self.decoder.reset()
        self.state = "drafting"
        self.refresh()
        python, assets, mrx = self.pipeline_runtime()
        # The pipeline requires an unused MP4 path, but draft mode never exports it.
        unused_output = folder.parent / f".avd-review-{uuid.uuid4().hex}.mp4"
        args = ["-m", "source.pipeline", str(source), str(Path(assets).resolve()),
                str(Path(mrx).resolve()), str(unused_output), "--prepare-review-dir", str(folder),
                "--cancel-file", str(Path(self.cancel_dir.name) / "stop"),
                "--audio-stream-index", str(audio_index)]
        self.process.start(python, args)

    def start_job(self):
        if self.preview and not self.runtime:
            return
        if self.video is None or self.state in BUSY_STATES:
            return
        error = "bad_source"
        try:
            source = self.video.expanduser().absolute()
            if not source.is_file():
                raise ValueError
            error = "bad_target"
            target = Path(self.save_edit.text()).expanduser().absolute()
            if (target.suffix.lower() != ".mp4" or not target.parent.is_dir()
                    or target.exists() or target.is_symlink()):
                raise ValueError
        except (ValueError, RuntimeError, OSError):
            QMessageBox.warning(self, self.windowTitle(), self.tr_key(error))
            return
        if self.report_path and not self.valid_report(self.report_path):
            return
        if self.save_review_folder and (self.reviewed_pair or self.save_review_folder.exists()
                                        or self.save_review_folder.is_symlink()
                                        or not self.save_review_folder.parent.is_dir()
                                        or self.save_review_folder.resolve() == target):
            QMessageBox.warning(self, self.windowTitle(), self.tr_key("draft_invalid"))
            return
        if self.reviewed_pair:
            try:
                from .pipeline import reviewed_subtitles, short_subtitles
                reviewed = reviewed_subtitles(*self.reviewed_pair, None)
                short_subtitles(self.reviewed_short, reviewed, self.reviewed_pair)
            except (OSError, ValueError, RuntimeError) as exc:
                QMessageBox.warning(self, self.tr_key("review_files"), self.tr_key("review_invalid") + "\n" + str(exc))
                return
        if self.protected_file:
            try:
                intervals = self.read_protected_intervals(self.protected_file)
                if self.reviewed_pair:
                    from .pipeline import check_demonstration_overlap
                    check_demonstration_overlap(*self.reviewed_pair, intervals)
            except (OSError, ValueError, RuntimeError) as exc:
                QMessageBox.warning(self, self.tr_key("protect_choose"), self.tr_key("protect_invalid") + "\n" + str(exc))
                return
        try:
            audio_stream_index = self.select_audio_stream(source)
            if audio_stream_index is None:
                return
        except (OSError, ValueError, KeyError) as exc:
            QMessageBox.warning(self, self.windowTitle(), str(exc))
            return
        self.output = target
        try:
            self.cancel_dir = tempfile.TemporaryDirectory(prefix="avd-stop-")
        except OSError as exc:
            self.log.appendPlainText(str(exc))
            self.state = "failed"
            self.refresh()
            return
        self.stop_requested = False
        self.saved_review_ready = False
        self.reset_log()
        self.stage = 0
        self.pending = ""
        self.decoder.reset()
        self.state = "running"
        self.refresh()
        self.draft_folder = None
        python, assets, mrx = self.pipeline_runtime()
        args = ["-m", "source.pipeline", str(source),
                str(Path(assets).resolve()), str(Path(mrx).resolve()), str(self.output),
                "--resume", "--cancel-file", str(Path(self.cancel_dir.name) / "stop")]
        if self.reviewed_pair:
            args.extend(("--reviewed-source", str(self.reviewed_pair[0]),
                         "--reviewed-target", str(self.reviewed_pair[1])))
        if self.reviewed_short:
            args.extend(("--reviewed-short", str(self.reviewed_short)))
        if self.protected_file:
            args.extend(("--protected-srt", str(self.protected_file)))
        if self.report_path:
            args.extend(("--narration-report", str(self.report_path)))
        if self.save_review_folder:
            args.extend(("--save-review-dir", str(self.save_review_folder)))
        args.extend(("--audio-stream-index", str(audio_stream_index)))
        self.process.start(python, args)

    def request_stop(self):
        limit = 2 if self.state == "drafting" else 6
        if (self.state not in ("running", "drafting") or self.stop_requested
                or self.stage >= limit or self.cancel_dir is None):
            return
        try:
            (Path(self.cancel_dir.name) / "stop").touch()
        except OSError:
            QMessageBox.warning(self, "AI Video Dubber", self.tr_key("stop_failed"))
            return
        self.stop_requested = True
        self.refresh()

    def cleanup_cancel(self):
        if self.cancel_dir is not None:
            self.cancel_dir.cleanup()
            self.cancel_dir = None

    def reset_log(self):
        self.report_result = None
        self.original_times.clear()
        self.retained_summary = None
        self.missed_windows.clear()
        self.review_warnings.clear()
        self.log.clear()
        self.log.setMaximumBlockCount(500)

    def summarize_intervals(self):
        if not self.original_times and not self.missed_windows and not self.review_warnings:
            return
        # Keep the rolling log bounded during separation. Rebuild the complete
        # interval list once, even when it exceeds the rolling buffer itself.
        lines = [line for line in self.log.toPlainText().splitlines()
                 if not line.startswith(("AVD_ORIGINAL ", "AVD_MISSED ", "AVD_REVIEW "))]
        lines.extend(line for _, _, line in self.missed_windows)
        lines.extend("AVD_ORIGINAL " + interval for interval in self.original_times)
        lines.extend(line for _, line in self.review_warnings)
        self.log.setMaximumBlockCount(500 + len(self.original_times) + len(self.missed_windows)
                                      + len(self.review_warnings))
        self.log.setPlainText("\n".join(lines))

    def read_output(self):
        data = self.decoder.decode(bytes(self.process.readAllStandardOutput()))
        self.consume_output(data)

    def consume_output(self, data):
        self.log.insertPlainText(data)
        lines = (self.pending + data).split("\n")
        self.pending = lines.pop()[-4096:]
        for line in lines:
            if self.report_path and self.state == "running":
                if line.rstrip("\r") == "AVD_REPORT_RECOVERED":
                    self.report_result = "report_recovered"
                    self.report_path = self.report_path.with_suffix(".recovered.json")
                elif line.rstrip("\r") == "AVD_REPORT_FAILED":
                    self.report_result = "report_failed"
            if line.rstrip("\r") == "AVD_REVIEW_SAVED" and self.state == "running":
                self.saved_review_ready = bool(self.save_review_folder and self.save_review_folder.is_dir())
            summary = re.fullmatch(r"AVD_RETAINED_MS (\d{1,15})/(\d{1,15})\r?", line)
            if summary and self.state == "running":
                retained, total = map(int, summary.groups())
                if 0 < retained <= total:
                    self.retained_summary = retained, total
            coverage = re.fullmatch(
                r"AVD_COVERAGE (recognized|translated) (\d+)/(\d+) ms \(([\d.]+)%\)\r?", line)
            if coverage:
                kind, numerator, denominator, percent = coverage.groups()
                self.status.setText(f"{self.tr_key('coverage_' + kind)}: "
                                    f"{numerator}/{denominator} ms ({percent}%)")
            warning = re.fullmatch(r"AVD_ORIGINAL (\d+:\d\d:\d\d,\d{3} - \d+:\d\d:\d\d,\d{3})\r?", line)
            if warning and self.state == "running":
                self.original_times.append(warning.group(1))
            missed = re.fullmatch(
                r"AVD_MISSED (music|uncertain) (\d+:\d\d:\d\d,\d{3} - \d+:\d\d:\d\d,\d{3}) "
                r"\(window \d+, \d+ attempts?\)\r?", line)
            if missed and self.state == "running":
                self.missed_windows.append((missed.group(1), missed.group(2), line.rstrip("\r")))
            review = re.fullmatch(
                r"AVD_REVIEW (?:numeric|language|pronunciation) "
                r"(\d+:\d\d:\d\d,\d{3}) - \d+:\d\d:\d\d,\d{3} .+\r?", line)
            if review and self.state == "running":
                self.review_warnings.append((review.group(1), line.rstrip("\r")))
            match = re.fullmatch(r"AVD_STAGE ([1-6])/6\r?", line)
            if match and self.state == "running":
                stage = int(match.group(1))
                if stage == self.stage + 1:
                    self.stage = stage
                    self.refresh()
            match = re.fullmatch(r"AVD_STAGE ([1-2])/2\r?", line)
            if match and self.state == "drafting":
                stage = int(match.group(1))
                if stage == self.stage + 1:
                    self.stage = stage
                    self.refresh()

    def finished(self, code, status):
        self.read_output()
        self.consume_output(self.decoder.decode(b"", final=True))
        if self.state == "preparing":
            self.state = ("models_ready" if code == 0 and status == QProcess.ExitStatus.NormalExit
                          else "setup_failed")
            if self.state == "models_ready" and self.bundled_config:
                try:
                    self.runtime = validate_engine(self.bundled_config)
                except (OSError, ValueError) as exc:
                    self.log.appendPlainText(str(exc))
                    self.state = "setup_failed"
            self.refresh()
            return
        if self.state == "drafting":
            ready = (code == 0 and status == QProcess.ExitStatus.NormalExit and self.draft_folder
                     and all((self.draft_folder / name).is_file() for name in DRAFT_FILES))
            self.state = "drafts_ready" if ready else "draft_failed"
            if code == 3 and status == QProcess.ExitStatus.NormalExit:
                self.state = "cancelled"
            self.cleanup_cancel()
            self.refresh()
            return
        self.summarize_intervals()
        self.state = ("done" if code == 0 and status == QProcess.ExitStatus.NormalExit
                      and self.output and self.output.is_file() else "failed")
        if code == 3 and status == QProcess.ExitStatus.NormalExit:
            self.state = "cancelled"
        self.cleanup_cancel()
        self.refresh()

    def process_error(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self.log.appendPlainText(self.process.errorString())
            self.state = ("setup_failed" if self.state == "preparing" else
                          "draft_failed" if self.state == "drafting" else "failed")
            self.cleanup_cancel()
            self.refresh()

    def open_video(self):
        if self.state == "drafts_ready" and self.draft_folder:
            if not self.draft_folder.is_dir() or not QDesktopServices.openUrl(
                    QUrl.fromLocalFile(str(self.draft_folder))):
                QMessageBox.warning(self, self.windowTitle(),
                                    self.tr_key("draft_open_failed") + "\n" + str(self.draft_folder))
            return
        if self.state == "done" and self.output:
            if not self.output.is_file() or not QDesktopServices.openUrl(
                    QUrl.fromLocalFile(str(self.output.absolute()))):
                QMessageBox.warning(self, self.windowTitle(),
                                    self.tr_key("video_open_failed") + "\n" + str(self.output))

    def closeEvent(self, event):
        if self.state in BUSY_STATES or (self.voice_dialog and self.voice_dialog.busy):
            QMessageBox.information(self, "AI Video Dubber", self.tr_key("busy"))
            event.ignore()
        else:
            event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = SimpleWindow()
    window.show()
    sys.exit(app.exec())
