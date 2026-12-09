"""Interactive 19-inch rack QGraphicsScene/QGraphicsView and procedural QPainter hardware renderer."""

from __future__ import annotations

from typing import Dict, Optional, Union

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QDragEnterEvent,
    QDragLeaveEvent,
    QDragMoveEvent,
    QDropEvent,
    QFont,
    QKeyEvent,
    QLinearGradient,
    QPainter,
    QPen,
    QPixmap,
    QPolygonF,
    QWheelEvent,
)
from PySide6.QtWidgets import (
    QGraphicsItem,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsSceneContextMenuEvent,
    QGraphicsSceneMouseEvent,
    QGraphicsView,
    QMenu,
)

from models import EquipmentTemplate, InstalledUnit, Rack


MIME_EQUIPMENT_TEMPLATE = "application/x-rack-equipment-template"

# Geometry constants (pixels)
U_HEIGHT = 40.0
EAR_WIDTH = 20.0
INNER_WIDTH = 420.0
UNIT_WIDTH = EAR_WIDTH + INNER_WIDTH + EAR_WIDTH  # 460 px
LABEL_STRIP_WIDTH = 30.0
FRAME_BORDER = 12.0
HEADER_HEIGHT = 38.0
FOOTER_HEIGHT = 24.0
SCENE_MARGIN = 36.0

RACK_LEFT_X = SCENE_MARGIN + FRAME_BORDER + LABEL_STRIP_WIDTH
RACK_TOP_Y = SCENE_MARGIN + HEADER_HEIGHT


def _blend(c1: QColor, c2: QColor, factor: float) -> QColor:
    f = max(0.0, min(1.0, factor))
    return QColor(
        int(c1.red() * (1 - f) + c2.red() * f),
        int(c1.green() * (1 - f) + c2.green() * f),
        int(c1.blue() * (1 - f) + c2.blue() * f),
        int(c1.alpha() * (1 - f) + c2.alpha() * f),
    )


