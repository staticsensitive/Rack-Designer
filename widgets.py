"""Left/right sidebar widgets, custom equipment modal, and QUndoCommand implementations."""

from __future__ import annotations

from typing import Any, Callable, Dict, Optional

from PySide6.QtCore import QByteArray, QMimeData, QPoint, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QDrag, QIcon, QPainter, QPixmap, QUndoCommand
from PySide6.QtWidgets import (
    QColorDialog,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QStackedWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from library import CATEGORIES, VISUAL_TYPES, EquipmentLibrary
from models import EquipmentTemplate, InstalledUnit, Rack
from rack_canvas import (
    MIME_EQUIPMENT_TEMPLATE,
    U_HEIGHT,
    UNIT_WIDTH,
    draw_hardware_unit,
    render_equipment_icon,
)


# ---------------------------------------------------------------------------
# Undo / Redo Commands
# ---------------------------------------------------------------------------


class AddUnitCommand(QUndoCommand):
    def __init__(
        self,
        rack: Rack,
        unit: InstalledUnit,
        on_change: Callable[[Optional[str]], None],
    ) -> None:
        super().__init__(f"Add {unit.display_title()} at U{unit.start_u}")
        self._rack = rack
        self._unit = unit.clone()
        self._on_change = on_change

    def redo(self) -> None:
        if self._rack.find_unit(self._unit.instance_id) is None:
            self._rack.add_unit(self._unit.clone())
        self._on_change(self._unit.instance_id)

    def undo(self) -> None:
        self._rack.remove_unit(self._unit.instance_id)
        self._on_change(None)


class RemoveUnitCommand(QUndoCommand):
    def __init__(
        self,
        rack: Rack,
        unit: InstalledUnit,
        on_change: Callable[[Optional[str]], None],
    ) -> None:
        super().__init__(f"Remove {unit.display_title()}")
        self._rack = rack
        self._unit = unit.clone()
        self._on_change = on_change

    def redo(self) -> None:
        self._rack.remove_unit(self._unit.instance_id)
        self._on_change(None)

    def undo(self) -> None:
        if self._rack.find_unit(self._unit.instance_id) is None:
            self._rack.add_unit(self._unit.clone())
        self._on_change(self._unit.instance_id)


class MoveUnitCommand(QUndoCommand):
    def __init__(
        self,
        rack: Rack,
        instance_id: str,
        old_u: int,
        new_u: int,
        on_change: Callable[[Optional[str]], None],
    ) -> None:
        unit = rack.find_unit(instance_id)
        label = unit.display_title() if unit else "Unit"
        super().__init__(f"Move {label} to U{new_u}")
        self._rack = rack
        self._instance_id = instance_id
        self._old_u = old_u
        self._new_u = new_u
        self._on_change = on_change

    def redo(self) -> None:
        self._rack.move_unit(self._instance_id, self._new_u)
        self._on_change(self._instance_id)

    def undo(self) -> None:
        self._rack.move_unit(self._instance_id, self._old_u)
        self._on_change(self._instance_id)


class UpdateUnitPropertiesCommand(QUndoCommand):
    def __init__(
        self,
        rack: Rack,
        instance_id: str,
        old_state: Dict[str, Any],
        new_state: Dict[str, Any],
        on_change: Callable[[Optional[str]], None],
    ) -> None:
        super().__init__(f"Edit {new_state.get('hostname') or old_state.get('name', 'Unit')}")
        self._rack = rack
        self._instance_id = instance_id
        self._old_state = dict(old_state)
        self._new_state = dict(new_state)
        self._on_change = on_change

    def _apply(self, state: Dict[str, Any]) -> None:
        unit = self._rack.find_unit(self._instance_id)
        if unit is None:
            return
        unit.hostname = state["hostname"]
        unit.ip_address = state["ip_address"]
        unit.notes = state["notes"]
        unit.mounting = state["mounting"]
        unit.power_watts = state["power_watts"]
        unit.weight_kg = state["weight_kg"]
        self._on_change(self._instance_id)

    def redo(self) -> None:
        self._apply(self._new_state)

    def undo(self) -> None:
        self._apply(self._old_state)


class ResizeRackCommand(QUndoCommand):
    def __init__(
        self,
        rack: Rack,
        old_total_u: int,
        new_total_u: int,
        on_change: Callable[[Optional[str]], None],
    ) -> None:
        super().__init__(f"Resize Rack to {new_total_u}U")
        self._rack = rack
        self._old_total_u = old_total_u
        self._new_total_u = new_total_u
        self._on_change = on_change

    def redo(self) -> None:
        self._rack.total_u = self._new_total_u
        self._on_change(None)

    def undo(self) -> None:
        self._rack.total_u = self._old_total_u
        self._on_change(None)


# ---------------------------------------------------------------------------
# Custom Equipment Modal with Live Hardware Preview
# ---------------------------------------------------------------------------


class HardwarePreviewWidget(QWidget):
    """Live procedural QPainter preview inside the Custom Equipment modal."""

    def __init__(self, template: EquipmentTemplate, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._template = template
        self.setMinimumHeight(110)
        self.setMaximumHeight(165)

    def set_template(self, template: EquipmentTemplate) -> None:
        self._template = template
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.fillRect(self.rect(), QColor("#0b0f16"))

        # Compute scaled faceplate rect preserving 19-inch aspect ratio
        pad = 12.0
        avail_w = self.width() - 2 * pad
        avail_h = self.height() - 2 * pad
        nat_w = UNIT_WIDTH
        nat_h = max(1, self._template.u_height) * U_HEIGHT
        scale = min(avail_w / nat_w, avail_h / nat_h)
        w = nat_w * scale
        h = nat_h * scale
        rect = QRectF((self.width() - w) / 2.0, (self.height() - h) / 2.0, w, h)

        draw_hardware_unit(painter, rect, self._template, selected=False, compact_icon=False)
        painter.end()


class CustomEquipmentDialog(QDialog):
    """Modal dialog for creating a custom network/server equipment template."""

    PRESET_COLORS = [
        "#263849",
        "#1c2a3a",
        "#35242b",
        "#2b313a",
        "#1f242c",
        "#1e3a3a",
        "#3b2f1e",
        "#2d2440",
    ]

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Add Custom Equipment")
        self.setMinimumWidth(480)
        self._selected_color = "#263849"

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # Live visual preview
        preview_group = QGroupBox("Live Hardware Preview")
        preview_layout = QVBoxLayout(preview_group)
        self._preview = HardwarePreviewWidget(self._build_temp_template())
        preview_layout.addWidget(self._preview)
        layout.addWidget(preview_group)

        # Form fields
        form = QFormLayout()
        form.setSpacing(8)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("e.g., 16-Port Fiber Patch Panel or Custom Audio DSP")
        form.addRow("Equipment Name:", self.name_edit)

        self.category_combo = QComboBox()
        self.category_combo.setEditable(True)
        self.category_combo.addItems([*CATEGORIES, "Custom"])
        form.addRow("Category:", self.category_combo)

        self.visual_combo = QComboBox()
        for key, label in VISUAL_TYPES:
            self.visual_combo.addItem(label, key)
        form.addRow("Visual Style:", self.visual_combo)

        self.u_height_spin = QSpinBox()
        self.u_height_spin.setRange(1, 8)
        self.u_height_spin.setValue(1)
        self.u_height_spin.setSuffix(" U")
        form.addRow("Rack Height:", self.u_height_spin)

        self.power_spin = QDoubleSpinBox()
        self.power_spin.setRange(0.0, 5000.0)
        self.power_spin.setValue(45.0)
        self.power_spin.setDecimals(1)
        self.power_spin.setSuffix(" W")
        form.addRow("Power Draw:", self.power_spin)

        self.weight_spin = QDoubleSpinBox()
        self.weight_spin.setRange(0.0, 200.0)
        self.weight_spin.setValue(4.0)
        self.weight_spin.setDecimals(1)
        self.weight_spin.setSuffix(" kg")
        form.addRow("Weight:", self.weight_spin)

        self.depth_spin = QSpinBox()
        self.depth_spin.setRange(15, 1200)
        self.depth_spin.setValue(350)
        self.depth_spin.setSuffix(" mm")
        form.addRow("Chassis Depth:", self.depth_spin)

        self.ports_spin = QSpinBox()
        self.ports_spin.setRange(0, 96)
        self.ports_spin.setValue(24)
        form.addRow("Port / Bay Count:", self.ports_spin)

        # Color picker + swatches
        color_row = QHBoxLayout()
        self.color_btn = QPushButton(self._selected_color)
        self.color_btn.setFixedWidth(96)
        self.color_btn.clicked.connect(self._pick_color)
        color_row.addWidget(self.color_btn)
        for hex_col in self.PRESET_COLORS:
            sw = QPushButton()
            sw.setFixedSize(22, 22)
            sw.setStyleSheet(f"background-color: {hex_col}; border: 1px solid #64748b; border-radius: 4px;")
            sw.clicked.connect(lambda checked=False, c=hex_col: self._set_color(c))
            color_row.addWidget(sw)
        color_row.addStretch()
        form.addRow("Chassis Color:", color_row)

        self.desc_edit = QLineEdit()
        self.desc_edit.setPlaceholderText("Optional hardware notes or specs")
        form.addRow("Description:", self.desc_edit)

        layout.addLayout(form)

        # Buttons
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        # Live preview wiring
        self.visual_combo.currentIndexChanged.connect(self._refresh_preview)
        self.u_height_spin.valueChanged.connect(self._refresh_preview)
        self.ports_spin.valueChanged.connect(self._refresh_preview)
        self._update_color_button()
        self._refresh_preview()

    def _build_temp_template(self) -> EquipmentTemplate:
        vtype = self.visual_combo.currentData() if hasattr(self, "visual_combo") else "switch_rj45"
        u_h = self.u_height_spin.value() if hasattr(self, "u_height_spin") else 1
        ports = self.ports_spin.value() if hasattr(self, "ports_spin") else 24
        return EquipmentTemplate(
            template_id="preview",
            name="Preview",
            category="Custom",
            u_height=u_h,
            power_watts=45.0,
            weight_kg=4.0,
            port_count=ports,
            color=self._selected_color,
            visual_type=vtype or "generic",
        )

    def _refresh_preview(self) -> None:
        self._preview.set_template(self._build_temp_template())

    def _update_color_button(self) -> None:
        self.color_btn.setText(self._selected_color)
        self.color_btn.setStyleSheet(
            f"background-color: {self._selected_color}; color: #f8fafc; "
            f"border: 1px solid #64748b; border-radius: 4px; padding: 4px 8px;"
        )

    def _set_color(self, hex_color: str) -> None:
        self._selected_color = hex_color
        self._update_color_button()
        self._refresh_preview()

    def _pick_color(self) -> None:
        chosen = QColorDialog.getColor(QColor(self._selected_color), self, "Select Chassis Color")
        if chosen.isValid():
            self._set_color(chosen.name())

    def _on_accept(self) -> None:
        if not self.name_edit.text().strip():
            QMessageBox.warning(self, "Missing Name", "Please enter a name for the custom equipment.")
            self.name_edit.setFocus()
            return
        self.accept()

    def equipment_params(self) -> Dict[str, Any]:
        return {
            "name": self.name_edit.text().strip(),
            "category": self.category_combo.currentText().strip() or "Custom",
            "u_height": self.u_height_spin.value(),
            "power_watts": self.power_spin.value(),
            "weight_kg": self.weight_spin.value(),
            "depth_mm": self.depth_spin.value(),
            "port_count": self.ports_spin.value(),
            "color": self._selected_color,
            "visual_type": self.visual_combo.currentData() or "generic",
            "description": self.desc_edit.text().strip(),
        }


# ---------------------------------------------------------------------------
# Left Sidebar: Categorized Searchable Draggable Equipment Library
# ---------------------------------------------------------------------------


class DraggableEquipmentTree(QTreeWidget):
    """QTreeWidget initiating drag-and-drop with hardware preview pixmaps."""

    quick_add_requested = Signal(str)  # template_id

    def __init__(self, library: EquipmentLibrary, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._library = library
        self.setHeaderHidden(True)
        self.setIndentation(14)
        self.setIconSize(QSize(56, 24))
        self.setDragEnabled(True)
        self.setDragDropMode(QTreeWidget.DragDropMode.DragOnly)
        self.setAnimated(True)
        self.setUniformRowHeights(False)
        self.itemDoubleClicked.connect(self._on_double_click)

    def _on_double_click(self, item: QTreeWidgetItem, column: int) -> None:
        tid = item.data(0, Qt.ItemDataRole.UserRole)
        if tid:
            self.quick_add_requested.emit(tid)

    def startDrag(self, supportedActions) -> None:
        item = self.currentItem()
        if item is None:
            return
        tid = item.data(0, Qt.ItemDataRole.UserRole)
        if not tid:
            return
        tmpl = self._library.get(tid)
        if tmpl is None:
            return

        mime = QMimeData()
        mime.setData(MIME_EQUIPMENT_TEMPLATE, QByteArray(tid.encode("utf-8")))

        # Render crisp translucent drag preview of hardware faceplate
        scale = 0.55
        pw = int(UNIT_WIDTH * scale)
        ph = int(tmpl.u_height * U_HEIGHT * scale)
        pixmap = QPixmap(pw, ph)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setOpacity(0.88)
        draw_hardware_unit(painter, QRectF(0, 0, pw, ph), tmpl, selected=True, compact_icon=False)
        painter.end()

        drag = QDrag(self)
        drag.setMimeData(mime)
        drag.setPixmap(pixmap)
        drag.setHotSpot(QPoint(pw // 2, ph // 2))
        drag.exec(Qt.DropAction.CopyAction)


class EquipmentLibraryWidget(QWidget):
    """Left sidebar containing search bar, categorized equipment tree, and Add Custom modal trigger."""

    custom_template_added = Signal(object)  # EquipmentTemplate
    quick_add_requested = Signal(str)  # template_id

    def __init__(self, library: EquipmentLibrary, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._library = library
        self.setMinimumWidth(265)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        title = QLabel("EQUIPMENT LIBRARY")
        title.setObjectName("SidebarSectionTitle")
        layout.addWidget(title)

        hint = QLabel("Drag onto rack or double-click to auto-place")
        hint.setObjectName("MutedHint")
        layout.addWidget(hint)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Filter equipment (e.g., PoE, 2U, UPS)...")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self.populate)
        layout.addWidget(self.search_input)

        self.tree = DraggableEquipmentTree(library)
        self.tree.quick_add_requested.connect(self.quick_add_requested.emit)
        layout.addWidget(self.tree, 1)

        self.add_custom_btn = QPushButton("+ Add Custom Equipment...")
        self.add_custom_btn.setObjectName("PrimaryButton")
        self.add_custom_btn.clicked.connect(self._open_custom_dialog)
        layout.addWidget(self.add_custom_btn)

        self.populate()

    def populate(self) -> None:
        self.tree.clear()
        grouped = self._library.grouped_templates(self.search_input.text())
        for category, templates in grouped.items():
            cat_item = QTreeWidgetItem([f"{category}  ({len(templates)})"])
            cat_item.setFlags(Qt.ItemFlag.ItemIsEnabled)
            font = cat_item.font(0)
            font.setBold(True)
            cat_item.setFont(0, font)
            self.tree.addTopLevelItem(cat_item)

            for tmpl in templates:
                spec_line = f"{tmpl.u_height}U  •  {tmpl.power_watts:.0f}W  •  {tmpl.weight_kg:.1f}kg"
                child = QTreeWidgetItem([f"{tmpl.name}\n{spec_line}"])
                child.setData(0, Qt.ItemDataRole.UserRole, tmpl.template_id)
                child.setFlags(
                    Qt.ItemFlag.ItemIsEnabled
                    | Qt.ItemFlag.ItemIsSelectable
                    | Qt.ItemFlag.ItemIsDragEnabled
                )
                child.setIcon(0, QIcon(render_equipment_icon(tmpl, 56, 24)))
                child.setSizeHint(0, QSize(220, 38))
                tooltip = (
                    f"<b>{tmpl.name}</b><br>"
                    f"Height: {tmpl.u_height}U | Power: {tmpl.power_watts:.0f} W | "
                    f"Weight: {tmpl.weight_kg:.1f} kg | Depth: {tmpl.depth_mm} mm"
                )
                if tmpl.description:
                    tooltip += f"<br><i>{tmpl.description}</i>"
                child.setToolTip(0, tooltip)
                cat_item.addChild(child)

            cat_item.setExpanded(True)

    def _open_custom_dialog(self) -> None:
        dlg = CustomEquipmentDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            params = dlg.equipment_params()
            tmpl = self._library.add_custom(**params)
            self.populate()
            self.custom_template_added.emit(tmpl)


# ---------------------------------------------------------------------------
# Right Sidebar: Properties Inspector + Live Rack Telemetry / Summary
# ---------------------------------------------------------------------------


class PropertiesAndMetricsSidebar(QWidget):
    """Right sidebar combining the Unit Inspector and Live Rack Telemetry."""

    unit_properties_changed = Signal(str, dict)  # instance_id, new_state
    unit_delete_clicked = Signal(str)  # instance_id
    rack_name_changed = Signal(str)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setMinimumWidth(335)
        self._current_unit_id: Optional[str] = None
        self._loading = False

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        outer.addWidget(scroll)

        container = QWidget()
        container.setObjectName("SidebarContainer")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(12)
        scroll.setWidget(container)

        # ---- Section 1: Unit Inspector ----
        inspector_group = QGroupBox("UNIT INSPECTOR")
        insp_v = QVBoxLayout(inspector_group)
        insp_v.setSpacing(8)

        self.inspector_stack = QStackedWidget()
        insp_v.addWidget(self.inspector_stack)

        # Page 0: Empty state
        empty_page = QWidget()
        ep_l = QVBoxLayout(empty_page)
        ep_l.setContentsMargins(6, 18, 6, 18)
        empty_lbl = QLabel(
            "No unit selected.\n\n"
            "Click any installed device on the rack to inspect or edit its hostname, "
            "IP address, mounting orientation, and notes."
        )
        empty_lbl.setWordWrap(True)
        empty_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_lbl.setObjectName("MutedHint")
        ep_l.addWidget(empty_lbl)
        self.inspector_stack.addWidget(empty_page)

        # Page 1: Unit Editor
        edit_page = QWidget()
        edit_l = QVBoxLayout(edit_page)
        edit_l.setContentsMargins(0, 0, 0, 0)
        edit_l.setSpacing(8)

        self.unit_model_label = QLabel()
        self.unit_model_label.setObjectName("InspectorTitle")
        self.unit_model_label.setWordWrap(True)
        edit_l.addWidget(self.unit_model_label)

        self.unit_meta_label = QLabel()
        self.unit_meta_label.setObjectName("MutedHint")
        self.unit_meta_label.setWordWrap(True)
        edit_l.addWidget(self.unit_meta_label)

        form = QFormLayout()
        form.setSpacing(7)

        self.hostname_edit = QLineEdit()
        self.hostname_edit.setPlaceholderText("e.g., SW-CORE-01")
        form.addRow("Hostname:", self.hostname_edit)

        self.ip_edit = QLineEdit()
        self.ip_edit.setPlaceholderText("e.g., 10.10.0.1")
        form.addRow("IP Address:", self.ip_edit)

        self.mounting_combo = QComboBox()
        self.mounting_combo.addItems(["Front", "Rear", "Both"])
        form.addRow("Mounting:", self.mounting_combo)

        self.unit_power_spin = QDoubleSpinBox()
        self.unit_power_spin.setRange(0.0, 10000.0)
        self.unit_power_spin.setDecimals(1)
        self.unit_power_spin.setSuffix(" W")
        form.addRow("Power Draw:", self.unit_power_spin)

        self.unit_weight_spin = QDoubleSpinBox()
        self.unit_weight_spin.setRange(0.0, 500.0)
        self.unit_weight_spin.setDecimals(1)
        self.unit_weight_spin.setSuffix(" kg")
        form.addRow("Weight:", self.unit_weight_spin)

        edit_l.addLayout(form)

        notes_lbl = QLabel("Notes:")
        edit_l.addWidget(notes_lbl)
        self.notes_edit = QPlainTextEdit()
        self.notes_edit.setPlaceholderText("VLANs, uplink ports, circuit ID, serial number...")
        self.notes_edit.setFixedHeight(74)
        edit_l.addWidget(self.notes_edit)

        btn_row = QHBoxLayout()
        self.apply_btn = QPushButton("Apply Changes")
        self.apply_btn.setObjectName("PrimaryButton")
        self.apply_btn.clicked.connect(self._emit_property_changes)

        self.delete_btn = QPushButton("Delete Unit")
        self.delete_btn.setObjectName("DangerButton")
        self.delete_btn.setToolTip("Remove selected unit (Delete / Backspace)")
        self.delete_btn.clicked.connect(self._on_delete_clicked)

        btn_row.addWidget(self.apply_btn, 1)
        btn_row.addWidget(self.delete_btn)
        edit_l.addLayout(btn_row)

        self.inspector_stack.addWidget(edit_page)
        layout.addWidget(inspector_group)

        # Auto-commit convenient edits
        self.hostname_edit.editingFinished.connect(self._emit_property_changes)
        self.ip_edit.editingFinished.connect(self._emit_property_changes)
        self.mounting_combo.currentIndexChanged.connect(self._emit_property_changes)
        self.unit_power_spin.editingFinished.connect(self._emit_property_changes)
        self.unit_weight_spin.editingFinished.connect(self._emit_property_changes)

        # ---- Section 2: Live Rack Telemetry & Summary ----
        metrics_group = QGroupBox("RACK TELEMETRY && SUMMARY")
        met_l = QVBoxLayout(metrics_group)
        met_l.setSpacing(10)

        name_form = QFormLayout()
        self.rack_name_edit = QLineEdit()
        self.rack_name_edit.editingFinished.connect(
            lambda: self.rack_name_changed.emit(self.rack_name_edit.text().strip() or "Network Rack")
        )
        name_form.addRow("Rack Name:", self.rack_name_edit)
        met_l.addLayout(name_form)

        # Space Utilization Bar
        space_header = QHBoxLayout()
        space_title = QLabel("Rack Space")
        space_title.setObjectName("MetricLabel")
        self.space_value_lbl = QLabel("0 / 42 U")
        self.space_value_lbl.setObjectName("MetricValueSmall")
        space_header.addWidget(space_title)
        space_header.addStretch()
        space_header.addWidget(self.space_value_lbl)
        met_l.addLayout(space_header)

        self.space_progress = QProgressBar()
        self.space_progress.setRange(0, 100)
        self.space_progress.setTextVisible(True)
        self.space_progress.setFixedHeight(18)
        met_l.addWidget(self.space_progress)

        self.avail_u_lbl = QLabel("Available: 42U")
        self.avail_u_lbl.setObjectName("MutedHint")
        met_l.addWidget(self.avail_u_lbl)

        # Metric KPI Cards Grid
        kpi_grid = QGridLayout()
        kpi_grid.setSpacing(8)

        self.power_val_lbl, self.power_sub_lbl = self._create_kpi_card(
            kpi_grid, 0, 0, "TOTAL POWER", "0 W", "0.0 A @ 120V"
        )
        self.btu_val_lbl, self.btu_sub_lbl = self._create_kpi_card(
            kpi_grid, 0, 1, "THERMAL LOAD", "0 BTU/hr", "0.00 kW heat"
        )
        self.weight_val_lbl, self.weight_sub_lbl = self._create_kpi_card(
            kpi_grid, 1, 0, "TOTAL WEIGHT", "0.0 kg", "0.0 lbs"
        )
        self.count_val_lbl, self.count_sub_lbl = self._create_kpi_card(
            kpi_grid, 1, 1, "DEVICES", "0", "0 total ports"
        )
        met_l.addLayout(kpi_grid)

        layout.addWidget(metrics_group)
        layout.addStretch(1)

    def _create_kpi_card(
        self,
        grid: QGridLayout,
        row: int,
        col: int,
        title: str,
        value: str,
        subtitle: str,
    ):
        card = QFrame()
        card.setObjectName("MetricCard")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(8, 7, 8, 7)
        cl.setSpacing(2)

        t_lbl = QLabel(title)
        t_lbl.setObjectName("MetricCardTitle")
        v_lbl = QLabel(value)
        v_lbl.setObjectName("MetricCardValue")
        s_lbl = QLabel(subtitle)
        s_lbl.setObjectName("MutedHint")
        s_lbl.setWordWrap(True)

        cl.addWidget(t_lbl)
        cl.addWidget(v_lbl)
        cl.addWidget(s_lbl)
        grid.addWidget(card, row, col)
        return v_lbl, s_lbl

    def inspect_unit(self, unit: Optional[InstalledUnit], rack: Rack) -> None:
        self._loading = True
        try:
            if unit is None:
                self._current_unit_id = None
                self.inspector_stack.setCurrentIndex(0)
                return

            self._current_unit_id = unit.instance_id
            self.inspector_stack.setCurrentIndex(1)

            u_range = rack.display_u_range(unit)
            self.unit_model_label.setText(unit.name)
            self.unit_meta_label.setText(
                f"{unit.category}  •  Slot {u_range} ({unit.u_height}U)  •  Depth {unit.depth_mm}mm"
            )
            self.hostname_edit.setText(unit.hostname)
            self.ip_edit.setText(unit.ip_address)
            idx = self.mounting_combo.findText(unit.mounting)
            self.mounting_combo.setCurrentIndex(idx if idx >= 0 else 0)
            self.unit_power_spin.setValue(unit.power_watts)
            self.unit_weight_spin.setValue(unit.weight_kg)
            self.notes_edit.setPlainText(unit.notes)
        finally:
            self._loading = False

    def _emit_property_changes(self) -> None:
        if self._loading or not self._current_unit_id:
            return
        state = {
            "hostname": self.hostname_edit.text().strip(),
            "ip_address": self.ip_edit.text().strip(),
            "mounting": self.mounting_combo.currentText(),
            "power_watts": float(self.unit_power_spin.value()),
            "weight_kg": float(self.unit_weight_spin.value()),
            "notes": self.notes_edit.toPlainText().strip(),
        }
        self.unit_properties_changed.emit(self._current_unit_id, state)

    def _on_delete_clicked(self) -> None:
        if self._current_unit_id:
            self.unit_delete_clicked.emit(self._current_unit_id)

    def update_metrics(self, rack: Rack) -> None:
        if not self.rack_name_edit.hasFocus():
            self.rack_name_edit.setText(rack.name)

        used = rack.used_u()
        total = rack.total_u
        avail = rack.available_u()
        pct = int(round((used / total) * 100)) if total > 0 else 0

        self.space_value_lbl.setText(f"{used} / {total} U")
        self.space_progress.setValue(pct)
        self.space_progress.setFormat(f"{pct}% Used")
        self.avail_u_lbl.setText(f"Available Capacity: {avail} U free")

        # Dynamic progress bar color based on utilization
        if pct >= 90:
            bar_color = "#ef4444"
        elif pct >= 75:
            bar_color = "#f59e0b"
        else:
            bar_color = "#0ea5e9"
        self.space_progress.setStyleSheet(
            f"QProgressBar::chunk {{ background-color: {bar_color}; border-radius: 4px; }}"
        )

        watts = rack.total_power_watts()
        btu = rack.total_btu_hr()
        amps_120 = watts / 120.0
        amps_240 = watts / 240.0
        kg = rack.total_weight_kg()
        lbs = rack.total_weight_lbs()
        total_ports = sum(u.port_count for u in rack.units)

        self.power_val_lbl.setText(f"{watts:,.0f} W")
        self.power_sub_lbl.setText(f"{amps_120:.1f}A @120V\n{amps_240:.1f}A @240V")

        self.btu_val_lbl.setText(f"{btu:,.0f} BTU/h")
        self.btu_sub_lbl.setText(f"{watts / 1000.0:.2f} kW thermal")

        self.weight_val_lbl.setText(f"{kg:.1f} kg")
        self.weight_sub_lbl.setText(f"{lbs:.1f} lbs")

        self.count_val_lbl.setText(str(len(rack.units)))
        self.count_sub_lbl.setText(f"{total_ports} ports/bays")
