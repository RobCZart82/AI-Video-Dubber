# SPDX-License-Identifier: GPL-3.0-or-later
"""Guided creation of a local engine connection file."""
from pathlib import Path

from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QFileDialog, QFormLayout,
                               QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton,
                               QVBoxLayout, QWidget)

from .local_engine import TOOLS, create_engine, tool_path, validate_engine


class EngineSetupDialog(QDialog):
    def __init__(self, parent, translate, assets, mrx):
        super().__init__(parent)
        self.tr_key = translate
        self.created_path = None
        self.setWindowTitle(translate("create_engine"))
        self.resize(620, 420)
        layout = QVBoxLayout(self)
        hint = QLabel(translate("engine_setup_hint"))
        hint.setWordWrap(True)
        layout.addWidget(hint)
        form = QFormLayout()
        layout.addLayout(form)
        self.fields = {}
        for key, label, initial, is_file in (
            ("python", translate("python_path"), "", True),
            ("assets", translate("assets"), str(assets), False),
            ("mrx", translate("mrx"), str(mrx), False),
            *((tool, tool + " " + translate("tool_folder"), "", False) for tool in TOOLS),
        ):
            row = QWidget()
            line = QHBoxLayout(row)
            line.setContentsMargins(0, 0, 0, 0)
            field = QLineEdit(initial)
            field.setAccessibleName(label)
            self.fields[key] = field
            browse = QPushButton(translate("browse"))
            browse.setAccessibleName(label + " · " + translate("browse"))
            browse.clicked.connect(lambda _checked=False, k=key, f=is_file: self.browse(k, f))
            line.addWidget(field, 1)
            line.addWidget(browse)
            form.addRow(label, row)
        layout.addStretch(1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(translate("dialog_cancel"))
        create = buttons.addButton(translate("create_connect"), QDialogButtonBox.ButtonRole.AcceptRole)
        create.clicked.connect(self.create_connection_file)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def browse(self, key, is_file):
        field = self.fields[key]
        if is_file:
            path, _ = QFileDialog.getOpenFileName(self, self.tr_key("python_path"), field.text())
        else:
            path = QFileDialog.getExistingDirectory(self, self.tr_key("browse"), field.text())
        if not path:
            return
        field.setText(path)
        if key in TOOLS:
            for tool in TOOLS:
                if not self.fields[tool].text() and tool_path([path], tool):
                    self.fields[tool].setText(path)

    def create_connection_file(self):
        try:
            values = {key: field.text().strip() for key, field in self.fields.items()}
            if not all(values.values()):
                raise ValueError(self.tr_key("fill_engine_paths"))
            for tool in TOOLS:
                if tool_path([values[tool]], tool) is None:
                    raise ValueError(tool)
            config = {key: values[key] for key in ("python", "assets", "mrx")}
            config["bins"] = list(dict.fromkeys(values[tool] for tool in TOOLS))
            validate_engine(config)
            folder = QFileDialog.getExistingDirectory(self, self.tr_key("connection_folder"))
            if not folder:
                return
            path = create_engine(Path(folder) / "local-runtime.json", config)
        except FileExistsError:
            QMessageBox.warning(self, self.tr_key("create_engine"), self.tr_key("connection_exists"))
            return
        except (OSError, ValueError, RecursionError) as exc:
            QMessageBox.warning(self, self.tr_key("create_engine"),
                                self.tr_key("invalid_engine") + "\n" + str(exc))
            return
        self.created_path = path
        self.accept()