def draw_hardware_unit(
    painter: QPainter,
    rect: QRectF,
    item: Union[InstalledUnit, EquipmentTemplate],
    selected: bool = False,
    compact_icon: bool = False,
) -> None:
    """Procedurally render detailed 19-inch rack hardware using QPainter."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    base_color = QColor(item.color)
    if not base_color.isValid():
        base_color = QColor("#263238")

    # 1.5U chassis (e.g. Dahua 1.5U NVR) occupies 2U of rack space with 0.5U clearance above
    chassis_rect = rect
    if item.visual_type == "dahua_nvr_1_5u" and not compact_icon and item.u_height >= 2:
        gap_h = rect.height() * 0.25
        chassis_rect = QRectF(rect.left(), rect.top() + gap_h, rect.width(), rect.height() - gap_h)

    ear_w = max(5.0, chassis_rect.width() * (EAR_WIDTH / UNIT_WIDTH)) if compact_icon else EAR_WIDTH
    body_rect = QRectF(
        chassis_rect.left() + ear_w,
        chassis_rect.top() + 1.0,
        chassis_rect.width() - 2 * ear_w,
        chassis_rect.height() - 2.0,
    )
    left_ear = QRectF(chassis_rect.left() + 0.5, chassis_rect.top() + 1.5, ear_w - 0.5, chassis_rect.height() - 3.0)
    right_ear = QRectF(chassis_rect.right() - ear_w, chassis_rect.top() + 1.5, ear_w - 0.5, chassis_rect.height() - 3.0)

    # 1. Mounting ears (brushed steel/dark anodized)
    ear_grad = QLinearGradient(left_ear.topLeft(), left_ear.bottomLeft())
    ear_grad.setColorAt(0.0, base_color.lighter(120))
    ear_grad.setColorAt(0.5, base_color.darker(105))
    ear_grad.setColorAt(1.0, base_color.darker(135))
    painter.setPen(QPen(QColor("#11161d"), 1.0))
    painter.setBrush(ear_grad)
    painter.drawRoundedRect(left_ear, 2.0, 2.0)
    painter.drawRoundedRect(right_ear, 2.0, 2.0)

    # Mounting screws on ears
    if not compact_icon:
        u_slots = max(1, item.u_height)
        screw_positions = [0.24, 0.76] if u_slots == 1 else [0.12, 0.88]
        for ear_r in (left_ear, right_ear):
            cx = ear_r.center().x()
            for frac in screw_positions:
                cy = ear_r.top() + ear_r.height() * frac
                # Slot cutout
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor("#0a0e13"))
                painter.drawRoundedRect(QRectF(cx - 5.0, cy - 2.5, 10.0, 5.0), 2.0, 2.0)
                # Screw head
                painter.setBrush(QColor("#94a3b8"))
                painter.setPen(QPen(QColor("#334155"), 0.8))
                painter.drawEllipse(QPointF(cx, cy), 3.1, 3.1)
                painter.setPen(QPen(QColor("#1e293b"), 0.9))
                painter.drawLine(QPointF(cx - 1.6, cy), QPointF(cx + 1.6, cy))
                painter.drawLine(QPointF(cx, cy - 1.6), QPointF(cx, cy + 1.6))

    # 2. Main chassis faceplate gradient
    body_grad = QLinearGradient(body_rect.topLeft(), body_rect.bottomLeft())
    body_grad.setColorAt(0.0, base_color.lighter(128))
    body_grad.setColorAt(0.14, base_color.lighter(108))
    body_grad.setColorAt(0.86, base_color.darker(108))
    body_grad.setColorAt(1.0, base_color.darker(145))

    painter.setPen(QPen(QColor("#0d1117"), 1.1))
    painter.setBrush(body_grad)
    painter.drawRoundedRect(body_rect, 2.0, 2.0)

    # Subtle top specular highlight
    painter.setPen(QPen(QColor(255, 255, 255, 38), 1.0))
    painter.drawLine(
        QPointF(body_rect.left() + 2, body_rect.top() + 1),
        QPointF(body_rect.right() - 2, body_rect.top() + 1),
    )

    # 3. Equipment-type procedural details
    vtype = item.visual_type
    inner = body_rect.adjusted(6.0, 4.0, -6.0, -4.0) if not compact_icon else body_rect.adjusted(2.5, 2.0, -2.5, -2.0)

    if vtype in ("switch_rj45", "switch_poe"):
        _draw_switch_rj45(painter, inner, item, is_poe=(vtype == "switch_poe"), compact=compact_icon)
    elif vtype == "switch_sfp":
        _draw_switch_sfp(painter, inner, item, compact=compact_icon)
    elif vtype.startswith("mikrotik_"):
        _draw_mikrotik_unit(painter, inner, vtype, compact=compact_icon)
    elif vtype == "unifi_usw16poe":
        _draw_unifi_usw16poe(painter, inner, compact=compact_icon)
    elif vtype == "unifi_udm_pro":
        _draw_unifi_udm_pro(painter, inner, compact=compact_icon)
    elif vtype in ("fortinet_100f", "fortinet_600f"):
        _draw_fortinet_unit(painter, inner, is_600f=(vtype == "fortinet_600f"), compact=compact_icon)
    elif vtype == "netgate_8300":
        _draw_netgate_8300(painter, inner, compact=compact_icon)
    elif vtype == "grandstream_ucm6300":
        _draw_grandstream_ucm6300(painter, inner, compact=compact_icon)
    elif vtype == "router":
        _draw_router(painter, inner, compact=compact_icon)
    elif vtype == "firewall":
        _draw_firewall(painter, inner, compact=compact_icon)
    elif vtype in ("patch_rj45", "patch_keystone"):
        _draw_patch_panel(painter, inner, item, compact=compact_icon)
    elif vtype in ("odf_lc_duplex", "odf_lc_simplex"):
        _draw_fiber_odf(painter, inner, item, duplex=(vtype == "odf_lc_duplex"), compact=compact_icon)
    elif vtype == "cable_manager":
        _draw_cable_manager(painter, inner, compact=compact_icon)
    elif vtype in ("server_1u", "server_2u"):
        _draw_server(painter, inner, u_height=item.u_height, compact=compact_icon)
    elif vtype in ("dell_r360", "dell_r760"):
        _draw_dell_server(painter, inner, is_r760=(vtype == "dell_r760"), compact=compact_icon)
    elif vtype in ("hpe_dl380", "hpe_dl20"):
        _draw_hpe_server(painter, inner, is_dl380=(vtype == "hpe_dl380"), compact=compact_icon)
    elif vtype == "synology_16bay":
        _draw_synology_16bay(painter, inner, compact=compact_icon)
    elif vtype in ("dahua_nvr_2u", "dahua_nvr_1_5u"):
        _draw_dahua_nvr(painter, inner, is_2u=(vtype == "dahua_nvr_2u"), compact=compact_icon)
    elif vtype == "storage_4u":
        _draw_storage_array(painter, inner, u_height=item.u_height, compact=compact_icon)
    elif vtype == "pdu":
        _draw_pdu(painter, inner, compact=compact_icon)
    elif vtype == "ups":
        _draw_ups(painter, inner, compact=compact_icon)
    elif vtype == "shelf":
        _draw_shelf(painter, inner, compact=compact_icon)
    elif vtype == "blanking":
        _draw_blanking(painter, inner, compact=compact_icon)
    else:
        _draw_generic(painter, inner, compact=compact_icon)

    # 4. Rear-mount visual indicator & Hostname/IP overlay badge (canvas only)
    if not compact_icon and isinstance(item, InstalledUnit):
        if item.mounting == "Rear":
            painter.save()
            hatch_pen = QPen(QColor(245, 158, 11, 55), 1.0)
            painter.setPen(hatch_pen)
            painter.setBrush(QBrush(QColor(245, 158, 11, 20), Qt.BrushStyle.BDiagPattern))
            painter.drawRoundedRect(body_rect.adjusted(1, 1, -1, -1), 2.0, 2.0)
            painter.restore()

        _draw_unit_overlay_badges(painter, body_rect, item)

    # 5. Selection glow border
    if selected and not compact_icon:
        painter.setPen(QPen(QColor("#38bdf8"), 2.4))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(rect.adjusted(1.0, 1.0, -1.0, -1.0), 3.0, 3.0)

    painter.restore()


def _draw_led(painter: QPainter, x: float, y: float, r: float, color: QColor) -> None:
    painter.setPen(Qt.PenStyle.NoPen)
    glow = QColor(color)
    glow.setAlpha(70)
    painter.setBrush(glow)
    painter.drawEllipse(QPointF(x, y), r * 1.8, r * 1.8)
    painter.setBrush(color)
    painter.drawEllipse(QPointF(x, y), r, r)


def _draw_rj45_port(painter: QPainter, rect: QRectF, active: bool = True, poe: bool = False) -> None:
    painter.setPen(QPen(QColor("#475569"), 0.6))
    painter.setBrush(QColor("#0b0f14"))
    painter.drawRect(rect)
    # Recessed notch at top/bottom
    notch_w = rect.width() * 0.45
    painter.setBrush(QColor("#1e293b"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRect(QRectF(rect.center().x() - notch_w / 2, rect.top() + 0.5, notch_w, rect.height() * 0.25))
    # Tiny gold pins hint
    painter.setPen(QPen(QColor("#ca8a04"), 0.5))
    y_pin = rect.bottom() - 1.5
    painter.drawLine(QPointF(rect.left() + 1.8, y_pin), QPointF(rect.right() - 1.8, y_pin))
    # Tiny link LEDs
    if active and rect.width() >= 7.0:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#22c55e"))
        painter.drawRect(QRectF(rect.left() + 0.8, rect.top() - 2.0, 2.0, 1.5))
        if poe:
            painter.setBrush(QColor("#f59e0b"))
            painter.drawRect(QRectF(rect.right() - 2.8, rect.top() - 2.0, 2.0, 1.5))


def _draw_sfp_cage(painter: QPainter, rect: QRectF, plugged: bool = True) -> None:
    painter.setPen(QPen(QColor("#94a3b8"), 0.8))
    painter.setBrush(QColor("#141a22"))
    painter.drawRect(rect)
    if plugged:
        # Blue/cyan transceiver pull bail
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#0284c7"))
        painter.drawRect(QRectF(rect.left() + 1.5, rect.bottom() - 2.6, rect.width() - 3.0, 1.6))
        painter.setBrush(QColor("#0f172a"))
        painter.drawRect(QRectF(rect.left() + 2.0, rect.top() + 1.8, rect.width() - 4.0, rect.height() * 0.42))


def _draw_switch_rj45(
    painter: QPainter,
    inner: QRectF,
    item: Union[InstalledUnit, EquipmentTemplate],
    is_poe: bool,
    compact: bool,
) -> None:
    # Left status cluster
    led_x = inner.left() + (4 if compact else 8)
    _draw_led(painter, led_x, inner.top() + inner.height() * 0.28, 1.5 if compact else 2.2, QColor("#22c55e"))
    _draw_led(painter, led_x, inner.top() + inner.height() * 0.56, 1.5 if compact else 2.2, QColor("#38bdf8"))
    if is_poe:
        _draw_led(painter, led_x, inner.top() + inner.height() * 0.82, 1.5 if compact else 2.2, QColor("#f59e0b"))

    if compact:
        # Simplified port block bar
        px = inner.left() + 11
        pw = inner.width() - 24
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#0f172a"))
        painter.drawRect(QRectF(px, inner.top() + 1, pw, inner.height() - 2))
        cols = 12
        cw = (pw - 2) / cols
        for c in range(cols):
            painter.setBrush(QColor("#334155") if c % 2 == 0 else QColor("#1e293b"))
            painter.drawRect(QRectF(px + 1 + c * cw, inner.top() + 2, cw - 1, inner.height() - 4))
        # SFP uplinks
        painter.setBrush(QColor("#0284c7"))
        painter.drawRect(QRectF(inner.right() - 9, inner.top() + 2, 7, inner.height() - 4))
        return

    # Console port
    con_rect = QRectF(inner.left() + 18, inner.center().y() - 5, 11, 10)
    painter.setPen(QPen(QColor("#38bdf8"), 0.9))
    painter.setBrush(QColor("#0c1926"))
    painter.drawRect(con_rect)

    # RJ45 port banks (24 or 48 ports in 2 rows)
    total_ports = max(8, min(48, item.port_count or 24))
    ports_per_row = 24 if total_ports > 24 else 12
    bank_start_x = inner.left() + 42
    sfp_area_w = 64
    avail_w = inner.right() - sfp_area_w - bank_start_x - 8

    # Group spacing (groups of 6 or 8)
    group_size = 6 if ports_per_row == 24 else 4
    num_groups = (ports_per_row + group_size - 1) // group_size
    group_gap = 5.0
    port_gap = 1.4
    port_w = (avail_w - (num_groups - 1) * group_gap - (ports_per_row - num_groups) * port_gap) / ports_per_row
    port_h = min(10.5, (inner.height() - 6.0) / 2.0)

    for row in range(2):
        y = inner.top() + 3.0 + row * (port_h + 4.0)
        x = bank_start_x
        for col in range(ports_per_row):
            if col > 0 and col % group_size == 0:
                x += group_gap
            r = QRectF(x, y, max(4.5, port_w), port_h)
            active = (col + row * 3) % 3 != 0
            _draw_rj45_port(painter, r, active=active, poe=is_poe and (col % 2 == 0))
            x += port_w + port_gap

    # Right-hand 4x SFP+ uplink cages
    sfp_x = inner.right() - sfp_area_w + 4
    cage_w = 12.5
    cage_h = 9.5
    for idx in range(4):
        row = idx // 2
        col = idx % 2
        cx = sfp_x + col * (cage_w + 4)
        cy = inner.top() + 4.0 + row * (cage_h + 4.5)
        _draw_sfp_cage(painter, QRectF(cx, cy, cage_w, cage_h), plugged=(idx < 3))


def _draw_switch_sfp(
    painter: QPainter,
    inner: QRectF,
    item: Union[InstalledUnit, EquipmentTemplate],
    compact: bool,
) -> None:
    # Cyan spine accent bar
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#0ea5e9"))
    painter.drawRect(QRectF(inner.left(), inner.top(), 2.5 if compact else 4.0, inner.height()))

    if compact:
        for i in range(8):
            rx = inner.left() + 6 + i * ((inner.width() - 8) / 8)
            painter.setBrush(QColor("#94a3b8"))
            painter.drawRect(QRectF(rx, inner.top() + 2, 3.5, inner.height() - 4))
        return

    _draw_led(painter, inner.left() + 12, inner.top() + 8, 2.2, QColor("#22c55e"))
    _draw_led(painter, inner.left() + 12, inner.top() + 17, 2.2, QColor("#38bdf8"))
    _draw_led(painter, inner.left() + 12, inner.top() + 26, 2.2, QColor("#22c55e"))

    rows = 2 if item.u_height == 1 else 4
    cols = 16
    start_x = inner.left() + 26
    qsfp_w = 56
    avail_w = inner.right() - qsfp_w - start_x - 8
    cage_gap = 2.0
    group_gap = 6.0
    cage_w = (avail_w - 3 * group_gap - (cols - 4) * cage_gap) / cols
    cage_h = min(11.0, (inner.height() - (rows + 1) * 3.0) / rows)

    for r in range(rows):
        y = inner.top() + 3.0 + r * (cage_h + 3.5)
        x = start_x
        for c in range(cols):
            if c > 0 and c % 4 == 0:
                x += group_gap
            _draw_sfp_cage(painter, QRectF(x, y, cage_w, cage_h), plugged=((r + c) % 4 != 3))
            x += cage_w + cage_gap

    # QSFP28 uplinks on right
    qx = inner.right() - qsfp_w + 4
    q_rows = 2 if item.u_height == 1 else 3
    q_h = min(12.0, (inner.height() - (q_rows + 1) * 3.0) / q_rows)
    for r in range(q_rows):
        for c in range(2):
            rect = QRectF(qx + c * 24, inner.top() + 3.5 + r * (q_h + 3.5), 20, q_h)
            painter.setPen(QPen(QColor("#cbd5e1"), 0.9))
            painter.setBrush(QColor("#0f172a"))
            painter.drawRect(rect)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#38bdf8"))
            painter.drawRect(QRectF(rect.left() + 2, rect.bottom() - 2.8, rect.width() - 4, 1.8))


def _draw_qsfp28_cage(painter: QPainter, rect: QRectF, plugged: bool = True) -> None:
    painter.setPen(QPen(QColor("#64748b"), 0.9))
    painter.setBrush(QColor("#0f172a"))
    painter.drawRect(rect)
    if plugged:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#0ea5e9"))
        painter.drawRect(QRectF(rect.left() + 2.0, rect.bottom() - 2.6, rect.width() - 4.0, 1.7))
        painter.setBrush(QColor("#1e293b"))
        painter.drawRect(QRectF(rect.left() + 2.0, rect.top() + 1.8, rect.width() - 4.0, rect.height() * 0.44))


def _draw_unifi_udm_pro(painter: QPainter, inner: QRectF, compact: bool) -> None:
    """Render a UniFi Dream Machine Pro (UDM-Pro) silver 1U faceplate.

    Layout: UniFi logo, 1.3\" touchscreen, 8x GbE LAN (2x4), 1x GbE WAN,
    2x 10G SFP+ (WAN + LAN), 3.5\" hot-swap HDD bay on the right.
    """
    if compact:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#0f172a"))
        painter.drawRect(QRectF(inner.left() + 3, inner.top() + 2.5, 6.0, inner.height() - 5))
        bank = QRectF(inner.left() + inner.width() * 0.22, inner.top() + 1.5, inner.width() * 0.36, inner.height() - 3)
        painter.setBrush(QColor("#1e293b"))
        painter.drawRect(bank)
        cw = bank.width() / 5
        for c in range(5):
            painter.setBrush(QColor("#0b0f14"))
            painter.drawRect(QRectF(bank.left() + c * cw + 0.6, bank.top() + 0.8, cw - 1.2, bank.height() - 1.6))
        painter.setBrush(QColor("#475569"))
        painter.drawRect(QRectF(bank.right() + 2, inner.top() + 2.5, 5, inner.height() - 5))
        # HDD bay
        painter.setBrush(QColor("#b8c0ca"))
        painter.drawRect(QRectF(inner.right() - inner.width() * 0.3, inner.top() + 1.5, inner.width() * 0.28, inner.height() - 3))
        return

    # UniFi "U" logo badge
    logo_c = QPointF(inner.left() + 12.0, inner.center().y())
    painter.setPen(QPen(QColor("#94a3b8"), 1.0))
    painter.setBrush(QColor("#f8fafc"))
    painter.drawEllipse(logo_c, 7.0, 7.0)
    painter.setPen(QPen(QColor("#0ea5e9"), 1.6))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawArc(QRectF(logo_c.x() - 3.2, logo_c.y() - 4.0, 6.4, 7.2), 180 * 16, 180 * 16)
    painter.drawLine(QPointF(logo_c.x() - 3.2, logo_c.y() - 0.4), QPointF(logo_c.x() - 3.2, logo_c.y() - 4.0))
    painter.drawLine(QPointF(logo_c.x() + 3.2, logo_c.y() - 0.4), QPointF(logo_c.x() + 3.2, logo_c.y() - 4.0))

    # 1.3" LCM touchscreen
    lcm = QRectF(inner.left() + 28.0, inner.center().y() - 11.0, 24.0, 22.0)
    painter.setPen(QPen(QColor("#475569"), 0.9))
    painter.setBrush(QColor("#05070a"))
    painter.drawRoundedRect(lcm, 2.0, 2.0)
    scr = lcm.adjusted(2.5, 2.5, -2.5, -2.5)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#0c1a2b"))
    painter.drawRect(scr)
    painter.setBrush(QColor("#38bdf8"))
    painter.drawRect(QRectF(scr.left() + 2, scr.top() + 2.5, scr.width() * 0.6, 1.6))
    painter.setBrush(QColor("#22c55e"))
    painter.drawRect(QRectF(scr.left() + 2, scr.top() + 6.0, scr.width() * 0.4, 1.4))
    painter.setBrush(QColor("#64748b"))
    painter.drawRect(QRectF(scr.left() + 2, scr.top() + 9.5, scr.width() * 0.7, 1.2))

    # Status LED
    _draw_led(painter, lcm.right() + 8.0, inner.center().y(), 1.8, QColor("#38bdf8"))

    # --- 3.5" HDD bay on the right ---
    hdd_w = 112.0
    hdd = QRectF(inner.right() - hdd_w, inner.top() + 1.0, hdd_w, inner.height() - 2.0)
    painter.setPen(QPen(QColor("#94a3b8"), 0.8))
    painter.setBrush(QColor("#cfd5dc"))
    painter.drawRoundedRect(hdd, 2.0, 2.0)
    # Tray handle recess + vent slots
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#9aa4b1"))
    painter.drawRoundedRect(QRectF(hdd.left() + 6, hdd.top() + 5, 16, hdd.height() - 10), 2.0, 2.0)
    painter.setBrush(QColor("#a9b2bd"))
    for k in range(10):
        painter.drawRoundedRect(QRectF(hdd.left() + 30 + k * 6.6, hdd.top() + 7, 3.0, hdd.height() - 14), 1.0, 1.0)
    _draw_led(painter, hdd.right() - 7.0, hdd.top() + 6.0, 1.4, QColor("#38bdf8"))

    # --- Port bank: 8x LAN (2x4), WAN RJ45, 2x SFP+ ---
    port_w, port_h = 14.0, 11.0
    port_gap = 2.4
    row_gap = 2.5
    lan_w = 4 * port_w + 3 * port_gap
    sfp_w = 15.0
    bank_right = hdd.left() - 12.0
    sfp_x = bank_right - sfp_w
    wan_x = sfp_x - 8.0 - port_w
    lan_x = wan_x - 8.0 - lan_w
    top_y = inner.center().y() - port_h - row_gap / 2.0

    # Recessed bezel
    painter.setPen(QPen(QColor("#94a3b8"), 0.7))
    painter.setBrush(QColor("#cbd2da"))
    painter.drawRoundedRect(QRectF(lan_x - 4, inner.top() - 1, bank_right - lan_x + 8, inner.height() + 2), 2.0, 2.0)

    for row in range(2):
        y = top_y + row * (port_h + row_gap)
        for col in range(4):
            x = lan_x + col * (port_w + port_gap)
            _draw_rj45_port(painter, QRectF(x, y, port_w, port_h), active=((col + row) % 3 != 2))

    # WAN RJ45 (port 9) with amber-tinted surround
    wan_rect = QRectF(wan_x, top_y, port_w, port_h)
    painter.setPen(QPen(QColor("#f59e0b"), 0.9))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawRect(wan_rect.adjusted(-1.2, -1.2, 1.2, 1.2))
    _draw_rj45_port(painter, wan_rect, active=True)

    # SFP+ WAN (top) and SFP+ LAN (bottom)
    for i in range(2):
        _draw_sfp_cage(painter, QRectF(sfp_x, top_y + i * (port_h + row_gap), sfp_w, port_h), plugged=(i == 0))


def _draw_unifi_usw16poe(painter: QPainter, inner: QRectF, compact: bool) -> None:
    """Render a UniFi Switch 16 PoE (USW-16-POE) silver 1U faceplate.

    Layout: UniFi logo, 1.3" touchscreen, 16x GbE RJ45 (2 rows x 8, ports 1-8 PoE+),
    2x 1G SFP on the right.
    """
    if compact:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#0f172a"))
        painter.drawRect(QRectF(inner.left() + 3, inner.top() + 2.5, 6.0, inner.height() - 5))
        bank = QRectF(inner.left() + inner.width() * 0.3, inner.top() + 1.5, inner.width() * 0.52, inner.height() - 3)
        painter.setBrush(QColor("#1e293b"))
        painter.drawRect(bank)
        cw = bank.width() / 8
        for c in range(8):
            painter.setBrush(QColor("#0b0f14"))
            painter.drawRect(QRectF(bank.left() + c * cw + 0.6, bank.top() + 0.8, cw - 1.2, bank.height() - 1.6))
        painter.setBrush(QColor("#475569"))
        painter.drawRect(QRectF(inner.right() - 9, inner.top() + 2.5, 7, inner.height() - 5))
        return

    # UniFi "U" logo badge (white ring + stylised U)
    logo_c = QPointF(inner.left() + 12.0, inner.center().y())
    painter.setPen(QPen(QColor("#94a3b8"), 1.0))
    painter.setBrush(QColor("#f8fafc"))
    painter.drawEllipse(logo_c, 7.0, 7.0)
    painter.setPen(QPen(QColor("#0ea5e9"), 1.6))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawArc(QRectF(logo_c.x() - 3.2, logo_c.y() - 4.0, 6.4, 7.2), 180 * 16, 180 * 16)
    painter.drawLine(QPointF(logo_c.x() - 3.2, logo_c.y() - 0.4), QPointF(logo_c.x() - 3.2, logo_c.y() - 4.0))
    painter.drawLine(QPointF(logo_c.x() + 3.2, logo_c.y() - 0.4), QPointF(logo_c.x() + 3.2, logo_c.y() - 4.0))

    # 1.3" LCM touchscreen
    lcm = QRectF(inner.left() + 28.0, inner.center().y() - 11.0, 24.0, 22.0)
    painter.setPen(QPen(QColor("#475569"), 0.9))
    painter.setBrush(QColor("#05070a"))
    painter.drawRoundedRect(lcm, 2.0, 2.0)
    scr = lcm.adjusted(2.5, 2.5, -2.5, -2.5)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#0c1a2b"))
    painter.drawRect(scr)
    painter.setBrush(QColor("#38bdf8"))
    painter.drawRect(QRectF(scr.left() + 2, scr.top() + 2.5, scr.width() * 0.55, 1.6))
    painter.setBrush(QColor("#22c55e"))
    painter.drawRect(QRectF(scr.left() + 2, scr.top() + 6.0, scr.width() * 0.35, 1.4))
    painter.setBrush(QColor("#64748b"))
    painter.drawRect(QRectF(scr.left() + 2, scr.top() + 9.5, scr.width() * 0.65, 1.2))

    # Status LED (UniFi white/blue ring)
    _draw_led(painter, lcm.right() + 8.0, inner.center().y(), 1.8, QColor("#38bdf8"))

    # 16x GbE RJ45 in 2 rows of 8 (odd ports top, even bottom); ports 1-8 PoE+
    sfp_area_w = 46.0
    bank_left = inner.left() + 118.0
    bank_right = inner.right() - sfp_area_w - 10.0
    group_gap = 8.0
    port_gap = 2.4
    port_w = min(16.0, (bank_right - bank_left - group_gap - 6 * port_gap) / 8)
    port_h = min(11.5, (inner.height() - 7.0) / 2.0)
    used_w = 8 * port_w + group_gap + 6 * port_gap
    start_x = bank_right - used_w

    # Recessed port bezel
    painter.setPen(QPen(QColor("#94a3b8"), 0.7))
    painter.setBrush(QColor("#cbd2da"))
    painter.drawRoundedRect(QRectF(start_x - 4, inner.top() - 1, used_w + 8, inner.height() + 2), 2.0, 2.0)

    for row in range(2):
        y = inner.top() + 2.5 + row * (port_h + 2.5)
        x = start_x
        for col in range(8):
            if col == 4:
                x += group_gap - port_gap
            port_num = col * 2 + row + 1
            poe = port_num <= 8
            _draw_rj45_port(painter, QRectF(x, y, port_w, port_h), active=((col + row) % 4 != 3), poe=poe)
            x += port_w + port_gap

    # 2x 1G SFP on the right
    sx = inner.right() - sfp_area_w + 6.0
    painter.setPen(QPen(QColor("#94a3b8"), 0.7))
    painter.setBrush(QColor("#cbd2da"))
    painter.drawRoundedRect(QRectF(sx - 4, inner.top() - 1, 40.0, inner.height() + 2), 2.0, 2.0)
    for i in range(2):
        _draw_sfp_cage(painter, QRectF(sx + i * 17.0, inner.center().y() - 6.0, 14.0, 12.0), plugged=(i == 0))


def _draw_mikrotik_unit(painter: QPainter, inner: QRectF, vtype: str, compact: bool) -> None:
    """Render authentic brushed silver/white MikroTik CCR & CRS 1U rack faceplates."""
    # Compact chassis wings for CRS510-8XS-2XQ-IN (320mm body on 19" rack ears)
    work = inner
    if vtype == "mikrotik_crs510":
        wing_w = 6.0 if compact else 44.0
        painter.setPen(QPen(QColor("#1e293b"), 0.8))
        painter.setBrush(QColor("#1e2530"))
        painter.drawRect(QRectF(inner.left() - (1 if compact else 5), inner.top() - 2, wing_w, inner.height() + 4))
        painter.drawRect(
            QRectF(inner.right() - wing_w + (1 if compact else 5), inner.top() - 2, wing_w, inner.height() + 4)
        )
        work = inner.adjusted(wing_w + 2, 0, -(wing_w + 2), 0)

    # Top MikroTik subtle charcoal trim bar
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#334155"))
    painter.drawRect(QRectF(work.left(), work.top(), work.width(), 1.6 if compact else 2.2))

    if compact:
        _draw_led(painter, work.left() + 3.5, work.center().y() + 1, 1.4, QColor("#22c55e"))
        if vtype in ("mikrotik_ccr2004", "mikrotik_crs326"):
            # Copper RJ45 blocks + 2 SFP+ on right
            painter.setBrush(QColor("#1e293b"))
            painter.drawRect(QRectF(work.left() + 8, work.top() + 3, work.width() - 18, work.height() - 5))
            painter.setBrush(QColor("#0284c7"))
            painter.drawRect(QRectF(work.right() - 8, work.top() + 3, 6.5, work.height() - 5))
        else:
            # SFP28 cages + 2 QSFP28 on right
            painter.setBrush(QColor("#334155"))
            painter.drawRect(QRectF(work.left() + 8, work.top() + 3, work.width() - 20, work.height() - 5))
            painter.setBrush(QColor("#0ea5e9"))
            painter.drawRect(QRectF(work.right() - 10, work.top() + 3, 8.5, work.height() - 5))
        return

    # Left status cluster: PWR1, PWR2, USR LEDs + Console port
    _draw_led(painter, work.left() + 7, work.top() + 9, 2.0, QColor("#22c55e"))
    _draw_led(painter, work.left() + 7, work.top() + 17, 2.0, QColor("#22c55e"))
    _draw_led(painter, work.left() + 7, work.top() + 25, 1.9, QColor("#38bdf8"))

    # Minimal engraved "MT" badge on left
    badge_font = QFont("Menlo", 6)
    badge_font.setBold(True)
    painter.setFont(badge_font)
    painter.setPen(QColor("#1e293b"))
    painter.drawText(QRectF(work.left() + 13, work.top() + 4, 24, 10), Qt.AlignmentFlag.AlignLeft, "MT")

    # Console RJ45 port
    con_rect = QRectF(work.left() + 15, work.bottom() - 13, 11, 10)
    painter.setPen(QPen(QColor("#0284c7"), 0.9))
    painter.setBrush(QColor("#0f172a"))
    painter.drawRect(con_rect)

    if vtype == "mikrotik_ccr2216":
        # 1x 1G RJ45 + 12x 25G SFP28 (3 groups of 4) + 2x 100G QSFP28
        _draw_rj45_port(painter, QRectF(work.left() + 34, work.center().y() - 5.5, 12.5, 11.0), active=True)
        x = work.left() + 58
        cage_w, cage_h = 15.0, 11.0
        for idx in range(12):
            if idx > 0 and idx % 4 == 0:
                x += 8.0
            _draw_sfp_cage(painter, QRectF(x, work.center().y() - cage_h / 2, cage_w, cage_h), plugged=(idx < 10))
            x += cage_w + 2.4
        # 2x 100G QSFP28 cages on right
        qx = work.right() - 56
        for i in range(2):
            _draw_qsfp28_cage(painter, QRectF(qx + i * 26, work.center().y() - 6.5, 22.0, 13.0), plugged=True)

    elif vtype == "mikrotik_ccr2004":
        # 16x 1G RJ45 (2 rows x 8 ports in 2 groups of 4) + 2x 10G SFP+
        start_x = work.left() + 48
        port_w, port_h = 13.0, 10.5
        for row in range(2):
            y = work.top() + 5.0 + row * (port_h + 4.0)
            x = start_x
            for col in range(8):
                if col == 4:
                    x += 10.0
                _draw_rj45_port(painter, QRectF(x, y, port_w, port_h), active=((row + col) % 3 != 0))
                x += port_w + 2.5
        # 2x SFP+ cages
        sx = work.right() - 48
        for i in range(2):
            _draw_sfp_cage(painter, QRectF(sx + i * 20, work.center().y() - 5.5, 15.5, 11.0), plugged=True)

    elif vtype == "mikrotik_crs518":
        # 1x MGMT RJ45 + 16x 25G SFP28 (2 rows x 8) + 2x 100G QSFP28
        _draw_rj45_port(painter, QRectF(work.left() + 34, work.center().y() - 5.5, 12.0, 11.0), active=True)
        start_x = work.left() + 60
        cage_w, cage_h = 16.0, 10.0
        for row in range(2):
            y = work.top() + 5.0 + row * (cage_h + 4.0)
            x = start_x
            for col in range(8):
                if col == 4:
                    x += 10.0
                _draw_sfp_cage(painter, QRectF(x, y, cage_w, cage_h), plugged=((row + col) % 4 != 3))
                x += cage_w + 3.0
        # 2x 100G QSFP28
        qx = work.right() - 56
        for i in range(2):
            _draw_qsfp28_cage(painter, QRectF(qx + i * 26, work.center().y() - 6.5, 22.0, 13.0), plugged=True)

    elif vtype == "mikrotik_crs326":
        # 24x 1G RJ45 (2 rows x 12 ports in 3 groups of 4) + 2x 10G SFP+
        start_x = work.left() + 42
        port_w, port_h = 12.2, 10.2
        for row in range(2):
            y = work.top() + 5.0 + row * (port_h + 4.0)
            x = start_x
            for col in range(12):
                if col > 0 and col % 4 == 0:
                    x += 7.0
                _draw_rj45_port(painter, QRectF(x, y, port_w, port_h), active=((row + col) % 3 != 0))
                x += port_w + 2.0
        # 2x SFP+ cages on right
        sx = work.right() - 44
        for i in range(2):
            _draw_sfp_cage(painter, QRectF(sx + i * 19, work.center().y() - 5.5, 14.5, 11.0), plugged=True)

    elif vtype == "mikrotik_crs510":
        # Compact 1U: 1x 1G MGMT + 8x 25G SFP28 (2 groups of 4) + 2x 100G QSFP28
        _draw_rj45_port(painter, QRectF(work.left() + 32, work.center().y() - 5.5, 11.5, 11.0), active=True)
        x = work.left() + 52
        cage_w, cage_h = 15.0, 11.0
        for idx in range(8):
            if idx == 4:
                x += 8.0
            _draw_sfp_cage(painter, QRectF(x, work.center().y() - cage_h / 2, cage_w, cage_h), plugged=(idx < 6))
            x += cage_w + 2.5
        qx = work.right() - 52
        for i in range(2):
            _draw_qsfp28_cage(painter, QRectF(qx + i * 24, work.center().y() - 6.5, 20.5, 13.0), plugged=True)


def _draw_fortinet_unit(painter: QPainter, inner: QRectF, is_600f: bool, compact: bool) -> None:
    """Render Fortinet FortiGate 100F / 600F brushed aluminum faceplate with crimson accent."""
    # Iconic Fortinet crimson-red left accent bar & subtle top stripe
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#dc2626"))
    painter.drawRect(QRectF(inner.left(), inner.top(), 3.0 if compact else 5.0, inner.height()))
    painter.drawRect(QRectF(inner.left(), inner.top(), inner.width(), 1.4 if compact else 2.0))

    if compact:
        _draw_led(painter, inner.left() + 5.5, inner.center().y() + 1, 1.4, QColor("#22c55e"))
        painter.setBrush(QColor("#1e293b"))
        painter.drawRect(QRectF(inner.left() + 9, inner.top() + 3, inner.width() - 20, inner.height() - 5))
        painter.setBrush(QColor("#dc2626" if is_600f else "#0284c7"))
        painter.drawRect(QRectF(inner.right() - 9, inner.top() + 3, 7.5, inner.height() - 5))
        return

    # Status LEDs (PWR / STATUS / ALARM / HA)
    _draw_led(painter, inner.left() + 13, inner.top() + 8, 1.9, QColor("#22c55e"))
    _draw_led(painter, inner.left() + 13, inner.top() + 15, 1.9, QColor("#22c55e"))
    _draw_led(painter, inner.left() + 13, inner.top() + 22, 1.8, QColor("#f59e0b"))
    _draw_led(painter, inner.left() + 13, inner.top() + 28, 1.8, QColor("#38bdf8"))

    # Console & USB
    painter.setPen(QPen(QColor("#0284c7"), 0.8))
    painter.setBrush(QColor("#0f172a"))
    painter.drawRect(QRectF(inner.left() + 22, inner.top() + 6, 10, 9))
    painter.setPen(QPen(QColor("#475569"), 0.8))
    painter.drawRect(QRectF(inner.left() + 22, inner.bottom() - 11, 10, 5.5))

    if not is_600f:
        # FortiGate 100F: MGMT/DMZ/HA/WAN (2x3) + 16x GE RJ45 (2x8) + 4x GE SFP (2x2) + 2x 10G SFP+ FortiLink
        port_w, port_h = 10.5, 9.8
        # Left 6 dedicated ports (DMZ, MGMT, HA1, HA2, WAN1, WAN2)
        for row in range(2):
            y = inner.top() + 5.0 + row * (port_h + 3.5)
            for col in range(3):
                x = inner.left() + 40 + col * (port_w + 1.8)
                _draw_rj45_port(painter, QRectF(x, y, port_w, port_h), active=(col != 1 or row == 0))

        # Center 16x switch ports (2x8 in two groups of 4)
        sw_start_x = inner.left() + 86
        for row in range(2):
            y = inner.top() + 5.0 + row * (port_h + 3.5)
            x = sw_start_x
            for col in range(8):
                if col == 4:
                    x += 6.0
                _draw_rj45_port(painter, QRectF(x, y, port_w, port_h), active=((row + col) % 3 != 0))
                x += port_w + 1.6

        # 4x shared GE SFP cages (2x2) + 2x 10G SFP+ FortiLink cages
        sfp_x = inner.right() - 102
        for row in range(2):
            y = inner.top() + 5.0 + row * 12.5
            for col in range(2):
                _draw_sfp_cage(painter, QRectF(sfp_x + col * 16.5, y, 13.5, 9.5), plugged=(col == 0))
        fl_x = inner.right() - 56
        for col in range(2):
            _draw_sfp_cage(painter, QRectF(fl_x + col * 18, inner.center().y() - 5.0, 14.5, 10.5), plugged=True)
            # Red FortiLink accent indicator above cage
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#dc2626"))
            painter.drawRect(QRectF(fl_x + col * 18 + 2, inner.center().y() - 8.0, 10.5, 1.8))
    else:
        # FortiGate 600F: 2x MGMT/HA + 16x GE RJ45 (2x8) + 8x GE SFP (2x4) + 4x 10G SFP+ + 4x 25G SFP28 ULL
        port_w, port_h = 10.2, 9.6
        # 2x MGMT/HA stacked
        for row in range(2):
            y = inner.top() + 5.0 + row * (port_h + 3.5)
            _draw_rj45_port(painter, QRectF(inner.left() + 38, y, port_w, port_h), active=True)

        # 16x GE RJ45 (2x8 in two groups of 4)
        x0 = inner.left() + 58
        for row in range(2):
            y = inner.top() + 5.0 + row * (port_h + 3.5)
            x = x0
            for col in range(8):
                if col == 4:
                    x += 7.0
                _draw_rj45_port(painter, QRectF(x, y, port_w, port_h), active=((row + col) % 3 != 0))
                x += port_w + 1.8

        # 8x GE SFP (2x4)
        sfp_x0 = x0 + 114
        for row in range(2):
            y = inner.top() + 5.0 + row * 12.2
            for col in range(4):
                _draw_sfp_cage(painter, QRectF(sfp_x0 + col * 16.5, y, 13.5, 9.5), plugged=((row + col) % 2 == 0))

        # 4x 10G SFP+ (2x2) + 4x 25G SFP28 ULL (2x2) aligned cleanly toward right edge
        hi_x = sfp_x0 + 78
        for row in range(2):
            y = inner.top() + 5.0 + row * 12.2
            for col in range(2):
                _draw_sfp_cage(painter, QRectF(hi_x + col * 17.5, y, 14.5, 9.5), plugged=True)
        ull_x = inner.right() - 42
        for row in range(2):
            y = inner.top() + 5.0 + row * 12.2
            for col in range(2):
                _draw_sfp_cage(painter, QRectF(ull_x + col * 18.0, y, 15.0, 9.5), plugged=True)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor("#dc2626"))
                painter.drawRect(QRectF(ull_x + col * 18.0 + 1.5, y - 2.0, 12.0, 1.5))


def _draw_netgate_8300(painter: QPainter, inner: QRectF, compact: bool) -> None:
    """Render Netgate 8300 1U pfSense/TNSR gateway (matte black + cyan accent)."""
    # Signature Netgate cyan left accent bar
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#0ea5e9"))
    painter.drawRect(QRectF(inner.left(), inner.top(), 3.0 if compact else 4.5, inner.height()))

    if compact:
        _draw_led(painter, inner.left() + 6, inner.center().y(), 1.5, QColor("#38bdf8"))
        painter.setBrush(QColor("#0f172a"))
        painter.drawRect(QRectF(inner.left() + 10, inner.top() + 2, 18, inner.height() - 4))
        painter.setBrush(QColor("#0284c7"))
        painter.drawRect(QRectF(inner.left() + 30, inner.top() + 2, 12, inner.height() - 4))
        return

    # Power button + status LEDs (Power, Status, Activity)
    painter.setPen(QPen(QColor("#38bdf8"), 1.2))
    painter.setBrush(QColor("#0f172a"))
    painter.drawEllipse(QPointF(inner.left() + 16, inner.center().y()), 5.0, 5.0)
    _draw_led(painter, inner.left() + 29, inner.top() + 10, 2.0, QColor("#22c55e"))
    _draw_led(painter, inner.left() + 29, inner.top() + 21, 2.0, QColor("#38bdf8"))

    # Serial Console + Dual USB 3.2
    painter.setPen(QPen(QColor("#38bdf8"), 0.8))
    painter.setBrush(QColor("#090d14"))
    painter.drawRect(QRectF(inner.left() + 40, inner.center().y() - 5.0, 11.0, 10.0))
    painter.setPen(QPen(QColor("#1d4ed8"), 0.8))
    painter.drawRect(QRectF(inner.left() + 56, inner.top() + 7, 10, 5))
    painter.drawRect(QRectF(inner.left() + 56, inner.bottom() - 12, 10, 5))

    # 4x 10G SFP+ (P0-P3) + 4x 1G SFP (P4-P7)
    x = inner.left() + 74
    for i in range(4):
        _draw_sfp_cage(painter, QRectF(x + i * 16.0, inner.center().y() - 5.5, 13.5, 11.0), plugged=(i < 3))
    x += 72
    for i in range(4):
        _draw_sfp_cage(painter, QRectF(x + i * 16.0, inner.center().y() - 5.5, 13.5, 11.0), plugged=(i < 2))

    # 3x 2.5G RJ45 (P8-P10) + 1x IPMI RJ45 (P11)
    x += 72
    for i in range(4):
        r = QRectF(x + i * 15.0, inner.center().y() - 5.5, 12.0, 11.0)
        _draw_rj45_port(painter, r, active=(i < 3))
        if i == 3:
            # Subtle amber border tag for IPMI management port
            painter.setPen(QPen(QColor("#f59e0b"), 0.9))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(r)

    # Right-side intake honeycomb/slotted vent grille (PCIe cooling bay)
    vx = inner.right() - 88
    painter.setPen(QPen(QColor("#334155"), 0.7))
    painter.setBrush(QColor("#0a0d12"))
    painter.drawRoundedRect(QRectF(vx, inner.top() + 3, 84, inner.height() - 6), 2.0, 2.0)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#1e293b"))
    for c in range(10):
        painter.drawRoundedRect(QRectF(vx + 5 + c * 7.6, inner.top() + 6, 4.2, inner.height() - 12), 1.5, 1.5)


def _draw_grandstream_ucm6300(painter: QPainter, inner: QRectF, compact: bool) -> None:
    """Render a Grandstream UCM6300 series 1U IP PBX (PABX) faceplate.

    Layout: Grandstream LCD screen + nav buttons, status LEDs, USB/SD slot,
    8x FXS (green) + 8x FXO (red/amber) RJ11 ports, 3x GbE RJ45 (WAN/LAN/HA).
    """
    if compact:
        # Left LCD screen
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#0284c7"))
        painter.drawRect(QRectF(inner.left() + 2, inner.top() + 2, 10, inner.height() - 4))
        # FXS (green) + FXO (amber/red) port blocks
        painter.setBrush(QColor("#16a34a"))
        painter.drawRect(QRectF(inner.left() + 15, inner.top() + 2, (inner.width() - 32) * 0.48, inner.height() - 4))
        painter.setBrush(QColor("#dc2626"))
        painter.drawRect(
            QRectF(inner.left() + 17 + (inner.width() - 32) * 0.48, inner.top() + 2, (inner.width() - 32) * 0.48, inner.height() - 4)
        )
        # 3x GbE ports on right
        painter.setBrush(QColor("#475569"))
        painter.drawRect(QRectF(inner.right() - 11, inner.top() + 2, 9, inner.height() - 4))
        return

    # --- Left: UCM6300 badge + 2.4" color LCD + nav buttons ---
    badge_font = QFont("Menlo", 5)
    badge_font.setBold(True)
    painter.setFont(badge_font)
    painter.setPen(QColor("#94a3b8"))
    painter.drawText(QRectF(inner.left() + 1, inner.top() + 1, 34, 9), Qt.AlignmentFlag.AlignLeft, "UCM6300")
    painter.setFont(QFont("Menlo", 5))
    painter.setPen(QColor("#38bdf8"))
    painter.drawText(QRectF(inner.left() + 1, inner.top() + 10, 34, 9), Qt.AlignmentFlag.AlignLeft, "IP PBX")

    # Power / WAN / LAN status LEDs under badge
    _draw_led(painter, inner.left() + 5, inner.bottom() - 5, 1.7, QColor("#22c55e"))
    _draw_led(painter, inner.left() + 13, inner.bottom() - 5, 1.6, QColor("#38bdf8"))
    _draw_led(painter, inner.left() + 21, inner.bottom() - 5, 1.6, QColor("#22c55e"))

    # Color LCD display
    lcd = QRectF(inner.left() + 38.0, inner.center().y() - 12.0, 38.0, 24.0)
    painter.setPen(QPen(QColor("#475569"), 0.9))
    painter.setBrush(QColor("#05080d"))
    painter.drawRoundedRect(lcd, 2.0, 2.0)
    scr = lcd.adjusted(2.5, 2.5, -2.5, -2.5)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#0b2540"))
    painter.drawRect(scr)
    # Simulated status UI lines on LCD
    painter.setBrush(QColor("#38bdf8"))
    painter.drawRect(QRectF(scr.left() + 2, scr.top() + 2.5, scr.width() - 4, 2.2))
    painter.setBrush(QColor("#22c55e"))
    painter.drawRect(QRectF(scr.left() + 2, scr.top() + 7.5, scr.width() * 0.55, 1.8))
    painter.setBrush(QColor("#94a3b8"))
    painter.drawRect(QRectF(scr.left() + 2, scr.top() + 12.0, scr.width() * 0.72, 1.5))

    # Navigation & OK buttons right of LCD
    btn_x = lcd.right() + 5.0
    painter.setPen(QPen(QColor("#475569"), 0.7))
    painter.setBrush(QColor("#1e293b"))
    painter.drawEllipse(QPointF(btn_x + 3.0, inner.center().y() - 6.0), 2.8, 2.8)
    painter.drawEllipse(QPointF(btn_x + 3.0, inner.center().y() + 6.0), 2.8, 2.8)

    # USB 3.0 (blue) + SD card slot
    io_x = btn_x + 14.0
    painter.setPen(QPen(QColor("#0284c7"), 0.8))
    painter.setBrush(QColor("#090d12"))
    painter.drawRect(QRectF(io_x, inner.top() + 5.0, 12.0, 6.0))
    painter.setPen(QPen(QColor("#64748b"), 0.7))
    painter.drawRect(QRectF(io_x, inner.bottom() - 10.5, 14.0, 4.5))

    # --- Center: 8x FXS (green) + 8x FXO (red) RJ11 telephony ports (2 rows x 4 each) ---
    rj11_w, rj11_h = 11.0, 9.5
    gap_x, gap_y = 2.6, 4.0
    top_y = inner.center().y() - rj11_h - gap_y / 2.0 + 1.0
    fxs_x = io_x + 24.0
    fxo_x = fxs_x + 4 * (rj11_w + gap_x) + 12.0

    def _draw_rj11_bank(start_x: float, accent: QColor) -> None:
        bank_w = 4 * rj11_w + 3 * gap_x
        # Thin color-coded top header bar (green = FXS, red = FXO)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(accent)
        painter.drawRect(QRectF(start_x, inner.top() + 0.5, bank_w, 1.8))
        for row in range(2):
            y = top_y + row * (rj11_h + gap_y)
            for col in range(4):
                x = start_x + col * (rj11_w + gap_x)
                r = QRectF(x, y, rj11_w, rj11_h)
                painter.setPen(QPen(QColor("#475569"), 0.6))
                painter.setBrush(QColor("#0a0e13"))
                painter.drawRect(r)
                # Smaller RJ11 notch + gold contacts
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor("#1e293b"))
                painter.drawRect(QRectF(r.center().x() - 2.2, r.top() + 0.6, 4.4, 2.2))
                painter.setPen(QPen(QColor("#ca8a04"), 0.5))
                painter.drawLine(QPointF(r.left() + 2.4, r.bottom() - 1.5), QPointF(r.right() - 2.4, r.bottom() - 1.5))
                # Tiny port status LED
                if (col + row) % 3 != 2:
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.setBrush(accent)
                    painter.drawRect(QRectF(r.left() + 1.0, r.top() - 2.0, 2.2, 1.4))

    _draw_rj11_bank(fxs_x, QColor("#22c55e"))
    _draw_rj11_bank(fxo_x, QColor("#ef4444"))

    # --- Right: 3x Gigabit RJ45 ports (WAN, LAN, HA/PoE) ---
    eth_x = fxo_x + 4 * (rj11_w + gap_x) + 16.0
    eth_w, eth_h = 13.5, 11.0
    eth_y = inner.center().y() - eth_h / 2.0 + 1.0
    for i in range(3):
        er = QRectF(eth_x + i * (eth_w + 3.5), eth_y, eth_w, eth_h)
        if i == 0:
            # WAN outline
            painter.setPen(QPen(QColor("#38bdf8"), 0.8))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(er.adjusted(-1.0, -1.0, 1.0, 1.0))
        _draw_rj45_port(painter, er, active=(i < 2), poe=(i == 1))

    # Far-right intake vent slots
    vx = inner.right() - 26.0
    if vx > eth_x + 3 * (eth_w + 3.5) + 4.0:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#0a0d12"))
        for i in range(4):
            painter.drawRect(QRectF(vx + i * 6.2, inner.top() + 4.0, 3.2, inner.height() - 8.0))


def _draw_router(painter: QPainter, inner: QRectF, compact: bool) -> None:
    # Teal accent line
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#14b8a6"))
    painter.drawRect(QRectF(inner.left(), inner.top(), inner.width(), 2.0 if compact else 2.5))

    if compact:
        _draw_led(painter, inner.left() + 5, inner.center().y() + 1, 1.8, QColor("#22c55e"))
        painter.setBrush(QColor("#0f172a"))
        painter.drawRect(QRectF(inner.left() + 12, inner.top() + 4, inner.width() - 16, inner.height() - 6))
        return

    # Status LEDs
    for idx, col in enumerate(("#22c55e", "#22c55e", "#14b8a6", "#f59e0b")):
        _draw_led(painter, inner.left() + 10 + idx * 10, inner.center().y() + 1, 2.2, QColor(col))

    # Console & USB
    painter.setPen(QPen(QColor("#38bdf8"), 0.9))
    painter.setBrush(QColor("#0b1622"))
    painter.drawRect(QRectF(inner.left() + 58, inner.center().y() - 5, 11, 10))
    painter.setPen(QPen(QColor("#64748b"), 0.8))
    painter.setBrush(QColor("#0f172a"))
    painter.drawRect(QRectF(inner.left() + 74, inner.center().y() - 3, 10, 6))

    # 2x WAN SFP + 6x LAN RJ45
    x = inner.left() + 100
    for i in range(2):
        _draw_sfp_cage(painter, QRectF(x + i * 18, inner.center().y() - 5.5, 14, 11), plugged=True)
    x += 44
    for i in range(6):
        _draw_rj45_port(painter, QRectF(x + i * 16, inner.center().y() - 5.5, 12.5, 11), active=(i < 4))

    # Right intake vents
    vx = inner.right() - 108
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#0b0f14"))
    for i in range(14):
        painter.drawRoundedRect(QRectF(vx + i * 7.5, inner.top() + 6, 4.0, inner.height() - 10), 1.5, 1.5)


def _draw_firewall(painter: QPainter, inner: QRectF, compact: bool) -> None:
    # Crimson security stripe
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#ef4444"))
    painter.drawRect(QRectF(inner.left(), inner.top(), 3.0 if compact else 5.0, inner.height()))

    if compact:
        painter.setBrush(QColor("#0c4a6e"))
        painter.drawRect(QRectF(inner.left() + 6, inner.top() + 2, 16, inner.height() - 4))
        painter.setBrush(QColor("#0f172a"))
        painter.drawRect(QRectF(inner.left() + 26, inner.top() + 2, inner.width() - 28, inner.height() - 4))
        return

    # Mini OLED status display
    lcd_h = min(24.0, inner.height() - 4.0)
    lcd_rect = QRectF(inner.left() + 14, inner.center().y() - lcd_h / 2, 76, lcd_h)
    painter.setPen(QPen(QColor("#475569"), 1.0))
    painter.setBrush(QColor("#082f49"))
    painter.drawRoundedRect(lcd_rect, 2.5, 2.5)
    painter.setPen(QColor("#38bdf8"))
    font = QFont("Menlo", 7)
    font.setBold(True)
    painter.setFont(font)
    painter.drawText(lcd_rect, Qt.AlignmentFlag.AlignCenter, "NGFW • ACTIVE")

    # HA + MGMT LEDs
    _draw_led(painter, inner.left() + 102, inner.center().y() - 5, 2.2, QColor("#22c55e"))
    _draw_led(painter, inner.left() + 102, inner.center().y() + 5, 2.2, QColor("#ef4444"))

    # Port array (RJ45 + SFP)
    x = inner.left() + 118
    for i in range(8):
        _draw_rj45_port(painter, QRectF(x + i * 16, inner.center().y() - 5.5, 12.5, 11), active=(i < 5))
    x += 136
    for i in range(4):
        _draw_sfp_cage(painter, QRectF(x + i * 18, inner.center().y() - 5.5, 14, 11), plugged=(i < 2))

    # Right vent slots
    vx = inner.right() - 54
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#0a0d12"))
    for i in range(7):
        painter.drawRect(QRectF(vx + i * 7.2, inner.top() + 4, 3.8, inner.height() - 8))


def _draw_patch_panel(
    painter: QPainter,
    inner: QRectF,
    item: Union[InstalledUnit, EquipmentTemplate],
    compact: bool,
) -> None:
    rows = 1 if item.u_height == 1 else 2
    ports_per_row = 24
    if compact:
        for r in range(rows):
            y = inner.top() + 2 + r * ((inner.height() - 3) / rows)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#e2e8f0"))
            painter.drawRect(QRectF(inner.left() + 2, y, inner.width() - 4, 2.0))
            painter.setBrush(QColor("#090d12"))
            painter.drawRect(QRectF(inner.left() + 2, y + 2.5, inner.width() - 4, max(2.0, (inner.height() - 6) / rows - 2)))
        return

    row_h = inner.height() / rows
    group_gap = 7.0
    port_gap = 1.6
    avail_w = inner.width() - 12.0
    port_w = (avail_w - 3 * group_gap - (ports_per_row - 4) * port_gap) / ports_per_row

    label_font = QFont("Menlo", 5)
    painter.setFont(label_font)

    for r in range(rows):
        y_base = inner.top() + r * row_h
        # White label strip
        strip_rect = QRectF(inner.left() + 6, y_base + 2.0, avail_w, 7.5)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#e2e8f0"))
        painter.drawRoundedRect(strip_rect, 1.0, 1.0)

        x = inner.left() + 6
        for c in range(ports_per_row):
            if c > 0 and c % 6 == 0:
                x += group_gap
            num = r * ports_per_row + c + 1
            painter.setPen(QColor("#0f172a"))
            painter.drawText(QRectF(x - 1, y_base + 1.5, port_w + 2, 8.5), Qt.AlignmentFlag.AlignCenter, str(num))
            jack_rect = QRectF(x, y_base + 12.0, port_w, min(12.0, row_h - 15.0))
            _draw_rj45_port(painter, jack_rect, active=False)
            x += port_w + port_gap


def _draw_lc_adapter(painter: QPainter, rect: QRectF, duplex: bool) -> None:
    """Draw a blue single-mode LC adapter (simplex or duplex) with ceramic sleeves."""
    grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    grad.setColorAt(0.0, QColor("#60a5fa"))
    grad.setColorAt(0.45, QColor("#2563eb"))
    grad.setColorAt(1.0, QColor("#1e40af"))
    painter.setPen(QPen(QColor("#1e3a8a"), 0.7))
    painter.setBrush(grad)
    painter.drawRoundedRect(rect, 1.2, 1.2)

    holes = 2 if duplex else 1
    pad = max(1.2, rect.width() * 0.1)
    gap = max(1.0, rect.width() * 0.08) if duplex else 0.0
    hole_w = (rect.width() - 2 * pad - gap * (holes - 1)) / holes
    hole_h = min(hole_w * 1.05, rect.height() - 2 * pad)
    if hole_w < 1.5 or hole_h < 1.5:
        return
    hy = rect.center().y() - hole_h / 2.0
    for i in range(holes):
        hx = rect.left() + pad + i * (hole_w + gap)
        hole = QRectF(hx, hy, hole_w, hole_h)
        painter.setPen(QPen(QColor("#0b1220"), 0.5))
        painter.setBrush(QColor("#0b1220"))
        painter.drawRect(hole)
        # LC latch notch along the top edge
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#334155"))
        painter.drawRect(QRectF(hx + hole_w * 0.3, hy + 0.4, hole_w * 0.4, max(0.8, hole_h * 0.16)))
        # Ceramic alignment sleeve
        painter.setBrush(QColor("#e2e8f0"))
        sr = max(0.7, min(hole_w, hole_h) * 0.17)
        painter.drawEllipse(QPointF(hole.center().x(), hole.center().y() + hole_h * 0.08), sr, sr)


def _draw_fiber_odf(
    painter: QPainter,
    inner: QRectF,
    item: Union[InstalledUnit, EquipmentTemplate],
    duplex: bool,
    compact: bool,
) -> None:
    """Render a rack-mount sliding fiber ODF with LC simplex/duplex adapters."""
    default_ports = 12 if duplex else 24
    total_ports = max(1, min(48 if duplex else 96, item.port_count or default_ports))

    if compact:
        band = QRectF(inner.left() + inner.width() * 0.1, inner.top() + 1.5, inner.width() * 0.8, inner.height() - 3)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#0b0f14"))
        painter.drawRect(band)
        blocks = min(total_ports, 12)
        bw = (band.width() - 2) / blocks
        painter.setBrush(QColor("#2563eb"))
        for b in range(blocks):
            painter.drawRect(QRectF(band.left() + 1 + b * bw + 0.5, band.top() + 1, max(1.0, bw - 1.0), band.height() - 2))
        # Drawer latches
        painter.setBrush(QColor("#94a3b8"))
        painter.drawRect(QRectF(inner.left() + 1, inner.top() + 2, 2.0, inner.height() - 4))
        painter.drawRect(QRectF(inner.right() - 3, inner.top() + 2, 2.0, inner.height() - 4))
        return

    side_w = 32.0

    # --- Left side: drawer latch + ODF / LC legend ---
    latch_h = inner.height() * 0.62
    for lx in (inner.left() + 2.0, inner.right() - 9.0):
        latch = QRectF(lx, inner.center().y() - latch_h / 2.0, 7.0, latch_h)
        painter.setPen(QPen(QColor("#64748b"), 0.8))
        painter.setBrush(QColor("#0f141b"))
        painter.drawRoundedRect(latch, 2.0, 2.0)
        painter.setPen(QPen(QColor("#94a3b8"), 0.8))
        for k in range(3):
            gy = latch.top() + latch.height() * (0.3 + 0.2 * k)
            painter.drawLine(QPointF(latch.left() + 1.8, gy), QPointF(latch.right() - 1.8, gy))

    title_font = QFont("Menlo", 5)
    title_font.setBold(True)
    painter.setFont(title_font)
    painter.setPen(QColor("#e2e8f0"))
    legend = QRectF(inner.left() + 10.0, inner.top(), side_w - 10.0, inner.height() / 2.0)
    painter.drawText(legend, Qt.AlignmentFlag.AlignCenter, "ODF")
    painter.setFont(QFont("Menlo", 5))
    painter.setPen(QColor("#38bdf8"))
    painter.drawText(legend.translated(0, inner.height() / 2.0), Qt.AlignmentFlag.AlignCenter, "LC/DX" if duplex else "LC/SX")

    # --- Right side: laser safety warning triangle ---
    tri_cx = inner.right() - 21.0
    tri_cy = inner.center().y()
    ts = 7.0
    painter.setPen(QPen(QColor("#0f172a"), 0.6))
    painter.setBrush(QColor("#facc15"))
    painter.drawPolygon(
        QPolygonF(
            [
                QPointF(tri_cx, tri_cy - ts),
                QPointF(tri_cx - ts, tri_cy + ts * 0.75),
                QPointF(tri_cx + ts, tri_cy + ts * 0.75),
            ]
        )
    )
    painter.setPen(QPen(QColor("#0f172a"), 1.0))
    painter.drawLine(QPointF(tri_cx, tri_cy - ts * 0.4), QPointF(tri_cx, tri_cy + ts * 0.25))
    painter.drawPoint(QPointF(tri_cx, tri_cy + ts * 0.5))

    # --- Adapter bank ---
    rows = 1 if item.u_height == 1 else 2
    max_per_row = 16 if duplex else 32
    rows = min(4, max(rows, -(-total_ports // max_per_row)))
    per_row = -(-total_ports // rows)
    row_h = inner.height() / rows
    show_labels = row_h >= 22.0

    group_size = 6
    num_groups = -(-per_row // group_size)
    group_gap = 10.0 if duplex else 7.0
    adapter_gap = 3.0 if duplex else 1.8
    zone_left = inner.left() + side_w + 4.0
    zone_right = inner.right() - side_w - 4.0
    avail = zone_right - zone_left
    adapter_w = (avail - (num_groups - 1) * group_gap - (per_row - num_groups) * adapter_gap) / per_row
    adapter_w = max(3.0, min(26.0 if duplex else 13.0, adapter_w))
    used_w = per_row * adapter_w + (num_groups - 1) * group_gap + (per_row - num_groups) * adapter_gap
    start_x = zone_left + max(0.0, (avail - used_w) / 2.0)

    # Recessed adapter plate
    painter.setPen(QPen(QColor("#05070a"), 0.8))
    painter.setBrush(QColor("#11161d"))
    painter.drawRoundedRect(QRectF(start_x - 3.0, inner.top() - 1.0, used_w + 6.0, inner.height() + 2.0), 1.5, 1.5)

    painter.setFont(QFont("Menlo", 5))
    port_num = 0
    for r in range(rows):
        y_base = inner.top() + r * row_h
        if show_labels:
            ay = y_base + 9.5
            ah = min(16.0, row_h - 11.0)
        else:
            ay = y_base + 1.5
            ah = row_h - 3.0
        x = start_x
        for c in range(per_row):
            if port_num >= total_ports:
                break
            if c > 0 and c % group_size == 0:
                x += group_gap
            port_num += 1
            if show_labels:
                painter.setPen(QColor("#cbd5e1"))
                painter.drawText(QRectF(x - 2, y_base + 0.5, adapter_w + 4, 8.5), Qt.AlignmentFlag.AlignCenter, str(port_num))
            _draw_lc_adapter(painter, QRectF(x, ay, adapter_w, ah), duplex=duplex)
            x += adapter_w + adapter_gap


def _draw_cable_manager(painter: QPainter, inner: QRectF, compact: bool) -> None:
    # Dark recessed pass-through slot
    slot = inner.adjusted(2, 2, -2, -2) if compact else inner.adjusted(6, 4, -6, -4)
    painter.setPen(QPen(QColor("#334155"), 0.9))
    painter.setBrush(QColor("#090b0f"))
    painter.drawRoundedRect(slot, 2.0, 2.0)

    # Vertical brush bristles
    step = 2.2 if compact else 2.5
    x = slot.left() + 2
    painter.setPen(QPen(QColor("#27303f"), 0.8))
    while x < slot.right() - 2:
        painter.drawLine(QPointF(x, slot.top() + 1.5), QPointF(x, slot.bottom() - 1.5))
        x += step

    # Horizontal center seam (where upper and lower brushes meet)
    painter.setPen(QPen(QColor("#05070a"), 1.6))
    painter.drawLine(QPointF(slot.left() + 2, slot.center().y()), QPointF(slot.right() - 2, slot.center().y()))

    # Retention finger tabs
    if not compact:
        painter.setPen(QPen(QColor("#475569"), 0.8))
        painter.setBrush(QColor("#1e293b"))
        for frac in (0.15, 0.38, 0.62, 0.85):
            tx = slot.left() + slot.width() * frac
            painter.drawRoundedRect(QRectF(tx - 6, slot.top() - 2, 12, 4.5), 1.0, 1.0)
            painter.drawRoundedRect(QRectF(tx - 6, slot.bottom() - 2.5, 12, 4.5), 1.0, 1.0)


def _draw_server(painter: QPainter, inner: QRectF, u_height: int, compact: bool) -> None:
    if compact:
        bays = 4
        bw = (inner.width() - 10) / bays
        for i in range(bays):
            painter.setPen(QPen(QColor("#475569"), 0.6))
            painter.setBrush(QColor("#11161d"))
            painter.drawRect(QRectF(inner.left() + 6 + i * bw, inner.top() + 1.5, bw - 1.5, inner.height() - 3))
        _draw_led(painter, inner.left() + 3, inner.center().y(), 1.6, QColor("#22c55e"))
        return

    # Left control pod (power button + UID LED + USB)
    pod_w = 34.0
    pod_rect = QRectF(inner.left(), inner.top(), pod_w, inner.height())
    painter.setPen(QPen(QColor("#334155"), 0.8))
    painter.setBrush(QColor("#141920"))
    painter.drawRoundedRect(pod_rect, 2.0, 2.0)

    # Power button
    p_center = QPointF(pod_rect.center().x(), pod_rect.top() + min(13.0, pod_rect.height() * 0.35))
    painter.setPen(QPen(QColor("#22c55e"), 1.3))
    painter.setBrush(QColor("#1e293b"))
    painter.drawEllipse(p_center, 5.0, 5.0)
    _draw_led(painter, pod_rect.center().x() - 7, pod_rect.bottom() - 8, 2.0, QColor("#38bdf8"))
    _draw_led(painter, pod_rect.center().x() + 7, pod_rect.bottom() - 8, 2.0, QColor("#22c55e"))

    # Hot-swap drive bays
    rows = 1 if u_height == 1 else 2
    cols = 6 if u_height == 1 else 6
    bay_area = QRectF(inner.left() + pod_w + 8, inner.top() + 1, inner.width() - pod_w - 52, inner.height() - 2)
    gap = 4.0
    bw = (bay_area.width() - (cols - 1) * gap) / cols
    bh = (bay_area.height() - (rows - 1) * gap) / rows

    for r in range(rows):
        for c in range(cols):
            bx = bay_area.left() + c * (bw + gap)
            by = bay_area.top() + r * (bh + gap)
            caddy = QRectF(bx, by, bw, bh)
            painter.setPen(QPen(QColor("#475569"), 0.8))
            painter.setBrush(QColor("#131820"))
            painter.drawRoundedRect(caddy, 1.5, 1.5)
            # Latch handle on left
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#334155"))
            painter.drawRect(QRectF(bx + 2.5, by + 2.5, 8.0, bh - 5.0))
            painter.setBrush(QColor("#0ea5e9") if (r + c) % 3 == 0 else QColor("#64748b"))
            painter.drawRect(QRectF(bx + 3.5, by + bh * 0.35, 3.0, bh * 0.3))
            # Perforated airflow dots
            painter.setBrush(QColor("#090c10"))
            for vx in range(3):
                for vy in range(2):
                    painter.drawEllipse(
                        QPointF(bx + 17 + vx * 8, by + bh * (0.33 + vy * 0.34)),
                        1.4,
                        1.4,
                    )
            # Activity LED
            _draw_led(painter, caddy.right() - 5, caddy.top() + 5, 1.6, QColor("#22c55e"))

    # Right bezel intake grille
    vent = QRectF(inner.right() - 36, inner.top() + 2, 34, inner.height() - 4)
    painter.setPen(QPen(QColor("#334155"), 0.7))
    painter.setBrush(QColor("#0e1319"))
    painter.drawRoundedRect(vent, 2.0, 2.0)
    painter.setPen(QPen(QColor("#1e293b"), 1.0))
    y = vent.top() + 4
    while y < vent.bottom() - 2:
        painter.drawLine(QPointF(vent.left() + 4, y), QPointF(vent.right() - 4, y))
        y += 4.0


def _draw_dell_server(painter: QPainter, inner: QRectF, is_r760: bool, compact: bool) -> None:
    """Render Dell PowerEdge R360 (1U, 4x 3.5\" LFF) or R760 (2U, 16x 2.5\" SFF)."""
    if compact:
        rows = 2 if is_r760 else 1
        cols = 6 if is_r760 else 4
        bay_l = inner.left() + 5
        bay_w = inner.width() - 10
        bw = bay_w / cols
        bh = (inner.height() - 3) / rows
        for r in range(rows):
            for c in range(cols):
                painter.setPen(QPen(QColor("#334155"), 0.5))
                painter.setBrush(QColor("#0f141b"))
                painter.drawRect(QRectF(bay_l + c * bw, inner.top() + 1.5 + r * bh, bw - 1.2, bh - 1.2))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor("#0284c7"))
                painter.drawRect(QRectF(bay_l + c * bw + 0.8, inner.top() + 2.2 + r * bh, 1.4, max(1.5, bh - 2.6)))
        _draw_led(painter, inner.left() + 2.5, inner.center().y(), 1.5, QColor("#38bdf8"))
        return

    # Left control ear/pod (Dell blue status bar + power + iDRAC)
    left_w = 26.0
    left_pod = QRectF(inner.left(), inner.top(), left_w, inner.height())
    painter.setPen(QPen(QColor("#334155"), 0.8))
    painter.setBrush(QColor("#11161d"))
    painter.drawRoundedRect(left_pod, 2.0, 2.0)

    # Dell blue accent bar on left edge
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#0284c7"))
    painter.drawRect(QRectF(left_pod.left() + 1.5, left_pod.top() + 3.0, 2.5, left_pod.height() - 6.0))

    # Health & iDRAC LEDs
    _draw_led(painter, left_pod.center().x() + 2, left_pod.top() + 9.0, 2.0, QColor("#38bdf8"))
    _draw_led(painter, left_pod.center().x() + 2, left_pod.top() + 18.0, 1.8, QColor("#22c55e"))
    if is_r760:
        # Mini LCD / Quick Sync window on 2U R760
        lcd = QRectF(left_pod.left() + 6.0, left_pod.bottom() - 24.0, left_w - 8.5, 18.0)
        painter.setPen(QPen(QColor("#38bdf8"), 0.7))
        painter.setBrush(QColor("#081624"))
        painter.drawRoundedRect(lcd, 1.5, 1.5)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#38bdf8"))
        painter.drawRect(QRectF(lcd.left() + 2, lcd.top() + 4, lcd.width() - 4, 1.8))
        painter.setBrush(QColor("#94a3b8"))
        painter.drawRect(QRectF(lcd.left() + 2, lcd.top() + 9, lcd.width() * 0.65, 1.5))

    # Right control pod (Power button, USB, VGA, model label)
    right_w = 34.0
    right_pod = QRectF(inner.right() - right_w, inner.top(), right_w, inner.height())
    painter.setPen(QPen(QColor("#334155"), 0.8))
    painter.setBrush(QColor("#11161d"))
    painter.drawRoundedRect(right_pod, 2.0, 2.0)

    # Power button
    p_cy = right_pod.top() + min(12.0, right_pod.height() * 0.34)
    painter.setPen(QPen(QColor("#22c55e"), 1.2))
    painter.setBrush(QColor("#1e293b"))
    painter.drawEllipse(QPointF(right_pod.center().x(), p_cy), 4.2, 4.2)

    # Model badge
    lbl_font = QFont("Menlo", 5)
    lbl_font.setBold(True)
    painter.setFont(lbl_font)
    painter.setPen(QColor("#cbd5e1"))
    painter.drawText(
        QRectF(right_pod.left() + 1, right_pod.bottom() - 12.0, right_w - 2, 10.0),
        Qt.AlignmentFlag.AlignCenter,
        "R760" if is_r760 else "R360",
    )

    if is_r760:
        # USB + VGA ports on right pod
        painter.setPen(QPen(QColor("#475569"), 0.6))
        painter.setBrush(QColor("#070a0e"))
        painter.drawRect(QRectF(right_pod.center().x() - 5, right_pod.center().y() - 3, 10, 4.5))
        painter.setPen(QPen(QColor("#0284c7"), 0.7))
        painter.drawRect(QRectF(right_pod.center().x() - 6, right_pod.center().y() + 5, 12, 6.0))

    # Drive bays area
    bay_area = QRectF(left_pod.right() + 6.0, inner.top() + 1.0, right_pod.left() - left_pod.right() - 12.0, inner.height() - 2.0)
    rows = 2 if is_r760 else 1
    cols = 8 if is_r760 else 4
    gap = 3.5 if is_r760 else 5.0
    bw = (bay_area.width() - (cols - 1) * gap) / cols
    bh = (bay_area.height() - (rows - 1) * gap) / rows

    for r in range(rows):
        for c in range(cols):
            bx = bay_area.left() + c * (bw + gap)
            by = bay_area.top() + r * (bh + gap)
            caddy = QRectF(bx, by, bw, bh)
            painter.setPen(QPen(QColor("#475569"), 0.8))
            painter.setBrush(QColor("#131820"))
            painter.drawRoundedRect(caddy, 1.5, 1.5)

            # Dell signature left release handle + blue latch clip
            handle_w = 7.0 if is_r760 else 10.0
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#27303f"))
            painter.drawRect(QRectF(bx + 2.0, by + 2.0, handle_w, bh - 4.0))
            painter.setBrush(QColor("#0284c7"))
            painter.drawRect(QRectF(bx + 3.0, by + bh * 0.3, max(2.5, handle_w * 0.42), bh * 0.4))

            # Honeycomb / airflow grille
            gx_start = bx + handle_w + 5.0
            gx_end = caddy.right() - 8.0
            if gx_end > gx_start + 4.0:
                painter.setPen(QPen(QColor("#1e293b"), 0.9))
                for k in range(3):
                    gy = by + bh * (0.28 + k * 0.22)
                    painter.drawLine(QPointF(gx_start, gy), QPointF(gx_end, gy))

            # Activity LED
            _draw_led(painter, caddy.right() - 4.2, by + 5.0, 1.4, QColor("#22c55e"))


