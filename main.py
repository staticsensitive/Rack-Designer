"""Interactive Network Rack Builder — Application entry point, main window, theming, and export."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Optional

from PySide6.QtCore import QMarginsF, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import (
    QAction,
    QColor,
    QFont,
    QIcon,
    QImage,
    QKeySequence,
    QPageLayout,
    QPageSize,
    QPainter,
    QPdfWriter,
    QPen,
    QUndoStack,
)
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QSplitter,
    QStatusBar,
    QToolBar,
)

from library import EquipmentLibrary, build_sample_rack
from models import Rack
from rack_canvas import RackCanvasView, RackScene
from widgets import (
    AddUnitCommand,
    EquipmentLibraryWidget,
    MoveUnitCommand,
    PropertiesAndMetricsSidebar,
    RemoveUnitCommand,
    ResizeRackCommand,
    UpdateUnitPropertiesCommand,
)


DARK_STYLESHEET = """
QMainWindow, QDialog {
    background-color: #0d1117;
    color: #e2e8f0;
    font-family: "Inter", "SF Pro Text", "Segoe UI", sans-serif;
    font-size: 12px;
}
QWidget {
    color: #e2e8f0;
}
QMenuBar {
    background-color: #111827;
    border-bottom: 1px solid #1f2937;
    padding: 2px 6px;
}
QMenuBar::item {
    padding: 5px 10px;
    border-radius: 4px;
    background: transparent;
}
QMenuBar::item:selected {
    background-color: #1e293b;
}
QMenu {
    background-color: #161d29;
    border: 1px solid #334155;
    padding: 4px;
}
QMenu::item {
    padding: 6px 24px 6px 12px;
    border-radius: 4px;
}
QMenu::item:selected {
    background-color: #0284c7;
    color: #ffffff;
}
QToolBar {
    background-color: #111827;
    border-bottom: 1px solid #1f2937;
    spacing: 4px;
    padding: 5px 8px;
}
QToolBar::separator {
    background-color: #334155;
    width: 1px;
    margin: 4px 5px;
}
QToolButton {
    background-color: #1e293b;
    color: #e2e8f0;
    border: 1px solid #334155;
    border-radius: 5px;
    padding: 5px 8px;
    font-weight: 500;
}
QToolButton:hover {
    background-color: #293548;
    border-color: #38bdf8;
}
QToolButton:pressed, QToolButton:checked {
    background-color: #0369a1;
    border-color: #38bdf8;
    color: #ffffff;
}
QToolButton:disabled {
    background-color: #141a24;
    color: #475569;
    border-color: #1e293b;
}
QSplitter::handle {
    background-color: #1e293b;
    width: 2px;
}
QGroupBox {
    background-color: #131923;
    border: 1px solid #263244;
    border-radius: 8px;
    margin-top: 14px;
    padding: 12px 10px 10px 10px;
    font-weight: 700;
    font-size: 11px;
    color: #94a3b8;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 6px;
    color: #38bdf8;
    letter-spacing: 0.6px;
}
QLabel#SidebarSectionTitle {
    font-size: 11px;
    font-weight: 700;
    color: #38bdf8;
    letter-spacing: 0.8px;
}
QLabel#InspectorTitle {
    font-size: 14px;
    font-weight: 700;
    color: #f8fafc;
}
QLabel#MutedHint {
    color: #94a3b8;
    font-size: 11px;
}
QLabel#MetricLabel {
    font-weight: 600;
    color: #cbd5e1;
}
QLabel#MetricValueSmall {
    font-weight: 700;
    color: #38bdf8;
}
QFrame#MetricCard {
    background-color: #0d121a;
    border: 1px solid #243042;
    border-radius: 6px;
}
QLabel#MetricCardTitle {
    font-size: 9px;
    font-weight: 700;
    color: #64748b;
    letter-spacing: 0.6px;
}
QLabel#MetricCardValue {
    font-size: 13px;
    font-weight: 700;
    color: #f1f5f9;
}
QLineEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox, QComboBox {
    background-color: #0b0f16;
    color: #f1f5f9;
    border: 1px solid #334155;
    border-radius: 5px;
    padding: 5px 8px;
    selection-background-color: #0284c7;
}
QLineEdit:focus, QPlainTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {
    border-color: #38bdf8;
}
QComboBox::drop-down {
    border: none;
    width: 20px;
}
QComboBox QAbstractItemView {
    background-color: #161d29;
    color: #f1f5f9;
    border: 1px solid #334155;
    selection-background-color: #0284c7;
}
QTreeWidget {
    background-color: #11161f;
    border: 1px solid #243042;
    border-radius: 6px;
    outline: none;
    padding: 4px;
}
QTreeWidget::item {
    padding: 4px 4px;
    border-radius: 4px;
}
QTreeWidget::item:hover {
    background-color: #1e293b;
}
QTreeWidget::item:selected {
    background-color: #0c4a6e;
    color: #f8fafc;
}
QPushButton {
    background-color: #1e293b;
    color: #e2e8f0;
    border: 1px solid #334155;
    border-radius: 5px;
    padding: 6px 12px;
    font-weight: 600;
}
QPushButton:hover {
    background-color: #293548;
    border-color: #475569;
}
QPushButton#PrimaryButton {
    background-color: #0284c7;
    border-color: #0ea5e9;
    color: #ffffff;
}
QPushButton#PrimaryButton:hover {
    background-color: #0369a1;
}
QPushButton#DangerButton {
    background-color: #7f1d1d;
    border-color: #dc2626;
    color: #fee2e2;
}
QPushButton#DangerButton:hover {
    background-color: #991b1b;
}
QProgressBar {
    background-color: #0b0f16;
    border: 1px solid #334155;
    border-radius: 5px;
    text-align: center;
    color: #f8fafc;
    font-weight: 700;
    font-size: 11px;
}
QProgressBar::chunk {
    background-color: #0ea5e9;
    border-radius: 4px;
}
QScrollArea, QWidget#SidebarContainer {
    background-color: #0d1117;
    border: none;
}
QStatusBar {
    background-color: #111827;
    border-top: 1px solid #1f2937;
    color: #94a3b8;
}
QScrollBar:vertical {
    background: #0d1117;
    width: 10px;
    margin: 0;
}
QScrollBar::handle:vertical {
    background: #334155;
    min-height: 28px;
    border-radius: 5px;
}
QScrollBar::handle:vertical:hover {
    background: #475569;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
"""

LIGHT_STYLESHEET = """
QMainWindow, QDialog {
    background-color: #f1f5f9;
    color: #0f172a;
    font-family: "Inter", "SF Pro Text", "Segoe UI", sans-serif;
    font-size: 12px;
}
QWidget {
    color: #0f172a;
}
QMenuBar, QToolBar {
    background-color: #ffffff;
    border-bottom: 1px solid #cbd5e1;
    spacing: 6px;
    padding: 4px 8px;
}
QToolButton {
    background-color: #f8fafc;
    color: #0f172a;
    border: 1px solid #cbd5e1;
    border-radius: 5px;
    padding: 5px 10px;
    font-weight: 500;
}
QToolButton:hover {
    background-color: #e2e8f0;
    border-color: #0284c7;
}
QToolButton:checked {
    background-color: #0284c7;
    color: #ffffff;
    border-color: #0284c7;
}
QGroupBox {
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    margin-top: 14px;
    padding: 12px 10px 10px 10px;
    font-weight: 700;
    font-size: 11px;
    color: #475569;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 6px;
    color: #0284c7;
}
QLabel#SidebarSectionTitle {
    font-size: 11px;
    font-weight: 700;
    color: #0284c7;
    letter-spacing: 0.8px;
}
QLabel#InspectorTitle {
    font-size: 14px;
    font-weight: 700;
    color: #0f172a;
}
QLabel#MutedHint {
    color: #64748b;
    font-size: 11px;
}
QLabel#MetricValueSmall {
    font-weight: 700;
    color: #0284c7;
}
QFrame#MetricCard {
    background-color: #f8fafc;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
}
QLabel#MetricCardTitle {
    font-size: 9px;
    font-weight: 700;
    color: #64748b;
}
QLabel#MetricCardValue {
    font-size: 13px;
    font-weight: 700;
    color: #0f172a;
}
QScrollArea, QWidget#SidebarContainer {
    background-color: #f1f5f9;
    border: none;
}
QLineEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox, QComboBox {
    background-color: #ffffff;
    color: #0f172a;
    border: 1px solid #cbd5e1;
    border-radius: 5px;
    padding: 5px 8px;
}
QLineEdit:focus, QPlainTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {
    border-color: #0284c7;
}
QTreeWidget {
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 4px;
}
QTreeWidget::item {
    padding: 4px 4px;
    border-radius: 4px;
}
QTreeWidget::item:selected {
    background-color: #e0f2fe;
    color: #0c4a6e;
}
QPushButton {
    background-color: #ffffff;
    color: #0f172a;
    border: 1px solid #cbd5e1;
    border-radius: 5px;
    padding: 6px 12px;
    font-weight: 600;
}
QPushButton#PrimaryButton {
    background-color: #0284c7;
    border-color: #0284c7;
    color: #ffffff;
}
QPushButton#DangerButton {
    background-color: #dc2626;
    border-color: #dc2626;
    color: #ffffff;
}
QProgressBar {
    background-color: #e2e8f0;
    border: 1px solid #cbd5e1;
    border-radius: 5px;
    text-align: center;
    color: #0f172a;
    font-weight: 700;
}
QStatusBar {
    background-color: #ffffff;
    border-top: 1px solid #cbd5e1;
    color: #475569;
}
"""


class MainWindow(QMainWindow):
    """Primary desktop window for the Interactive Network Rack Builder."""

    STANDARD_RACK_SIZES = [12, 24, 42, 48]

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Interactive Network Rack Builder")
        self.resize(1380, 900)

        self._dark_mode = True
        self._current_file: Optional[Path] = None
        self._syncing_controls = False

        self.library = EquipmentLibrary()
        self.rack = build_sample_rack(self.library)
        self.undo_stack = QUndoStack(self)
        self.undo_stack.cleanChanged.connect(self._update_window_title)

        # Core widgets
        self.rack_scene = RackScene(self.rack, dark_mode=self._dark_mode)
        self.rack_view = RackCanvasView(self.rack_scene, self.library.get)
        self.library_sidebar = EquipmentLibraryWidget(self.library)
        self.inspector_sidebar = PropertiesAndMetricsSidebar()

        self._setup_layout()
        self._setup_actions_and_menus()
        self._connect_signals()
        self._apply_theme(self._dark_mode)
        self._refresh_all(preserve_selection=None)

        QTimer.singleShot(80, self.rack_view.fit_rack_in_view)

    def _setup_layout(self) -> None:
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self.library_sidebar)
        splitter.addWidget(self.rack_view)
        splitter.addWidget(self.inspector_sidebar)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 0)
        splitter.setSizes([285, 745, 350])
        self.setCentralWidget(splitter)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.zoom_status_label = QLabel("Zoom: 100%")
        self.status_bar.addPermanentWidget(self.zoom_status_label)
        self.status_bar.showMessage("Ready — Drag equipment from the library onto the 19-inch rack.")

    def _setup_actions_and_menus(self) -> None:
        # Actions
        self.act_new = QAction("New", self)
        self.act_new.setToolTip("Create a new empty rack")
        self.act_new.setShortcut(QKeySequence.StandardKey.New)
        self.act_new.triggered.connect(self.new_rack)

        self.act_sample = QAction("Sample", self)
        self.act_sample.setToolTip("Load a populated 42U enterprise network rack")
        self.act_sample.triggered.connect(self.load_sample_rack)

        self.act_open = QAction("Open...", self)
        self.act_open.setShortcut(QKeySequence.StandardKey.Open)
        self.act_open.triggered.connect(self.open_rack_file)

        self.act_save = QAction("Save", self)
        self.act_save.setShortcut(QKeySequence.StandardKey.Save)
        self.act_save.triggered.connect(self.save_rack_file)

        self.act_save_as = QAction("Save As...", self)
        self.act_save_as.setShortcut(QKeySequence.StandardKey.SaveAs)
        self.act_save_as.triggered.connect(self.save_rack_file_as)

        self.act_export_png = QAction("Export PNG", self)
        self.act_export_png.setShortcut("Ctrl+E")
        self.act_export_png.triggered.connect(self.export_png)

        self.act_export_pdf = QAction("Export PDF", self)
        self.act_export_pdf.setShortcut("Ctrl+Shift+E")
        self.act_export_pdf.triggered.connect(self.export_pdf)

        self.act_undo = self.undo_stack.createUndoAction(self, "Undo")
        self.act_undo.setShortcut(QKeySequence.StandardKey.Undo)

        self.act_redo = self.undo_stack.createRedoAction(self, "Redo")
        self.act_redo.setShortcut(QKeySequence.StandardKey.Redo)

        # Compact toolbar versions so long command descriptions don't push toolbar buttons off-screen
        self.act_tb_undo = QAction("Undo", self)
        self.act_tb_undo.setEnabled(False)
        self.act_tb_undo.triggered.connect(self.undo_stack.undo)
        self.undo_stack.canUndoChanged.connect(self.act_tb_undo.setEnabled)
        self.undo_stack.undoTextChanged.connect(
            lambda txt: self.act_tb_undo.setToolTip(f"Undo {txt}" if txt else "Undo")
        )

        self.act_tb_redo = QAction("Redo", self)
        self.act_tb_redo.setEnabled(False)
        self.act_tb_redo.triggered.connect(self.undo_stack.redo)
        self.undo_stack.canRedoChanged.connect(self.act_tb_redo.setEnabled)
        self.undo_stack.redoTextChanged.connect(
            lambda txt: self.act_tb_redo.setToolTip(f"Redo {txt}" if txt else "Redo")
        )

        self.act_delete = QAction("Delete Selected", self)
        self.act_delete.setShortcut("Delete")
        self.act_delete.triggered.connect(self._delete_selected_unit)

        self.act_clear = QAction("Clear Rack", self)
        self.act_clear.triggered.connect(self.clear_rack)

        self.act_numbering = QAction("Bottom-Up (1↑)", self)
        self.act_numbering.setCheckable(True)
        self.act_numbering.setToolTip("Toggle U-slot numbering between Bottom-Up (1U at bottom) and Top-Down (1U at top)")
        self.act_numbering.toggled.connect(self._toggle_numbering_direction)

        self.act_zoom_in = QAction("Zoom +", self)
        self.act_zoom_in.setShortcut(QKeySequence.StandardKey.ZoomIn)
        self.act_zoom_in.triggered.connect(self.rack_view.zoom_in)

        self.act_zoom_out = QAction("Zoom -", self)
        self.act_zoom_out.setShortcut(QKeySequence.StandardKey.ZoomOut)
        self.act_zoom_out.triggered.connect(self.rack_view.zoom_out)

        self.act_fit = QAction("Fit", self)
        self.act_fit.setToolTip("Fit full rack to viewport (Ctrl+0)")
        self.act_fit.setShortcut("Ctrl+0")
        self.act_fit.triggered.connect(self.rack_view.fit_rack_in_view)

        self.act_theme = QAction("Light Mode", self)
        self.act_theme.setCheckable(True)
        self.act_theme.toggled.connect(self._on_theme_toggled)

        # Menu bar
        mb = self.menuBar()
        file_menu = mb.addMenu("&File")
        file_menu.addAction(self.act_new)
        file_menu.addAction(self.act_sample)
        file_menu.addSeparator()
        file_menu.addAction(self.act_open)
        file_menu.addAction(self.act_save)
        file_menu.addAction(self.act_save_as)
        file_menu.addSeparator()
        file_menu.addAction(self.act_export_png)
        file_menu.addAction(self.act_export_pdf)
        file_menu.addSeparator()
        act_quit = file_menu.addAction("Quit")
        act_quit.setShortcut(QKeySequence.StandardKey.Quit)
        act_quit.triggered.connect(self.close)

        edit_menu = mb.addMenu("&Edit")
        edit_menu.addAction(self.act_undo)
        edit_menu.addAction(self.act_redo)
        edit_menu.addSeparator()
        edit_menu.addAction(self.act_delete)
        edit_menu.addAction(self.act_clear)

        rack_menu = mb.addMenu("&Rack")
        for size_u in self.STANDARD_RACK_SIZES:
            act_sz = rack_menu.addAction(f"Set Height to {size_u}U")
            act_sz.triggered.connect(lambda checked=False, u=size_u: self._request_rack_resize(u))
        rack_menu.addSeparator()
        rack_menu.addAction(self.act_numbering)

        view_menu = mb.addMenu("&View")
        view_menu.addAction(self.act_zoom_in)
        view_menu.addAction(self.act_zoom_out)
        view_menu.addAction(self.act_fit)
        view_menu.addSeparator()
        view_menu.addAction(self.act_theme)

        # Toolbar
        tb = QToolBar("Main Toolbar")
        tb.setMovable(False)
        tb.setIconSize(QSize(16, 16))
        self.addToolBar(tb)

        tb.addAction(self.act_new)
        tb.addAction(self.act_open)
        tb.addAction(self.act_save)
        tb.addSeparator()
        tb.addAction(self.act_export_png)
        tb.addAction(self.act_export_pdf)
        tb.addSeparator()
        tb.addAction(self.act_tb_undo)
        tb.addAction(self.act_tb_redo)
        tb.addSeparator()

        size_lbl = QLabel(" Rack Size: ")
        tb.addWidget(size_lbl)
        self.rack_size_combo = QComboBox()
        for u in self.STANDARD_RACK_SIZES:
            self.rack_size_combo.addItem(f"{u}U", u)
        self.rack_size_combo.setCurrentIndex(self.STANDARD_RACK_SIZES.index(42))
        self.rack_size_combo.setFixedWidth(74)
        self.rack_size_combo.currentIndexChanged.connect(self._on_rack_size_combo_changed)
        tb.addWidget(self.rack_size_combo)

        tb.addAction(self.act_numbering)
        tb.addSeparator()
        tb.addAction(self.act_zoom_out)
        tb.addAction(self.act_fit)
        tb.addAction(self.act_zoom_in)
        tb.addSeparator()
        tb.addAction(self.act_sample)
        tb.addAction(self.act_theme)

    def _connect_signals(self) -> None:
        self.rack_scene.unit_selected.connect(self._on_unit_selected)
        self.rack_scene.unit_drop_requested.connect(self._on_unit_drop)
        self.rack_scene.unit_move_requested.connect(self._on_unit_move)
        self.rack_scene.unit_delete_requested.connect(self._on_unit_delete)
        self.rack_scene.unit_duplicate_requested.connect(self._on_unit_duplicate)
        self.rack_scene.unit_toggle_mount_requested.connect(self._on_unit_toggle_mount)

        self.rack_view.zoom_changed.connect(
            lambda z: self.zoom_status_label.setText(f"Zoom: {int(round(z * 100))}%")
        )

        self.library_sidebar.custom_template_added.connect(self._on_custom_template_added)
        self.library_sidebar.quick_add_requested.connect(self._on_quick_add_template)

        self.inspector_sidebar.unit_properties_changed.connect(self._on_unit_properties_changed)
        self.inspector_sidebar.unit_delete_clicked.connect(self._on_unit_delete)
        self.inspector_sidebar.rack_name_changed.connect(self._on_rack_name_changed)

    # ------------------------------------------------------------------
    # Theme & UI Synchronization
    # ------------------------------------------------------------------

    def _apply_theme(self, dark_mode: bool) -> None:
        self._dark_mode = dark_mode
        QApplication.instance().setStyleSheet(DARK_STYLESHEET if dark_mode else LIGHT_STYLESHEET)
        self.rack_scene.set_theme(dark_mode)
        self.act_theme.setText("Light Mode" if dark_mode else "Dark Mode")

    def _on_theme_toggled(self, checked: bool) -> None:
        self._apply_theme(not checked)

    def _update_window_title(self, clean: bool = True) -> None:
        file_part = self._current_file.name if self._current_file else "Untitled"
        dirty = "" if self.undo_stack.isClean() else " *"
        self.setWindowTitle(f"Interactive Network Rack Builder — {self.rack.name} [{file_part}]{dirty}")

    def _refresh_all(self, preserve_selection: Optional[str] = None) -> None:
        self._syncing_controls = True
        try:
            idx = self.rack_size_combo.findData(self.rack.total_u)
            if idx < 0:
                self.rack_size_combo.addItem(f"{self.rack.total_u}U", self.rack.total_u)
                idx = self.rack_size_combo.findData(self.rack.total_u)
            self.rack_size_combo.setCurrentIndex(idx)

            self.act_numbering.setChecked(self.rack.numbering_top_down)
            self.act_numbering.setText(
                "Top-Down (1↓)" if self.rack.numbering_top_down else "Bottom-Up (1↑)"
            )
        finally:
            self._syncing_controls = False

        self.rack_scene.set_rack(self.rack)
        if preserve_selection:
            self.rack_scene.select_unit(preserve_selection)
        selected_id = self.rack_scene.selected_instance_id()
        unit = self.rack.find_unit(selected_id) if selected_id else None
        self.inspector_sidebar.inspect_unit(unit, self.rack)
        self.inspector_sidebar.update_metrics(self.rack)
        self._update_window_title()

    def _on_model_mutated(self, select_id: Optional[str]) -> None:
        self._refresh_all(preserve_selection=select_id)

    # ------------------------------------------------------------------
    # Equipment Operations (Routed through QUndoStack)
    # ------------------------------------------------------------------

    def _on_unit_selected(self, instance_id: Optional[str]) -> None:
        unit = self.rack.find_unit(instance_id) if instance_id else None
        self.inspector_sidebar.inspect_unit(unit, self.rack)

    def _on_unit_drop(self, template_id: str, start_u: int) -> None:
        tmpl = self.library.get(template_id)
        if tmpl is None:
            return
        if not self.rack.can_place(start_u, tmpl.u_height):
            self.status_bar.showMessage("Cannot place equipment: slot collision or out of bounds.", 3000)
            return
        unit = tmpl.create_unit(start_u=start_u)
        self.undo_stack.push(AddUnitCommand(self.rack, unit, self._on_model_mutated))
        self.status_bar.showMessage(
            f"Installed {unit.name} at {self.rack.display_u_range(unit)}.", 3000
        )

    def _on_quick_add_template(self, template_id: str) -> None:
        tmpl = self.library.get(template_id)
        if tmpl is None:
            return
        # Find highest open contiguous slot from top down (typical network rack practice)
        chosen_u: Optional[int] = None
        for start_u in range(self.rack.total_u - tmpl.u_height + 1, 0, -1):
            if self.rack.can_place(start_u, tmpl.u_height):
                chosen_u = start_u
                break
        if chosen_u is None:
            QMessageBox.information(
                self,
                "No Space Available",
                f"No contiguous {tmpl.u_height}U space is available in this {self.rack.total_u}U rack.",
            )
            return
        self._on_unit_drop(template_id, chosen_u)

    def _on_unit_move(self, instance_id: str, old_u: int, new_u: int) -> None:
        unit = self.rack.find_unit(instance_id)
        if unit is None or old_u == new_u:
            return
        if not self.rack.can_place(new_u, unit.u_height, ignore_instance_id=instance_id):
            return
        self.undo_stack.push(MoveUnitCommand(self.rack, instance_id, old_u, new_u, self._on_model_mutated))
        self.status_bar.showMessage(f"Moved {unit.display_title()} to {self.rack.display_u_range(unit)}.", 2500)

    def _on_unit_delete(self, instance_id: str) -> None:
        unit = self.rack.find_unit(instance_id)
        if unit is None:
            return
        self.undo_stack.push(RemoveUnitCommand(self.rack, unit, self._on_model_mutated))
        self.status_bar.showMessage(f"Removed {unit.display_title()}.", 2500)

    def _delete_selected_unit(self) -> None:
        sid = self.rack_scene.selected_instance_id()
        if sid:
            self._on_unit_delete(sid)

    def _on_unit_duplicate(self, instance_id: str) -> None:
        unit = self.rack.find_unit(instance_id)
        if unit is None:
            return
        # Try placing right below, then right above, then anywhere open
        candidates = [
            unit.start_u - unit.u_height,
            unit.start_u + unit.u_height,
            *range(self.rack.total_u - unit.u_height + 1, 0, -1),
        ]
        target_u = next(
            (u for u in candidates if self.rack.can_place(u, unit.u_height)),
            None,
        )
        if target_u is None:
            QMessageBox.information(self, "No Space Available", "No free space available to duplicate this unit.")
            return
        copy_unit = unit.clone()
        import uuid

        copy_unit.instance_id = uuid.uuid4().hex
        copy_unit.start_u = target_u
        if copy_unit.hostname:
            copy_unit.hostname = f"{copy_unit.hostname}-COPY"
        self.undo_stack.push(AddUnitCommand(self.rack, copy_unit, self._on_model_mutated))

    def _on_unit_toggle_mount(self, instance_id: str) -> None:
        unit = self.rack.find_unit(instance_id)
        if unit is None:
            return
        next_mount = "Rear" if unit.mounting == "Front" else "Front"
        new_state = {
            "hostname": unit.hostname,
            "ip_address": unit.ip_address,
            "mounting": next_mount,
            "power_watts": unit.power_watts,
            "weight_kg": unit.weight_kg,
            "notes": unit.notes,
        }
        self._on_unit_properties_changed(instance_id, new_state)

    def _on_unit_properties_changed(self, instance_id: str, new_state: Dict[str, Any]) -> None:
        unit = self.rack.find_unit(instance_id)
        if unit is None:
            return
        old_state = {
            "name": unit.name,
            "hostname": unit.hostname,
            "ip_address": unit.ip_address,
            "mounting": unit.mounting,
            "power_watts": unit.power_watts,
            "weight_kg": unit.weight_kg,
            "notes": unit.notes,
        }
        if all(old_state[k] == new_state[k] for k in new_state):
            return
        self.undo_stack.push(
            UpdateUnitPropertiesCommand(self.rack, instance_id, old_state, new_state, self._on_model_mutated)
        )
        self.status_bar.showMessage("Updated unit properties.", 2000)

    def _on_custom_template_added(self, tmpl) -> None:
        self.rack.custom_templates = self.library.custom_templates
        self.status_bar.showMessage(f"Added custom equipment '{tmpl.name}' to library.", 3000)

    def _on_rack_name_changed(self, new_name: str) -> None:
        if new_name != self.rack.name:
            self.rack.name = new_name
            self.rack_scene.update()
            self._update_window_title()

    # ------------------------------------------------------------------
    # Rack Configuration (Size & Numbering)
    # ------------------------------------------------------------------

    def _on_rack_size_combo_changed(self, index: int) -> None:
        if self._syncing_controls or index < 0:
            return
        new_u = int(self.rack_size_combo.itemData(index))
        self._request_rack_resize(new_u)

    def _request_rack_resize(self, new_total_u: int) -> None:
        if new_total_u == self.rack.total_u:
            return
        if not self.rack.can_resize(new_total_u):
            QMessageBox.warning(
                self,
                "Cannot Shrink Rack",
                f"Equipment is currently mounted up to slot U{self.rack.max_occupied_u()}.\n"
                f"Move or remove higher units before resizing to {new_total_u}U.",
            )
            self._refresh_all(preserve_selection=self.rack_scene.selected_instance_id())
            return

        self.undo_stack.push(
            ResizeRackCommand(self.rack, self.rack.total_u, new_total_u, self._on_model_mutated)
        )
        QTimer.singleShot(30, self.rack_view.fit_rack_in_view)
        self.status_bar.showMessage(f"Resized rack to {new_total_u}U.", 2500)

    def _toggle_numbering_direction(self, checked: bool) -> None:
        if self._syncing_controls:
            return
        self.rack.numbering_top_down = checked
        self._refresh_all(preserve_selection=self.rack_scene.selected_instance_id())

    # ------------------------------------------------------------------
    # File Operations (New / Open / Save / Clear)
    # ------------------------------------------------------------------

    def _confirm_discard_changes(self) -> bool:
        if self.undo_stack.isClean():
            return True
        ans = QMessageBox.question(
            self,
            "Unsaved Changes",
            "You have unsaved changes to the current rack layout. Discard them?",
            QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        return ans == QMessageBox.StandardButton.Discard

    def new_rack(self) -> None:
        if not self._confirm_discard_changes():
            return
        self.rack = Rack(name="New Network Rack", total_u=42, numbering_top_down=False)
        self.rack.custom_templates = self.library.custom_templates
        self._current_file = None
        self.undo_stack.clear()
        self._refresh_all()
        QTimer.singleShot(30, self.rack_view.fit_rack_in_view)
        self.status_bar.showMessage("Created a new 42U rack.", 2500)

    def load_sample_rack(self) -> None:
        if not self._confirm_discard_changes():
            return
        self.rack = build_sample_rack(self.library)
        self.rack.custom_templates = self.library.custom_templates
        self._current_file = None
        self.undo_stack.clear()
        self._refresh_all()
        QTimer.singleShot(30, self.rack_view.fit_rack_in_view)
        self.status_bar.showMessage("Loaded sample 42U enterprise network rack.", 3000)

    def clear_rack(self) -> None:
        if not self.rack.units:
            return
        ans = QMessageBox.question(
            self,
            "Clear Rack",
            f"Remove all {len(self.rack.units)} installed units from '{self.rack.name}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if ans != QMessageBox.StandardButton.Yes:
            return
        self.undo_stack.beginMacro("Clear All Units")
        for unit in list(self.rack.units):
            self.undo_stack.push(RemoveUnitCommand(self.rack, unit, self._on_model_mutated))
        self.undo_stack.endMacro()
        self.status_bar.showMessage("Cleared all equipment from rack.", 2500)

    def open_rack_file(self) -> None:
        if not self._confirm_discard_changes():
            return
        path_str, _ = QFileDialog.getOpenFileName(
            self,
            "Open Rack Layout",
            str(self._current_file.parent if self._current_file else Path.home()),
            "Rack Layout JSON (*.json);;All Files (*)",
        )
        if not path_str:
            return
        try:
            payload = Path(path_str).read_text(encoding="utf-8")
            loaded = Rack.from_json(payload)
        except Exception as exc:
            QMessageBox.critical(self, "Load Error", f"Failed to load rack file:\n{exc}")
            return

        self.rack = loaded
        self.library.load_custom_templates(self.rack.custom_templates)
        self.library_sidebar.populate()
        self._current_file = Path(path_str)
        self.undo_stack.clear()
        self._refresh_all()
        QTimer.singleShot(30, self.rack_view.fit_rack_in_view)
        self.status_bar.showMessage(f"Loaded {self._current_file.name}.", 3000)

    def save_rack_file(self) -> None:
        if self._current_file is None:
            self.save_rack_file_as()
            return
        self._write_rack_to_path(self._current_file)

    def save_rack_file_as(self) -> None:
        default_name = f"{self.rack.name.replace(' ', '_').lower()}.json"
        path_str, _ = QFileDialog.getSaveFileName(
            self,
            "Save Rack Layout",
            str((self._current_file.parent if self._current_file else Path.cwd()) / default_name),
            "Rack Layout JSON (*.json)",
        )
        if not path_str:
            return
        if not path_str.lower().endswith(".json"):
            path_str += ".json"
        self._write_rack_to_path(Path(path_str))

    def _write_rack_to_path(self, path: Path) -> None:
        self.rack.custom_templates = self.library.custom_templates
        try:
            path.write_text(self.rack.to_json(), encoding="utf-8")
        except Exception as exc:
            QMessageBox.critical(self, "Save Error", f"Failed to save rack file:\n{exc}")
            return
        self._current_file = path
        self.undo_stack.setClean()
        self._update_window_title()
        self.status_bar.showMessage(f"Saved layout to {path.name}.", 3000)

    # ------------------------------------------------------------------
    # High-Resolution PNG & PDF Spec Sheet Export
    # ------------------------------------------------------------------

    def render_rack_to_image(self, scale: float = 2.0) -> QImage:
        """Render the rack scene plus a crisp telemetry footer into a high-res QImage."""
        prev_sel = self.rack_scene.selected_instance_id()
        self.rack_scene.clearSelection()
        self.rack_scene.hide_ghost()

        src_rect = self.rack_scene.cabinet_rect().adjusted(-24, -24, 24, 24)
        footer_h = 66.0
        img_w = int(round(src_rect.width() * scale))
        img_h = int(round((src_rect.height() + footer_h) * scale))

        image = QImage(img_w, img_h, QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(QColor("#0d1117") if self._dark_mode else QColor("#f8fafc"))

        painter = QPainter(image)
        painter.setRenderHints(
            QPainter.RenderHint.Antialiasing
            | QPainter.RenderHint.TextAntialiasing
            | QPainter.RenderHint.SmoothPixmapTransform
        )

        # Render rack elevation
        target_rect = QRectF(0, 0, src_rect.width() * scale, src_rect.height() * scale)
        self.rack_scene.render(painter, target_rect, src_rect)

        # Render two-line telemetry summary footer strip
        fy = src_rect.height() * scale
        footer_rect = QRectF(0, fy, img_w, footer_h * scale)
        painter.fillRect(footer_rect, QColor("#111827"))
        painter.setPen(QPen(QColor("#334155"), 1.0 * scale))
        painter.drawLine(footer_rect.topLeft(), footer_rect.topRight())

        line1_font = QFont("Inter", max(9, int(8.5 * scale)))
        line1_font.setBold(True)
        painter.setFont(line1_font)
        painter.setPen(QColor("#f8fafc"))
        line1 = (
            f"{self.rack.name}   •   "
            f"Space: {self.rack.used_u()}/{self.rack.total_u}U ({self.rack.available_u()}U free)   •   "
            f"Devices: {len(self.rack.units)}"
        )
        painter.drawText(
            QRectF(14 * scale, fy + 8 * scale, img_w - 28 * scale, 24 * scale),
            Qt.AlignmentFlag.AlignCenter,
            line1,
        )

        line2_font = QFont("Menlo", max(8, int(7.5 * scale)))
        painter.setFont(line2_font)
        painter.setPen(QColor("#38bdf8"))
        line2 = (
            f"Power: {self.rack.total_power_watts():,.0f} W  ({self.rack.total_btu_hr():,.0f} BTU/hr)   |   "
            f"Weight: {self.rack.total_weight_kg():.1f} kg ({self.rack.total_weight_lbs():.1f} lbs)"
        )
        painter.drawText(
            QRectF(14 * scale, fy + 34 * scale, img_w - 28 * scale, 22 * scale),
            Qt.AlignmentFlag.AlignCenter,
            line2,
        )
        painter.end()

        if prev_sel:
            self.rack_scene.select_unit(prev_sel)
        return image

    def export_png(self) -> None:
        default_name = f"{self.rack.name.replace(' ', '_').lower()}_diagram.png"
        path_str, _ = QFileDialog.getSaveFileName(
            self,
            "Export High-Resolution PNG",
            str((self._current_file.parent if self._current_file else Path.cwd()) / default_name),
            "PNG Image (*.png)",
        )
        if not path_str:
            return
        if not path_str.lower().endswith(".png"):
            path_str += ".png"

        img = self.render_rack_to_image(scale=2.0)
        if img.save(path_str, "PNG"):
            self.status_bar.showMessage(f"Exported PNG diagram to {Path(path_str).name}.", 3500)
        else:
            QMessageBox.critical(self, "Export Error", "Failed to write PNG file.")

    def export_pdf_to_path(self, path_str: str) -> bool:
        """Render a vector PDF engineering spec sheet with rack elevation and equipment schedule."""
        prev_sel = self.rack_scene.selected_instance_id()
        self.rack_scene.clearSelection()
        self.rack_scene.hide_ghost()

        writer = QPdfWriter(path_str)
        writer.setTitle(f"Rack Elevation Spec Sheet — {self.rack.name}")
        writer.setCreator("Interactive Network Rack Builder")
        writer.setPageLayout(
            QPageLayout(
                QPageSize(QPageSize.PageSizeId.Letter),
                QPageLayout.Orientation.Landscape,
                QMarginsF(12, 12, 12, 12),
                QPageLayout.Unit.Millimeter,
            )
        )
        writer.setResolution(150)

        painter = QPainter(writer)
        if not painter.isActive():
            if prev_sel:
                self.rack_scene.select_unit(prev_sel)
            return False

        painter.setRenderHints(
            QPainter.RenderHint.Antialiasing
            | QPainter.RenderHint.TextAntialiasing
            | QPainter.RenderHint.SmoothPixmapTransform
        )

        page_rect = QRectF(0, 0, writer.width(), writer.height())
        painter.fillRect(page_rect, QColor("#ffffff"))

        # Header banner
        header_h = 72.0
        painter.fillRect(QRectF(0, 0, page_rect.width(), header_h), QColor("#0f172a"))
        title_font = QFont("Inter", 14)
        title_font.setBold(True)
        painter.setFont(title_font)
        painter.setPen(QColor("#f8fafc"))
        painter.drawText(
            QRectF(20, 10, page_rect.width() - 40, 32),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            f"19-INCH NETWORK RACK SPECIFICATION SHEET  —  {self.rack.name}",
        )
        sub_font = QFont("Menlo", 9)
        painter.setFont(sub_font)
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(
            QRectF(20, 42, page_rect.width() - 40, 22),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            f"Height: {self.rack.total_u}U   •   Used: {self.rack.used_u()}U / {self.rack.total_u}U   •   "
            f"Power: {self.rack.total_power_watts():,.0f} W ({self.rack.total_btu_hr():,.0f} BTU/hr)   •   "
            f"Weight: {self.rack.total_weight_kg():.1f} kg ({self.rack.total_weight_lbs():.1f} lbs)",
        )

        # Left column: Rack Elevation Diagram
        content_top = header_h + 18.0
        content_h = page_rect.height() - content_top - 16.0
        diagram_col_w = page_rect.width() * 0.34
        src_rect = self.rack_scene.cabinet_rect().adjusted(-8, -8, 8, 8)
        scale = min(diagram_col_w / src_rect.width(), content_h / src_rect.height())
        draw_w = src_rect.width() * scale
        draw_h = src_rect.height() * scale
        diag_target = QRectF(16.0 + (diagram_col_w - draw_w) / 2.0, content_top, draw_w, draw_h)
        self.rack_scene.render(painter, diag_target, src_rect)

        # Right column: Equipment Schedule Table
        table_x = diagram_col_w + 36.0
        table_w = page_rect.width() - table_x - 16.0
        y = content_top

        sec_font = QFont("Inter", 11)
        sec_font.setBold(True)
        painter.setFont(sec_font)
        painter.setPen(QColor("#0f172a"))
        painter.drawText(QRectF(table_x, y, table_w, 24), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, "INSTALLED EQUIPMENT SCHEDULE")
        y += 30.0

        cols = [
            ("Slot", 0.10),
            ("Hostname", 0.18),
            ("Hardware Model", 0.30),
            ("IP Address", 0.16),
            ("Mount", 0.08),
            ("Power", 0.09),
            ("Weight", 0.09),
        ]

        row_h = 26.0
        hdr_font = QFont("Inter", 8)
        hdr_font.setBold(True)
        painter.setFont(hdr_font)
        painter.fillRect(QRectF(table_x, y, table_w, row_h), QColor("#1e293b"))
        painter.setPen(QColor("#f8fafc"))
        cx = table_x
        for label, frac in cols:
            cw = table_w * frac
            painter.drawText(QRectF(cx + 6, y, cw - 10, row_h), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, label)
            cx += cw
        y += row_h

        cell_font = QFont("Inter", 8)
        painter.setFont(cell_font)
        units = self.rack.sorted_units_top_to_bottom()
        for idx, unit in enumerate(units):
            if y + row_h > page_rect.height() - 20:
                break
            if idx % 2 == 1:
                painter.fillRect(QRectF(table_x, y, table_w, row_h), QColor("#f1f5f9"))
            painter.setPen(QPen(QColor("#cbd5e1"), 0.7))
            painter.drawLine(QRectF(table_x, y + row_h, table_w, 0).topLeft(), QRectF(table_x, y + row_h, table_w, 0).topRight())

            vals = [
                self.rack.display_u_range(unit),
                unit.hostname or "—",
                unit.name,
                unit.ip_address or "—",
                unit.mounting,
                f"{unit.power_watts:.0f} W",
                f"{unit.weight_kg:.1f} kg",
            ]
            painter.setPen(QColor("#0f172a"))
            cx = table_x
            for (_, frac), val in zip(cols, vals):
                cw = table_w * frac
                elided = painter.fontMetrics().elidedText(val, Qt.TextElideMode.ElideRight, int(cw - 10))
                painter.drawText(QRectF(cx + 6, y, cw - 10, row_h), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, elided)
                cx += cw
            y += row_h

        painter.end()

        if prev_sel:
            self.rack_scene.select_unit(prev_sel)
        return True

    def export_pdf(self) -> None:
        default_name = f"{self.rack.name.replace(' ', '_').lower()}_spec_sheet.pdf"
        path_str, _ = QFileDialog.getSaveFileName(
            self,
            "Export PDF Spec Sheet",
            str((self._current_file.parent if self._current_file else Path.cwd()) / default_name),
            "PDF Document (*.pdf)",
        )
        if not path_str:
            return
        if not path_str.lower().endswith(".pdf"):
            path_str += ".pdf"

        if self.export_pdf_to_path(path_str):
            self.status_bar.showMessage(f"Exported PDF spec sheet to {Path(path_str).name}.", 3500)
        else:
            QMessageBox.critical(self, "Export Error", "Failed to write PDF file.")

    def closeEvent(self, event) -> None:
        if self._confirm_discard_changes():
            event.accept()
        else:
            event.ignore()


def resource_path(name: str) -> Path:
    """Resolve a bundled resource both from source and from a PyInstaller build."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / name


def main() -> int:
    if sys.platform == "win32":
        # Give the app its own taskbar identity so Windows shows our icon, not python.exe's.
        try:
            import ctypes

            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("NetOpsTools.NetworkRackBuilder")
        except Exception:
            pass
    app = QApplication(sys.argv)
    app.setApplicationName("Interactive Network Rack Builder")
    app.setOrganizationName("NetOpsTools")
    icon_file = resource_path("socket.png")
    if icon_file.exists():
        app.setWindowIcon(QIcon(str(icon_file)))
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