def _draw_hpe_server(painter: QPainter, inner: QRectF, is_dl380: bool, compact: bool) -> None:
    """Render HPE ProLiant DL380 (2U, 16x 2.5\" SFF) or DL20 (1U, 4x 2.5\" SFF)."""
    hpe_green = QColor("#01a982")

    if compact:
        # HPE emerald green left accent
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(hpe_green)
        painter.drawRect(QRectF(inner.left() + 1, inner.top() + 1.5, 2.5, inner.height() - 3))
        rows = 2 if is_dl380 else 1
        cols = 6 if is_dl380 else 4
        bay_l = inner.left() + 5.5
        bay_w = inner.width() - 9.0
        bw = bay_w / cols
        bh = (inner.height() - 3) / rows
        for r in range(rows):
            for c in range(cols):
                painter.setPen(QPen(QColor("#334155"), 0.5))
                painter.setBrush(QColor("#0f141b"))
                painter.drawRect(QRectF(bay_l + c * bw, inner.top() + 1.5 + r * bh, bw - 1.2, bh - 1.2))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor("#dc2626"))
                painter.drawRect(QRectF(bay_l + c * bw + 0.8, inner.top() + 2.2 + r * bh, 1.4, max(1.5, bh - 2.6)))
        return

    # Left HPE emerald green brand accent bar
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(hpe_green)
    painter.drawRoundedRect(QRectF(inner.left(), inner.top() + 1.0, 4.0, inner.height() - 2.0), 1.0, 1.0)

    # Right control pod (Power, UID, Health LED, USB, HPE model label)
    right_w = 40.0
    right_pod = QRectF(inner.right() - right_w, inner.top(), right_w, inner.height())
    painter.setPen(QPen(QColor("#334155"), 0.8))
    painter.setBrush(QColor("#11161d"))
    painter.drawRoundedRect(right_pod, 2.0, 2.0)

    # Top emerald accent strip on pod
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(hpe_green)
    painter.drawRect(QRectF(right_pod.left() + 2, right_pod.top() + 1.5, right_w - 4, 2.0))

    # Power & UID LEDs
    p_cy = right_pod.top() + min(13.0, right_pod.height() * 0.36)
    painter.setPen(QPen(hpe_green, 1.2))
    painter.setBrush(QColor("#1e293b"))
    painter.drawEllipse(QPointF(right_pod.left() + 12.0, p_cy), 4.0, 4.0)
    _draw_led(painter, right_pod.right() - 10.0, p_cy - 2.5, 1.8, QColor("#38bdf8"))
    _draw_led(painter, right_pod.right() - 10.0, p_cy + 4.5, 1.7, QColor("#22c55e"))

    lbl_font = QFont("Menlo", 5)
    lbl_font.setBold(True)
    painter.setFont(lbl_font)
    painter.setPen(QColor("#e2e8f0"))
    painter.drawText(
        QRectF(right_pod.left() + 1, right_pod.bottom() - 12.0, right_w - 2, 10.0),
        Qt.AlignmentFlag.AlignCenter,
        "DL380" if is_dl380 else "DL20",
    )

    if is_dl380:
        # Universal media / Systems Insight Display strip on right pod
        painter.setPen(QPen(QColor("#475569"), 0.7))
        painter.setBrush(QColor("#0a0e13"))
        painter.drawRect(QRectF(right_pod.left() + 6, right_pod.center().y() + 2, right_w - 12, 10.0))

    # Drive bay region
    work_left = inner.left() + 9.0
    work_right = right_pod.left() - 6.0
    if is_dl380:
        bay_area = QRectF(work_left, inner.top() + 1.0, work_right - work_left, inner.height() - 2.0)
        rows, cols, gap = 2, 8, 3.5
    else:
        # DL20: 4x 2.5" SFF bays on left (~64%), vented optical/airflow grille on right (~36%)
        bay_w = (work_right - work_left) * 0.64
        bay_area = QRectF(work_left, inner.top() + 1.0, bay_w, inner.height() - 2.0)
        rows, cols, gap = 1, 4, 4.0

        vent = QRectF(bay_area.right() + 6.0, inner.top() + 1.5, work_right - bay_area.right() - 6.0, inner.height() - 3.0)
        painter.setPen(QPen(QColor("#334155"), 0.7))
        painter.setBrush(QColor("#0d1218"))
        painter.drawRoundedRect(vent, 1.5, 1.5)
        # Slim optical slot at top + airflow lines
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#05070a"))
        painter.drawRect(QRectF(vent.left() + 6, vent.top() + 4, vent.width() - 12, 3.2))
        painter.setPen(QPen(QColor("#1e293b"), 1.0))
        y = vent.top() + 11.0
        while y < vent.bottom() - 2.5:
            painter.drawLine(QPointF(vent.left() + 5, y), QPointF(vent.right() - 5, y))
            y += 3.8

    bw = (bay_area.width() - (cols - 1) * gap) / cols
    bh = (bay_area.height() - (rows - 1) * gap) / rows

    for r in range(rows):
        for c in range(cols):
            bx = bay_area.left() + c * (bw + gap)
            by = bay_area.top() + r * (bh + gap)
            caddy = QRectF(bx, by, bw, bh)
            painter.setPen(QPen(QColor("#475569"), 0.8))
            painter.setBrush(QColor("#121720"))
            painter.drawRoundedRect(caddy, 1.5, 1.5)

            # HPE Smart Carrier crimson release latch on left
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#27303f"))
            painter.drawRect(QRectF(bx + 2.0, by + 2.0, 6.5, bh - 4.0))
            painter.setBrush(QColor("#dc2626"))
            painter.drawRect(QRectF(bx + 2.8, by + bh * 0.28, 3.2, bh * 0.44))

            # Perforated drive front
            gx_start = bx + 11.0
            gx_end = caddy.right() - 8.5
            if gx_end > gx_start + 3.0:
                painter.setPen(QPen(QColor("#1e293b"), 0.9))
                for k in range(3):
                    gy = by + bh * (0.28 + k * 0.22)
                    painter.drawLine(QPointF(gx_start, gy), QPointF(gx_end, gy))

            # HPE Smart Carrier glowing ring LED
            _draw_led(painter, caddy.right() - 4.5, by + bh * 0.36, 1.5, QColor("#22c55e"))


def _draw_synology_16bay(painter: QPainter, inner: QRectF, compact: bool) -> None:
    """Render a 3U Synology 16-Bay RackStation NAS (4x4 horizontal 3.5\" drive bays)."""
    if compact:
        bw = (inner.width() - 8) / 4
        bh = (inner.height() - 4) / 4
        for r in range(4):
            for c in range(4):
                painter.setPen(QPen(QColor("#334155"), 0.4))
                painter.setBrush(QColor("#0d1117"))
                painter.drawRect(QRectF(inner.left() + 1.5 + c * bw, inner.top() + 2 + r * bh, bw - 1.0, max(1.2, bh - 0.8)))
        _draw_led(painter, inner.right() - 3.5, inner.top() + 4, 1.4, QColor("#38bdf8"))
        return

    # Right narrow status/control column (Synology RackStation signature)
    ctrl_w = 34.0
    ctrl = QRectF(inner.right() - ctrl_w, inner.top(), ctrl_w, inner.height())
    painter.setPen(QPen(QColor("#2d3542"), 0.8))
    painter.setBrush(QColor("#14181f"))
    painter.drawRoundedRect(ctrl, 2.0, 2.0)

    # "SYNOLOGY" vertical/stacked subtle label
    brand_font = QFont("Menlo", 5)
    brand_font.setBold(True)
    painter.setFont(brand_font)
    painter.setPen(QColor("#cbd5e1"))
    painter.drawText(QRectF(ctrl.left() + 1, ctrl.top() + 5, ctrl_w - 2, 10), Qt.AlignmentFlag.AlignCenter, "SYNO")
    painter.setFont(QFont("Menlo", 5))
    painter.setPen(QColor("#94a3b8"))
    painter.drawText(QRectF(ctrl.left() + 1, ctrl.top() + 15, ctrl_w - 2, 10), Qt.AlignmentFlag.AlignCenter, "RS16")

    # Illuminated blue power button
    p_center = QPointF(ctrl.center().x(), ctrl.center().y() - 6.0)
    painter.setPen(QPen(QColor("#38bdf8"), 1.4))
    painter.setBrush(QColor("#0c1926"))
    painter.drawEllipse(p_center, 5.5, 5.5)
    _draw_led(painter, p_center.x(), p_center.y(), 1.8, QColor("#38bdf8"))

    # Status, Alert, Beep-off indicators
    _draw_led(painter, ctrl.center().x() - 6, ctrl.center().y() + 14.0, 1.8, QColor("#22c55e"))
    _draw_led(painter, ctrl.center().x() + 6, ctrl.center().y() + 14.0, 1.6, QColor("#64748b"))

    # Beep mute button
    painter.setPen(QPen(QColor("#475569"), 0.7))
    painter.setBrush(QColor("#1e293b"))
    painter.drawRoundedRect(QRectF(ctrl.center().x() - 6, ctrl.bottom() - 18, 12, 8), 1.5, 1.5)

    # 4 rows x 4 columns = 16 horizontal 3.5" hot-swap trays
    area = QRectF(inner.left() + 2.0, inner.top() + 1.5, ctrl.left() - inner.left() - 8.0, inner.height() - 3.0)
    rows, cols = 4, 4
    gap_x, gap_y = 4.5, 3.5
    bw = (area.width() - (cols - 1) * gap_x) / cols
    bh = (area.height() - (rows - 1) * gap_y) / rows

    for r in range(rows):
        for c in range(cols):
            bx = area.left() + c * (bw + gap_x)
            by = area.top() + r * (bh + gap_y)
            tray = QRectF(bx, by, bw, bh)
            painter.setPen(QPen(QColor("#3f4856"), 0.8))
            painter.setBrush(QColor("#11151c"))
            painter.drawRoundedRect(tray, 1.5, 1.5)

            # Synology left push-button latch + silver lock indicator
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#2b3340"))
            painter.drawRoundedRect(QRectF(bx + 2.5, by + 2.5, 11.0, bh - 5.0), 1.0, 1.0)
            painter.setBrush(QColor("#94a3b8"))
            painter.drawRect(QRectF(bx + 5.0, by + bh * 0.35, 3.0, bh * 0.3))

            # Horizontal airflow slots
            painter.setPen(QPen(QColor("#1f2733"), 1.0))
            for k in range(3):
                gy = by + bh * (0.28 + k * 0.22)
                painter.drawLine(QPointF(bx + 17.5, gy), QPointF(tray.right() - 11.0, gy))

            # Drive health LED (top-right of tray)
            _draw_led(painter, tray.right() - 5.0, by + 5.5, 1.5, QColor("#22c55e"))


def _draw_dahua_nvr(painter: QPainter, inner: QRectF, is_2u: bool, compact: bool) -> None:
    """Render a Dahua 2U (8-HDD) or 1.5U (4-HDD) Network Video Recorder faceplate."""
    dahua_red = QColor("#dc2626")

    if compact:
        # Matte-black NVR body with Dahua red accent bar & status LEDs
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#0c1016"))
        painter.drawRect(QRectF(inner.left() + 1, inner.top() + 1.5, inner.width() - 2, inner.height() - 3))
        painter.setBrush(dahua_red)
        painter.drawRect(QRectF(inner.left() + 1, inner.top() + 1.5, inner.width() - 2, 1.8))
        _draw_led(painter, inner.left() + 5, inner.center().y() + 1, 1.3, QColor("#38bdf8"))
        _draw_led(painter, inner.left() + 10, inner.center().y() + 1, 1.3, QColor("#22c55e"))
        if is_2u:
            # Navigation dial hint on right
            painter.setPen(QPen(QColor("#64748b"), 0.7))
            painter.setBrush(QColor("#1e293b"))
            painter.drawEllipse(QPointF(inner.right() - 8, inner.center().y() + 1), 3.2, 3.2)
        return

    # Glossy recessed black faceplate panel
    panel = inner.adjusted(1.0, 1.0, -1.0, -1.0)
    panel_grad = QLinearGradient(panel.topLeft(), panel.bottomLeft())
    panel_grad.setColorAt(0.0, QColor("#181d25"))
    panel_grad.setColorAt(0.45, QColor("#11151c"))
    panel_grad.setColorAt(1.0, QColor("#0a0d12"))
    painter.setPen(QPen(QColor("#2c3442"), 0.9))
    painter.setBrush(panel_grad)
    painter.drawRoundedRect(panel, 2.5, 2.5)

    # Signature Dahua red top accent line
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(dahua_red)
    painter.drawRect(QRectF(panel.left() + 3.0, panel.top() + 2.0, panel.width() - 6.0, 2.2))

    # Left: DAHUA brand + NVR model text + status LEDs (PWR, NET, HDD, ALM)
    brand_font = QFont("Menlo", 6)
    brand_font.setBold(True)
    painter.setFont(brand_font)
    painter.setPen(QColor("#e2e8f0"))
    painter.drawText(QRectF(panel.left() + 10, panel.top() + 7, 52, 11), Qt.AlignmentFlag.AlignLeft, "DAHUA")
    painter.setFont(QFont("Menlo", 5))
    painter.setPen(dahua_red)
    painter.drawText(
        QRectF(panel.left() + 10, panel.top() + 18, 68, 10),
        Qt.AlignmentFlag.AlignLeft,
        "2U NVR" if is_2u else "1.5U NVR",
    )

    # Status LEDs row
    led_y = panel.bottom() - 10.0
    led_colors = [QColor("#38bdf8"), QColor("#22c55e"), QColor("#22c55e"), QColor("#64748b")]
    for idx, col in enumerate(led_colors):
        _draw_led(painter, panel.left() + 14.0 + idx * 11.0, led_y, 1.7, col)

    # Front USB port + IR receiver window
    usb_x = panel.left() + 68.0
    painter.setPen(QPen(QColor("#475569"), 0.8))
    painter.setBrush(QColor("#05070a"))
    painter.drawRect(QRectF(usb_x, panel.bottom() - 14.0, 14.0, 6.5))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#0284c7"))
    painter.drawRect(QRectF(usb_x + 2.0, panel.bottom() - 12.2, 10.0, 1.8))

    # Horizontal brushed trim & ventilation grille across center
    trim_left = panel.left() + 94.0
    trim_right = panel.right() - (92.0 if is_2u else 52.0)
    mid_y = panel.center().y() + 1.0

    # Sleek center brushed silver/gunmetal bar
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#2b3340"))
    painter.drawRect(QRectF(trim_left, mid_y - 2.0, trim_right - trim_left, 3.5))

    # Subtle HDD bay / airflow grille lines above & below the trim
    painter.setPen(QPen(QColor("#1e2530"), 1.0))
    for offset in (-12.0, -7.5, 6.5, 11.0):
        gy = mid_y + offset
        if panel.top() + 6.0 < gy < panel.bottom() - 4.0:
            painter.drawLine(QPointF(trim_left + 4, gy), QPointF(trim_right - 4, gy))

    if is_2u:
        # 2U NVR: classic circular navigation + OK dial & power/function buttons on the right
        dial_c = QPointF(panel.right() - 46.0, panel.center().y() + 1.0)
        painter.setPen(QPen(QColor("#475569"), 1.1))
        painter.setBrush(QColor("#151b24"))
        painter.drawEllipse(dial_c, 15.0, 15.0)
        painter.setPen(QPen(QColor("#38bdf8"), 0.9))
        painter.setBrush(QColor("#0c1420"))
        painter.drawEllipse(dial_c, 6.2, 6.2)
        # Small directional ticks on dial ring
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#94a3b8"))
        for dx, dy in ((0, -10.5), (0, 10.5), (-10.5, 0), (10.5, 0)):
            painter.drawEllipse(QPointF(dial_c.x() + dx, dial_c.y() + dy), 1.3, 1.3)

        # Function buttons flanking the dial (ESC / FN / REC / Power)
        painter.setPen(QPen(QColor("#475569"), 0.8))
        painter.setBrush(QColor("#1a222e"))
        for by in (dial_c.y() - 9.0, dial_c.y() + 3.0):
            painter.drawRoundedRect(QRectF(panel.right() - 78.0, by, 12.0, 6.0), 1.5, 1.5)
        # Power button far right
        p_c = QPointF(panel.right() - 16.0, dial_c.y())
        painter.setPen(QPen(QColor("#38bdf8"), 1.2))
        painter.setBrush(QColor("#111827"))
        painter.drawEllipse(p_c, 5.0, 5.0)
    else:
        # 1.5U NVR: clean right-side power button + intake vent slots
        p_c = QPointF(panel.right() - 18.0, panel.center().y() + 1.0)
        painter.setPen(QPen(QColor("#38bdf8"), 1.2))
        painter.setBrush(QColor("#111827"))
        painter.drawEllipse(p_c, 5.0, 5.0)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#070a0e"))
        for i in range(3):
            painter.drawRect(QRectF(panel.right() - 44.0 + i * 5.5, panel.top() + 8.0, 2.8, panel.height() - 14.0))


def _draw_storage_array(painter: QPainter, inner: QRectF, u_height: int, compact: bool) -> None:
    rows = max(2, min(4, u_height))
    cols = 6
    if compact:
        bw = (inner.width() - 4) / 4
        bh = (inner.height() - 4) / 2
        for r in range(2):
            for c in range(4):
                painter.setPen(QPen(QColor("#475569"), 0.5))
                painter.setBrush(QColor("#0f172a"))
                painter.drawRect(QRectF(inner.left() + 2 + c * bw, inner.top() + 2 + r * bh, bw - 1.5, bh - 1.5))
        return

    # Left status bar
    bar_w = 24.0
    painter.setPen(QPen(QColor("#334155"), 0.8))
    painter.setBrush(QColor("#11161e"))
    painter.drawRoundedRect(QRectF(inner.left(), inner.top(), bar_w, inner.height()), 2.0, 2.0)
    _draw_led(painter, inner.left() + 12, inner.top() + 14, 2.6, QColor("#22c55e"))
    _draw_led(painter, inner.left() + 12, inner.top() + 28, 2.4, QColor("#38bdf8"))
    _draw_led(painter, inner.left() + 12, inner.top() + 42, 2.2, QColor("#22c55e"))

    # 4x6 = 24 hot-swap drive bays
    area = QRectF(inner.left() + bar_w + 8, inner.top() + 2, inner.width() - bar_w - 10, inner.height() - 4)
    gap = 4.0
    bw = (area.width() - (cols - 1) * gap) / cols
    bh = (area.height() - (rows - 1) * gap) / rows

    for r in range(rows):
        for c in range(cols):
            bx = area.left() + c * (bw + gap)
            by = area.top() + r * (bh + gap)
            caddy = QRectF(bx, by, bw, bh)
            painter.setPen(QPen(QColor("#475569"), 0.8))
            painter.setBrush(QColor("#121720"))
            painter.drawRoundedRect(caddy, 2.0, 2.0)
            # Release handle
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#334155"))
            painter.drawRoundedRect(QRectF(bx + 3, by + 3, 10, bh - 6), 1.2, 1.2)
            # Accent clip
            painter.setBrush(QColor("#0284c7"))
            painter.drawRect(QRectF(bx + 4.5, by + bh * 0.35, 3.5, bh * 0.3))
            # Grille lines
            painter.setPen(QPen(QColor("#1e293b"), 1.0))
            for k in range(3):
                gy = by + bh * (0.28 + k * 0.22)
                painter.drawLine(QPointF(bx + 17, gy), QPointF(caddy.right() - 10, gy))
            # Drive health LED
            _draw_led(painter, caddy.right() - 5, by + 6, 1.7, QColor("#22c55e"))


def _draw_pdu(painter: QPainter, inner: QRectF, compact: bool) -> None:
    if compact:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#ef4444"))
        painter.drawRect(QRectF(inner.left() + 2, inner.top() + 2, 5, inner.height() - 4))
        for i in range(6):
            painter.setBrush(QColor("#090c10"))
            painter.drawRect(QRectF(inner.left() + 10 + i * 7, inner.top() + 2, 5, inner.height() - 4))
        return

    # Illuminated red breaker switch
    sw_rect = QRectF(inner.left() + 4, inner.center().y() - 9, 20, 18)
    painter.setPen(QPen(QColor("#475569"), 1.0))
    painter.setBrush(QColor("#0f172a"))
    painter.drawRoundedRect(sw_rect, 2.0, 2.0)
    painter.setBrush(QColor("#dc2626"))
    painter.drawRoundedRect(sw_rect.adjusted(3, 3, -3, -3), 1.5, 1.5)

    # Digital ammeter readout
    disp = QRectF(inner.left() + 34, inner.center().y() - 9, 44, 18)
    painter.setPen(QPen(QColor("#334155"), 0.9))
    painter.setBrush(QColor("#090b0e"))
    painter.drawRoundedRect(disp, 2.0, 2.0)
    painter.setPen(QColor("#ef4444"))
    font = QFont("Menlo", 8)
    font.setBold(True)
    painter.setFont(font)
    painter.drawText(disp, Qt.AlignmentFlag.AlignCenter, "12.4A")

    # 8 power outlets
    outlets = 8
    start_x = inner.left() + 92
    avail_w = inner.right() - start_x - 6
    step = avail_w / outlets
    for i in range(outlets):
        ox = start_x + i * step + 3
        oy = inner.center().y() - 9
        o_rect = QRectF(ox, oy, min(26.0, step - 8), 18)
        painter.setPen(QPen(QColor("#475569"), 0.8))
        painter.setBrush(QColor("#0b0f14"))
        painter.drawRoundedRect(o_rect, 2.0, 2.0)
        # 3-prong IEC C13 / NEMA slots
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#64748b"))
        cx = o_rect.center().x()
        cy = o_rect.center().y()
        painter.drawRect(QRectF(cx - 1.0, cy - 5.5, 2.0, 4.5))
        painter.drawRect(QRectF(cx - 5.5, cy + 1.0, 2.2, 4.5))
        painter.drawRect(QRectF(cx + 3.3, cy + 1.0, 2.2, 4.5))


def _draw_ups(painter: QPainter, inner: QRectF, compact: bool) -> None:
    if compact:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#0284c7"))
        painter.drawRect(QRectF(inner.left() + 4, inner.top() + 2, 18, inner.height() - 4))
        painter.setBrush(QColor("#090d12"))
        painter.drawRect(QRectF(inner.left() + 26, inner.top() + 2, inner.width() - 28, inner.height() - 4))
        return

    # Left beveled control bezel + Power button
    p_btn = QPointF(inner.left() + 22, inner.center().y() - 10)
    painter.setPen(QPen(QColor("#22c55e"), 1.5))
    painter.setBrush(QColor("#141a22"))
    painter.drawEllipse(p_btn, 8.5, 8.5)
    _draw_led(painter, inner.left() + 14, inner.center().y() + 14, 2.4, QColor("#22c55e"))
    _draw_led(painter, inner.left() + 28, inner.center().y() + 14, 2.4, QColor("#38bdf8"))

    # Large backlit LCD screen
    lcd = QRectF(inner.left() + 50, inner.top() + 10, 146, inner.height() - 20)
    painter.setPen(QPen(QColor("#475569"), 1.2))
    lcd_grad = QLinearGradient(lcd.topLeft(), lcd.bottomLeft())
    lcd_grad.setColorAt(0.0, QColor("#0c4a6e"))
    lcd_grad.setColorAt(1.0, QColor("#082f49"))
    painter.setBrush(lcd_grad)
    painter.drawRoundedRect(lcd, 4.0, 4.0)

    painter.setPen(QColor("#e0f2fe"))
    font = QFont("Menlo", 8)
    font.setBold(True)
    painter.setFont(font)
    painter.drawText(
        QRectF(lcd.left() + 8, lcd.top() + 5, lcd.width() - 16, 16),
        Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
        "ONLINE  120V  60Hz",
    )

    # Battery & Load bar graphs inside LCD
    bar_y1 = lcd.top() + 26
    bar_y2 = lcd.top() + 38
    small_font = QFont("Menlo", 6)
    painter.setFont(small_font)
    painter.setPen(QColor("#7dd3fc"))
    painter.drawText(QRectF(lcd.left() + 8, bar_y1 - 2, 34, 10), Qt.AlignmentFlag.AlignLeft, "BATT")
    painter.drawText(QRectF(lcd.left() + 8, bar_y2 - 2, 34, 10), Qt.AlignmentFlag.AlignLeft, "LOAD")
    for seg in range(8):
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#38bdf8"))
        painter.drawRect(QRectF(lcd.left() + 44 + seg * 11, bar_y1, 8, 6))
        painter.setBrush(QColor("#22c55e") if seg < 4 else QColor("#0f293d"))
        painter.drawRect(QRectF(lcd.left() + 44 + seg * 11, bar_y2, 8, 6))

    # Right louvered intake grille
    grille = QRectF(inner.left() + 216, inner.top() + 6, inner.right() - (inner.left() + 220), inner.height() - 12)
    painter.setPen(QPen(QColor("#334155"), 0.8))
    painter.setBrush(QColor("#10151c"))
    painter.drawRoundedRect(grille, 3.0, 3.0)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#070a0e"))
    cols = 14
    cw = (grille.width() - 12) / cols
    for c in range(cols):
        painter.drawRoundedRect(QRectF(grille.left() + 6 + c * cw, grille.top() + 5, cw - 3.5, grille.height() - 10), 1.5, 1.5)


def _draw_shelf(painter: QPainter, inner: QRectF, compact: bool) -> None:
    # Recessed tray + ventilated cutouts
    deck = inner.adjusted(2, 2, -2, -6) if not compact else inner.adjusted(1, 1, -1, -3)
    painter.setPen(QPen(QColor("#475569"), 0.8))
    painter.setBrush(QColor("#11151b"))
    painter.drawRect(deck)
    if not compact:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#06080b"))
        slots = 18
        sw = (deck.width() - 16) / slots
        for i in range(slots):
            painter.drawRoundedRect(QRectF(deck.left() + 8 + i * sw, deck.top() + 5, sw - 5, deck.height() - 10), 2.0, 2.0)
    # Front lip
    lip = QRectF(inner.left(), inner.bottom() - (3 if compact else 6), inner.width(), 3 if compact else 6)
    painter.setPen(QPen(QColor("#64748b"), 0.7))
    painter.setBrush(QColor("#334155"))
    painter.drawRect(lip)


def _draw_blanking(painter: QPainter, inner: QRectF, compact: bool) -> None:
    # Subtle embossed horizontal ribs
    painter.setPen(QPen(QColor(255, 255, 255, 18), 1.0))
    step = 6.0 if compact else 10.0
    y = inner.top() + step
    while y < inner.bottom() - 4:
        painter.drawLine(QPointF(inner.left() + 8, y), QPointF(inner.right() - 8, y))
        painter.setPen(QPen(QColor(0, 0, 0, 65), 1.0))
        painter.drawLine(QPointF(inner.left() + 8, y + 1.2), QPointF(inner.right() - 8, y + 1.2))
        painter.setPen(QPen(QColor(255, 255, 255, 18), 1.0))
        y += step


def _draw_generic(painter: QPainter, inner: QRectF, compact: bool) -> None:
    if compact:
        _draw_led(painter, inner.left() + 4, inner.center().y(), 1.6, QColor("#22c55e"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#0f172a"))
        painter.drawRect(QRectF(inner.left() + 10, inner.top() + 2, inner.width() - 12, inner.height() - 4))
        return

    # Power button + status LEDs
    painter.setPen(QPen(QColor("#22c55e"), 1.2))
    painter.setBrush(QColor("#1e293b"))
    painter.drawEllipse(QPointF(inner.left() + 14, inner.center().y()), 5.5, 5.5)
    _draw_led(painter, inner.left() + 30, inner.center().y() - 4, 2.0, QColor("#22c55e"))
    _draw_led(painter, inner.left() + 30, inner.center().y() + 4, 2.0, QColor("#38bdf8"))

    # Vent slots on right
    vx = inner.right() - 120
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#0b0f14"))
    for i in range(16):
        painter.drawRoundedRect(QRectF(vx + i * 7.2, inner.top() + 5, 3.8, inner.height() - 10), 1.4, 1.4)


def _draw_unit_overlay_badges(painter: QPainter, body_rect: QRectF, unit: InstalledUnit) -> None:
    """Draw a legible, non-intrusive hostname/IP label plate and rear-mount badge."""
    title = unit.hostname.strip()
    subtitle = unit.ip_address.strip()
    if title and subtitle:
        label_text = f"{title}  •  {subtitle}"
    else:
        label_text = title or subtitle

    if label_text:
        font = QFont("Inter", 8)
        font.setBold(True)
        painter.setFont(font)
        fm = painter.fontMetrics()
        text_w = min(body_rect.width() - 78, fm.horizontalAdvance(label_text) + 14)
        badge_h = 16.0
        badge_rect = QRectF(
            body_rect.center().x() - text_w / 2.0,
            body_rect.bottom() - badge_h - 3.0 if unit.u_height > 1 else body_rect.center().y() - badge_h / 2.0,
            text_w,
            badge_h,
        )

        painter.setPen(QPen(QColor(148, 163, 184, 110), 0.8))
        painter.setBrush(QColor(11, 15, 23, 205))
        painter.drawRoundedRect(badge_rect, 4.0, 4.0)

        painter.setPen(QColor("#f1f5f9"))
        elided = fm.elidedText(label_text, Qt.TextElideMode.ElideRight, int(text_w - 10))
        painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, elided)

    if unit.mounting in ("Rear", "Both"):
        tag = "REAR" if unit.mounting == "Rear" else "F+R"
        tag_font = QFont("Menlo", 7)
        tag_font.setBold(True)
        painter.setFont(tag_font)
        tag_rect = QRectF(body_rect.right() - 40, body_rect.top() + 3.0, 34.0, 14.0)
        bg = QColor(217, 119, 6, 225) if unit.mounting == "Rear" else QColor(14, 116, 144, 220)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(bg)
        painter.drawRoundedRect(tag_rect, 3.0, 3.0)
        painter.setPen(QColor("#ffffff"))
        painter.drawText(tag_rect, Qt.AlignmentFlag.AlignCenter, tag)


def render_equipment_icon(template: EquipmentTemplate, width: int = 56, height: int = 24) -> QPixmap:
    """Create a crisp miniature hardware preview pixmap for the sidebar library."""
    pixmap = QPixmap(width, height)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    # Proportionally size height for 1U..4U inside the icon box
    h_frac = min(1.0, 0.55 + 0.15 * (template.u_height - 1))
    draw_h = max(12.0, height * h_frac)
    y_off = (height - draw_h) / 2.0
    draw_hardware_unit(
        painter,
        QRectF(1.0, y_off, width - 2.0, draw_h),
        template,
        selected=False,
        compact_icon=True,
    )
    painter.end()
    return pixmap


class GhostPreviewItem(QGraphicsRectItem):
    """Live green/red snapping ghost overlay during drag-and-drop."""

    def __init__(self) -> None:
        super().__init__()
        self._valid: bool = True
        self._label: str = ""
        self.setZValue(100)
        self.setVisible(False)

    def update_preview(self, rect: QRectF, valid: bool, label: str) -> None:
        self.setRect(rect)
        self._valid = valid
        self._label = label
        self.setVisible(True)
        self.update()

    def paint(self, painter: QPainter, option, widget=None) -> None:
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = self.rect()

        if self._valid:
            fill = QColor(34, 197, 94, 70)
            border = QColor("#22c55e")
            text_bg = QColor(20, 83, 45, 225)
            text_col = QColor("#dcfce7")
        else:
            fill = QColor(239, 68, 68, 82)
            border = QColor("#ef4444")
            text_bg = QColor(127, 29, 29, 230)
            text_col = QColor("#fee2e2")

        painter.setBrush(fill)
        pen = QPen(border, 2.2, Qt.PenStyle.DashLine)
        painter.setPen(pen)
        painter.drawRoundedRect(rect.adjusted(1.5, 1.5, -1.5, -1.5), 3.0, 3.0)

        if self._label:
            font = QFont("Inter", 9)
            font.setBold(True)
            painter.setFont(font)
            fm = painter.fontMetrics()
            tw = fm.horizontalAdvance(self._label) + 18
            th = 20.0
            pill = QRectF(rect.center().x() - tw / 2, rect.center().y() - th / 2, tw, th)
            painter.setPen(QPen(border, 1.0))
            painter.setBrush(text_bg)
            painter.drawRoundedRect(pill, 5.0, 5.0)
            painter.setPen(text_col)
            painter.drawText(pill, Qt.AlignmentFlag.AlignCenter, self._label)

        painter.restore()


class RackUnitItem(QGraphicsItem):
    """Interactive graphics item representing an installed rack unit."""

    def __init__(self, unit: InstalledUnit, rack_scene: "RackScene") -> None:
        super().__init__()
        self.unit = unit
        self._rack_scene = rack_scene
        self._dragging = False
        self._drag_start_scene_y = 0.0
        self._drag_grab_offset_y = 0.0
        self._candidate_u: Optional[int] = None

        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)
        self.setAcceptHoverEvents(True)
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setZValue(20)
        self.sync_geometry()

    def sync_geometry(self) -> None:
        self.prepareGeometryChange()
        top_y = self._rack_scene.unit_top_y(self.unit.start_u, self.unit.u_height)
        self.setPos(RACK_LEFT_X, top_y)
        self._update_tooltip()
        self.update()

    def _update_tooltip(self) -> None:
        u_label = self._rack_scene.rack.display_u_range(self.unit)
        lines = [
            f"<b>{self.unit.display_title()}</b> ({self.unit.name})",
            f"Position: {u_label} ({self.unit.u_height}U) • {self.unit.mounting} Mount",
            f"Power: {self.unit.power_watts:.0f} W  |  Weight: {self.unit.weight_kg:.1f} kg  |  Depth: {self.unit.depth_mm} mm",
        ]
        if self.unit.ip_address:
            lines.append(f"IP: {self.unit.ip_address}")
        if self.unit.notes:
            lines.append(f"Notes: {self.unit.notes}")
        self.setToolTip("<br>".join(lines))

    def boundingRect(self) -> QRectF:
        return QRectF(0.0, 0.0, UNIT_WIDTH, self.unit.u_height * U_HEIGHT)

    def paint(self, painter: QPainter, option, widget=None) -> None:
        if self._dragging:
            painter.setOpacity(0.38)
        draw_hardware_unit(
            painter,
            self.boundingRect(),
            self.unit,
            selected=self.isSelected(),
            compact_icon=False,
        )

    def mousePressEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_start_scene_y = event.scenePos().y()
            self._drag_grab_offset_y = event.scenePos().y() - self.scenePos().y()
            self._dragging = False
            self._candidate_u = self.unit.start_u
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        if event.buttons() & Qt.MouseButton.LeftButton:
            if not self._dragging and abs(event.scenePos().y() - self._drag_start_scene_y) >= 4.0:
                self._dragging = True
                self.update()
            if self._dragging:
                desired_top_y = event.scenePos().y() - self._drag_grab_offset_y
                cand_u = self._rack_scene.top_y_to_start_u(desired_top_y, self.unit.u_height)
                self._candidate_u = cand_u
                self._rack_scene.show_ghost(
                    start_u=cand_u,
                    u_height=self.unit.u_height,
                    ignore_instance_id=self.unit.instance_id,
                    unit_name=self.unit.display_title(),
                )
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        if self._dragging:
            self._dragging = False
            self._rack_scene.hide_ghost()
            self.update()
            if self._candidate_u is not None and self._candidate_u != self.unit.start_u:
                if self._rack_scene.rack.can_place(
                    self._candidate_u,
                    self.unit.u_height,
                    ignore_instance_id=self.unit.instance_id,
                ):
                    self._rack_scene.unit_move_requested.emit(
                        self.unit.instance_id,
                        self.unit.start_u,
                        self._candidate_u,
                    )
            self._candidate_u = None
        super().mouseReleaseEvent(event)

    def contextMenuEvent(self, event: QGraphicsSceneContextMenuEvent) -> None:
        self._rack_scene.clearSelection()
        self.setSelected(True)
        menu = QMenu()
        act_up = menu.addAction("Move Up 1U")
        act_down = menu.addAction("Move Down 1U")
        menu.addSeparator()
        act_flip = menu.addAction("Toggle Front / Rear Mount")
        act_dup = menu.addAction("Duplicate Unit")
        menu.addSeparator()
        act_del = menu.addAction("Delete Unit")

        can_up = self._rack_scene.rack.can_place(
            self.unit.start_u + 1, self.unit.u_height, ignore_instance_id=self.unit.instance_id
        )
        can_down = self._rack_scene.rack.can_place(
            self.unit.start_u - 1, self.unit.u_height, ignore_instance_id=self.unit.instance_id
        )
        act_up.setEnabled(can_up)
        act_down.setEnabled(can_down)

        chosen = menu.exec(event.screenPos())
        if chosen == act_up:
            self._rack_scene.unit_move_requested.emit(
                self.unit.instance_id, self.unit.start_u, self.unit.start_u + 1
            )
        elif chosen == act_down:
            self._rack_scene.unit_move_requested.emit(
                self.unit.instance_id, self.unit.start_u, self.unit.start_u - 1
            )
        elif chosen == act_flip:
            self._rack_scene.unit_toggle_mount_requested.emit(self.unit.instance_id)
        elif chosen == act_dup:
            self._rack_scene.unit_duplicate_requested.emit(self.unit.instance_id)
        elif chosen == act_del:
            self._rack_scene.unit_delete_requested.emit(self.unit.instance_id)


class RackScene(QGraphicsScene):
    """QGraphicsScene managing the 19-inch rack enclosure, grid, units, and ghost overlay."""

    unit_selected = Signal(object)  # Optional[str] instance_id
    unit_drop_requested = Signal(str, int)  # template_id, start_u
    unit_move_requested = Signal(str, int, int)  # instance_id, old_u, new_u
    unit_delete_requested = Signal(str)  # instance_id
    unit_duplicate_requested = Signal(str)  # instance_id
    unit_toggle_mount_requested = Signal(str)  # instance_id

    def __init__(self, rack: Rack, dark_mode: bool = True) -> None:
        super().__init__()
        self.rack = rack
        self.dark_mode = dark_mode
        self._unit_items: Dict[str, RackUnitItem] = {}
        self._ghost = GhostPreviewItem()
        self.addItem(self._ghost)

        self.selectionChanged.connect(self._on_selection_changed)
        self.rebuild()

    def set_theme(self, dark_mode: bool) -> None:
        self.dark_mode = dark_mode
        self.update()

    def set_rack(self, rack: Rack) -> None:
        self.rack = rack
        self.rebuild()

    def rack_inner_height(self) -> float:
        return self.rack.total_u * U_HEIGHT

    def cabinet_rect(self) -> QRectF:
        left = SCENE_MARGIN
        top = SCENE_MARGIN
        width = 2 * (FRAME_BORDER + LABEL_STRIP_WIDTH) + UNIT_WIDTH
        height = HEADER_HEIGHT + self.rack_inner_height() + FOOTER_HEIGHT
        return QRectF(left, top, width, height)

    def unit_top_y(self, start_u: int, u_height: int) -> float:
        end_u = start_u + u_height - 1
        return RACK_TOP_Y + (self.rack.total_u - end_u) * U_HEIGHT

    def top_y_to_start_u(self, top_y: float, u_height: int) -> int:
        slot_from_top = round((top_y - RACK_TOP_Y) / U_HEIGHT)
        end_u = self.rack.total_u - slot_from_top
        start_u = end_u - u_height + 1
        # Allow slightly out-of-bounds values so ghost turns red clearly
        min_u = 1 - u_height + 1
        max_u = self.rack.total_u
        return max(min_u, min(max_u, start_u))

    def center_y_to_start_u(self, center_y: float, u_height: int) -> int:
        desired_top = center_y - (u_height * U_HEIGHT) / 2.0
        return self.top_y_to_start_u(desired_top, u_height)

    def rebuild(self, preserve_selection_id: Optional[str] = None) -> None:
        if preserve_selection_id is None:
            preserve_selection_id = self.selected_instance_id()

        for item in list(self._unit_items.values()):
            self.removeItem(item)
        self._unit_items.clear()

        cab = self.cabinet_rect()
        self.setSceneRect(
            0.0,
            0.0,
            cab.right() + SCENE_MARGIN,
            cab.bottom() + SCENE_MARGIN,
        )

        for unit in self.rack.units:
            gitem = RackUnitItem(unit, self)
            self.addItem(gitem)
            self._unit_items[unit.instance_id] = gitem
            if preserve_selection_id and unit.instance_id == preserve_selection_id:
                gitem.setSelected(True)

        self.hide_ghost()
        self.update()

    def refresh_unit(self, instance_id: str) -> None:
        item = self._unit_items.get(instance_id)
        if item is not None:
            item.sync_geometry()

    def selected_instance_id(self) -> Optional[str]:
        for item in self.selectedItems():
            if isinstance(item, RackUnitItem):
                return item.unit.instance_id
        return None

    def select_unit(self, instance_id: Optional[str]) -> None:
        self.clearSelection()
        if instance_id and instance_id in self._unit_items:
            self._unit_items[instance_id].setSelected(True)

    def _on_selection_changed(self) -> None:
        self.unit_selected.emit(self.selected_instance_id())

    def show_ghost(
        self,
        start_u: int,
        u_height: int,
        ignore_instance_id: Optional[str] = None,
        unit_name: str = "",
    ) -> bool:
        valid = self.rack.can_place(start_u, u_height, ignore_instance_id=ignore_instance_id)
        top_y = self.unit_top_y(start_u, u_height)
        rect = QRectF(RACK_LEFT_X, top_y, UNIT_WIDTH, u_height * U_HEIGHT)

        if valid:
            a = self.rack.display_slot_number(start_u)
            b = self.rack.display_slot_number(start_u + u_height - 1)
            lo, hi = min(a, b), max(a, b)
            u_txt = f"U{lo}" if lo == hi else f"U{lo}–U{hi}"
            label = f"{unit_name}  →  {u_txt}" if unit_name else f"Place at {u_txt}"
        else:
            if start_u < 1 or (start_u + u_height - 1) > self.rack.total_u:
                label = "OUT OF BOUNDS"
            else:
                label = "COLLISION — SLOT OCCUPIED"

        self._ghost.update_preview(rect, valid, label)
        return valid

    def hide_ghost(self) -> None:
        self._ghost.setVisible(False)

    def drawBackground(self, painter: QPainter, rect: QRectF) -> None:
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        # Workspace backdrop
        bg_color = QColor("#0d1117") if self.dark_mode else QColor("#eef2f6")
        painter.fillRect(rect, bg_color)

        # Subtle dot grid in workspace background
        dot_color = QColor(148, 163, 184, 22) if self.dark_mode else QColor(100, 116, 139, 32)
        painter.setPen(QPen(dot_color, 1.2))
        grid_step = 24
        left_g = int(rect.left()) - (int(rect.left()) % grid_step)
        top_g = int(rect.top()) - (int(rect.top()) % grid_step)
        for gx in range(left_g, int(rect.right()) + grid_step, grid_step):
            for gy in range(top_g, int(rect.bottom()) + grid_step, grid_step):
                painter.drawPoint(gx, gy)

        cab = self.cabinet_rect()

        # Cabinet drop shadow
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(0, 0, 0, 90 if self.dark_mode else 40))
        painter.drawRoundedRect(cab.translated(5, 7), 8.0, 8.0)

        # Outer 19-inch steel cabinet shell
        shell_grad = QLinearGradient(cab.topLeft(), cab.topRight())
        if self.dark_mode:
            shell_grad.setColorAt(0.0, QColor("#1f2630"))
            shell_grad.setColorAt(0.5, QColor("#161c24"))
            shell_grad.setColorAt(1.0, QColor("#1f2630"))
            shell_border = QColor("#334155")
        else:
            shell_grad.setColorAt(0.0, QColor("#334155"))
            shell_grad.setColorAt(0.5, QColor("#1e293b"))
            shell_grad.setColorAt(1.0, QColor("#334155"))
            shell_border = QColor("#475569")

        painter.setPen(QPen(shell_border, 1.5))
        painter.setBrush(shell_grad)
        painter.drawRoundedRect(cab, 7.0, 7.0)

        # Top cabinet header bar (rack title + size)
        header_rect = QRectF(cab.left() + 14, cab.top() + 5, cab.width() - 28, HEADER_HEIGHT - 10)
        painter.setPen(QColor("#e2e8f0"))
        title_font = QFont("Inter", 10)
        title_font.setBold(True)
        painter.setFont(title_font)
        painter.drawText(
            header_rect,
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            f"19\" RACK  —  {self.rack.name}",
        )
        sub_font = QFont("Menlo", 8)
        painter.setFont(sub_font)
        painter.setPen(QColor("#38bdf8"))
        numbering_tag = "TOP→DOWN" if self.rack.numbering_top_down else "BOTTOM→UP"
        painter.drawText(
            header_rect,
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
            f"{self.rack.total_u}U  •  {numbering_tag}",
        )

        # Interior dark rack cavity
        cavity = QRectF(
            RACK_LEFT_X + EAR_WIDTH,
            RACK_TOP_Y,
            INNER_WIDTH,
            self.rack_inner_height(),
        )
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#090c11"))
        painter.drawRect(cavity)

        # Left and Right U-number label strips
        left_label_col = QRectF(RACK_LEFT_X - LABEL_STRIP_WIDTH, RACK_TOP_Y, LABEL_STRIP_WIDTH, self.rack_inner_height())
        right_label_col = QRectF(RACK_LEFT_X + UNIT_WIDTH, RACK_TOP_Y, LABEL_STRIP_WIDTH, self.rack_inner_height())
        painter.setBrush(QColor("#141a22"))
        painter.drawRect(left_label_col)
        painter.drawRect(right_label_col)

        # Left and Right vertical steel mounting rails (with EIA-310 cage-nut holes)
        left_rail = QRectF(RACK_LEFT_X, RACK_TOP_Y, EAR_WIDTH, self.rack_inner_height())
        right_rail = QRectF(RACK_LEFT_X + UNIT_WIDTH - EAR_WIDTH, RACK_TOP_Y, EAR_WIDTH, self.rack_inner_height())
        rail_grad = QLinearGradient(left_rail.topLeft(), left_rail.topRight())
        rail_grad.setColorAt(0.0, QColor("#3b4756"))
        rail_grad.setColorAt(0.5, QColor("#2a3340"))
        rail_grad.setColorAt(1.0, QColor("#1f2732"))
        painter.setPen(QPen(QColor("#475569"), 0.8))
        painter.setBrush(rail_grad)
        painter.drawRect(left_rail)
        painter.drawRect(right_rail)

        # Draw each U slot: horizontal dashed dividers, U-labels, and 3 cage-nut perforations per U
        u_font = QFont("Menlo", 8)
        u_font.setBold(True)
        painter.setFont(u_font)

        dash_pen = QPen(QColor(148, 163, 184, 52), 0.9, Qt.PenStyle.DashLine)
        rail_tick_pen = QPen(QColor("#64748b"), 0.8)

        for internal_u in range(1, self.rack.total_u + 1):
            y_top = RACK_TOP_Y + (self.rack.total_u - internal_u) * U_HEIGHT
            display_u = self.rack.display_slot_number(internal_u)

            # Alternating faint slot shading inside cavity for effortless row tracking
            if internal_u % 2 == 0:
                painter.fillRect(
                    QRectF(cavity.left(), y_top, cavity.width(), U_HEIGHT),
                    QColor(255, 255, 255, 6),
                )

            # Horizontal dashed slot divider
            if internal_u < self.rack.total_u:
                painter.setPen(dash_pen)
                painter.drawLine(QPointF(cavity.left(), y_top), QPointF(cavity.right(), y_top))
                painter.setPen(rail_tick_pen)
                painter.drawLine(QPointF(left_label_col.left() + 2, y_top), QPointF(left_rail.right(), y_top))
                painter.drawLine(QPointF(right_rail.left(), y_top), QPointF(right_label_col.right() - 2, y_top))

            # U-number markers on left & right rails
            painter.setPen(QColor("#94a3b8") if display_u % 5 != 0 else QColor("#38bdf8"))
            painter.drawText(
                QRectF(left_label_col.left(), y_top, LABEL_STRIP_WIDTH - 2, U_HEIGHT),
                Qt.AlignmentFlag.AlignCenter,
                f"{display_u}U",
            )
            painter.drawText(
                QRectF(right_label_col.left() + 2, y_top, LABEL_STRIP_WIDTH - 2, U_HEIGHT),
                Qt.AlignmentFlag.AlignCenter,
                f"{display_u}U",
            )

            # 3 square EIA-310 cage-nut mounting holes per U on both rails
            painter.setPen(QPen(QColor("#11161d"), 0.7))
            painter.setBrush(QColor("#0a0e14"))
            for hole_frac in (0.20, 0.50, 0.80):
                hy = y_top + U_HEIGHT * hole_frac
                painter.drawRect(QRectF(left_rail.center().x() - 2.6, hy - 2.4, 5.2, 4.8))
                painter.drawRect(QRectF(right_rail.center().x() - 2.6, hy - 2.4, 5.2, 4.8))

        # Cabinet bottom leveling feet
        foot_w = 34.0
        foot_h = 8.0
        painter.setPen(QPen(QColor("#334155"), 1.0))
        painter.setBrush(QColor("#11161d"))
        painter.drawRoundedRect(QRectF(cab.left() + 26, cab.bottom() - 2, foot_w, foot_h), 2.0, 2.0)
        painter.drawRoundedRect(QRectF(cab.right() - 26 - foot_w, cab.bottom() - 2, foot_w, foot_h), 2.0, 2.0)

        painter.restore()


class RackCanvasView(QGraphicsView):
    """Interactive QGraphicsView supporting drag-and-drop, zoom, and Delete shortcut."""

    zoom_changed = Signal(float)

    def __init__(self, scene: RackScene, template_lookup) -> None:
        super().__init__(scene)
        self._rack_scene = scene
        self._template_lookup = template_lookup
        self._zoom = 1.0

        self.setAcceptDrops(True)
        self.setRenderHints(
            QPainter.RenderHint.Antialiasing
            | QPainter.RenderHint.SmoothPixmapTransform
            | QPainter.RenderHint.TextAntialiasing
        )
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.FullViewportUpdate)
        self.setDragMode(QGraphicsView.DragMode.NoDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    @property
    def zoom_factor(self) -> float:
        return self._zoom

    def set_zoom(self, factor: float) -> None:
        factor = max(0.35, min(2.5, factor))
        self.resetTransform()
        self.scale(factor, factor)
        self._zoom = factor
        self.zoom_changed.emit(self._zoom)

    def zoom_in(self) -> None:
        self.set_zoom(self._zoom * 1.15)

    def zoom_out(self) -> None:
        self.set_zoom(self._zoom / 1.15)

    def fit_rack_in_view(self) -> None:
        cab = self._rack_scene.cabinet_rect().adjusted(-20, -20, 20, 20)
        self.fitInView(cab, Qt.AspectRatioMode.KeepAspectRatio)
        self._zoom = self.transform().m11()
        self.zoom_changed.emit(self._zoom)

    def wheelEvent(self, event: QWheelEvent) -> None:
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            delta = event.angleDelta().y()
            if delta > 0:
                self.zoom_in()
            elif delta < 0:
                self.zoom_out()
            event.accept()
            return
        super().wheelEvent(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            selected_id = self._rack_scene.selected_instance_id()
            if selected_id:
                self._rack_scene.unit_delete_requested.emit(selected_id)
                event.accept()
                return
        super().keyPressEvent(event)

    def _template_from_mime(self, mime_data) -> Optional[EquipmentTemplate]:
        if not mime_data or not mime_data.hasFormat(MIME_EQUIPMENT_TEMPLATE):
            return None
        tid = bytes(mime_data.data(MIME_EQUIPMENT_TEMPLATE)).decode("utf-8", errors="ignore").strip()
        if not tid:
            return None
        return self._template_lookup(tid)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        tmpl = self._template_from_mime(event.mimeData())
        if tmpl is not None:
            event.acceptProposedAction()
            scene_pos = self.mapToScene(event.position().toPoint())
            start_u = self._rack_scene.center_y_to_start_u(scene_pos.y(), tmpl.u_height)
            self._rack_scene.show_ghost(start_u, tmpl.u_height, unit_name=tmpl.name)
        else:
            event.ignore()

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:
        tmpl = self._template_from_mime(event.mimeData())
        if tmpl is not None:
            scene_pos = self.mapToScene(event.position().toPoint())
            start_u = self._rack_scene.center_y_to_start_u(scene_pos.y(), tmpl.u_height)
            valid = self._rack_scene.show_ghost(start_u, tmpl.u_height, unit_name=tmpl.name)
            if valid:
                event.acceptProposedAction()
            else:
                event.accept()
        else:
            event.ignore()

    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:
        self._rack_scene.hide_ghost()
        super().dragLeaveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        tmpl = self._template_from_mime(event.mimeData())
        self._rack_scene.hide_ghost()
        if tmpl is None:
            event.ignore()
            return

        scene_pos = self.mapToScene(event.position().toPoint())
        start_u = self._rack_scene.center_y_to_start_u(scene_pos.y(), tmpl.u_height)
        if self._rack_scene.rack.can_place(start_u, tmpl.u_height):
            self._rack_scene.unit_drop_requested.emit(tmpl.template_id, start_u)
            event.acceptProposedAction()
        else:
            event.ignore()
