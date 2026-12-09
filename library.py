"""Built-in network/server equipment catalog and custom template management."""

from __future__ import annotations

import uuid
from typing import Dict, List, Optional, Tuple

from models import EquipmentTemplate, Rack


CATEGORIES: List[str] = [
    "MikroTik",
    "Switches",
    "Routers & Firewalls",
    "Voice & Telephony",
    "Security & CCTV",
    "Patch Panels & Cable Mgmt",
    "Servers & Storage",
    "Power & Accessories",
]

VISUAL_TYPES: List[Tuple[str, str]] = [
    ("switch_rj45", "Gigabit RJ45 Switch"),
    ("switch_poe", "PoE+ RJ45 Switch"),
    ("switch_sfp", "SFP+ / Fiber Core Switch"),
    ("mikrotik_ccr2216", "MikroTik CCR (1G + 12x SFP28 + 2x QSFP28)"),
    ("mikrotik_ccr2004", "MikroTik CCR (16x RJ45 + 2x SFP+)"),
    ("mikrotik_crs518", "MikroTik CRS (16x SFP28 + 2x QSFP28)"),
    ("mikrotik_crs326", "MikroTik CRS (24x RJ45 + 2x SFP+)"),
    ("mikrotik_crs510", "MikroTik CRS (8x SFP28 + 2x QSFP28)"),
    ("unifi_usw16poe", "UniFi Standard 16 PoE (16x RJ45 + 2x SFP)"),
    ("unifi_udm_pro", "UniFi Dream Machine Pro (9x RJ45 + 2x SFP+ + HDD)"),
    ("router", "Enterprise Rack Router"),
    ("firewall", "Next-Gen Firewall Appliance"),
    ("fortinet_100f", "Fortinet FortiGate 100F (22x RJ45 + 6x SFP/SFP+)"),
    ("fortinet_600f", "Fortinet FortiGate 600F (18x RJ45 + 16x SFP/SFP28)"),
    ("netgate_8300", "Netgate 8300 (4x 10G SFP+ + 4x SFP + 4x RJ45)"),
    ("grandstream_ucm6300", "Grandstream UCM6300 IP PBX (8x FXS + 8x FXO + 3x GbE)"),
    ("patch_rj45", "Cat6 Patch Panel"),
    ("patch_keystone", "High-Density Keystone Panel"),
    ("odf_lc_duplex", "Fiber ODF (LC Duplex Adapters)"),
    ("odf_lc_simplex", "Fiber ODF (LC Simplex Adapters)"),
    ("cable_manager", "Brush / Finger Cable Manager"),
    ("server_1u", "1U Rack Server"),
    ("server_2u", "2U Compute Node"),
    ("dell_r360", "Dell PowerEdge R360 (1U, 4x 3.5\")"),
    ("dell_r760", "Dell PowerEdge R760 (2U, 16x 2.5\")"),
    ("hpe_dl380", "HPE ProLiant DL380 (2U, 16x 2.5\")"),
    ("hpe_dl20", "HPE ProLiant DL20 (1U, 4x 2.5\")"),
    ("synology_16bay", "Synology 16-Bay RackStation NAS (3U)"),
    ("dahua_nvr_2u", "Dahua 2U NVR (8-Bay)"),
    ("dahua_nvr_1_5u", "Dahua 1.5U NVR (4-Bay)"),
    ("storage_4u", "Storage Array / NAS"),
    ("pdu", "Horizontal Rack PDU"),
    ("ups", "Rackmount UPS"),
    ("shelf", "Vented Cantilever Shelf"),
    ("blanking", "Blanking Panel"),
    ("generic", "Generic Rack Chassis"),
]


def default_equipment_templates() -> List[EquipmentTemplate]:
    """Return the built-in catalog of realistic 19-inch rack hardware."""
    return [
        # MikroTik
        EquipmentTemplate(
            template_id="mt-ccr2216-1g-12xs-2xq",
            name="MikroTik CCR2216-1G-12XS-2XQ",
            category="MikroTik",
            u_height=1,
            power_watts=128.0,
            weight_kg=4.2,
            depth_mm=367,
            port_count=15,
            color="#cfd6df",
            visual_type="mikrotik_ccr2216",
            description="Cloud Core Router: 16-core ARM, 1x 1G RJ45, 12x 25G SFP28, 2x 100G QSFP28, dual hot-swap PSU.",
        ),
        EquipmentTemplate(
            template_id="mt-ccr2004-16g-2s+",
            name="MikroTik CCR2004-16G-2S+",
            category="MikroTik",
            u_height=1,
            power_watts=48.0,
            weight_kg=2.0,
            depth_mm=210,
            port_count=18,
            color="#d4dbe3",
            visual_type="mikrotik_ccr2004",
            description="Cloud Core Router: 16x 1G Gigabit RJ45 ports, 2x 10G SFP+ cages, dual redundant PSU.",
        ),
        EquipmentTemplate(
            template_id="mt-crs518-16xs-2xq-rm",
            name="MikroTik CRS518-16XS-2XQ-RM",
            category="MikroTik",
            u_height=1,
            power_watts=95.0,
            weight_kg=3.3,
            depth_mm=265,
            port_count=18,
            color="#cfd6df",
            visual_type="mikrotik_crs518",
            description="Cloud Router Switch: 16x 25G SFP28, 2x 100G QSFP28, 1x MGMT, dual hot-swap PSU.",
        ),
        EquipmentTemplate(
            template_id="mt-crs326-24g-2s+rm",
            name="MikroTik CRS326-24G-2S+RM",
            category="MikroTik",
            u_height=1,
            power_watts=24.0,
            weight_kg=1.4,
            depth_mm=144,
            port_count=26,
            color="#d6dde5",
            visual_type="mikrotik_crs326",
            description="Cloud Router Switch: 24x 1G Gigabit RJ45 ports, 2x 10G SFP+ cages, fanless 1U.",
        ),
        EquipmentTemplate(
            template_id="mt-crs510-8xs-2xq-in",
            name="MikroTik CRS510-8XS-2XQ-IN",
            category="MikroTik",
            u_height=1,
            power_watts=45.0,
            weight_kg=2.3,
            depth_mm=185,
            port_count=10,
            color="#cfd6df",
            visual_type="mikrotik_crs510",
            description="Cloud Router Switch: 8x 25G SFP28, 2x 100G QSFP28, 1x 1G MGMT, compact 1U rackmount.",
        ),
        # Switches
        EquipmentTemplate(
            template_id="ui-usw-16-poe",
            name="UniFi Switch Standard 16 PoE (USW-16-POE)",
            category="Switches",
            u_height=1,
            power_watts=67.0,
            weight_kg=2.7,
            depth_mm=200,
            port_count=18,
            color="#dfe3e8",
            visual_type="unifi_usw16poe",
            description="Layer 2 managed switch: 16x GbE RJ45 (8x PoE+ 802.3at, 42W budget), 2x 1G SFP, 1.3\" touchscreen.",
        ),
        EquipmentTemplate(
            template_id="sw-24g-1u",
            name="24-Port Gigabit Switch",
            category="Switches",
            u_height=1,
            power_watts=35.0,
            weight_kg=3.2,
            depth_mm=260,
            port_count=24,
            color="#263849",
            visual_type="switch_rj45",
            description="24x 1GbE RJ45 access switch with 4x 10G SFP+ uplinks.",
        ),
        EquipmentTemplate(
            template_id="sw-48poe-1u",
            name="48-Port PoE+ Switch",
            category="Switches",
            u_height=1,
            power_watts=370.0,
            weight_kg=5.4,
            depth_mm=380,
            port_count=48,
            color="#1e3547",
            visual_type="switch_poe",
            description="48x 1GbE PoE+ (802.3at) switch with 4x SFP+ uplinks.",
        ),
        EquipmentTemplate(
            template_id="sw-sfp-1u",
            name="10G/25G SFP+ Core Switch (1U)",
            category="Switches",
            u_height=1,
            power_watts=165.0,
            weight_kg=6.8,
            depth_mm=440,
            port_count=32,
            color="#1c2a3a",
            visual_type="switch_sfp",
            description="32-port 10G/25G SFP28 aggregation switch with dual PSUs.",
        ),
        EquipmentTemplate(
            template_id="sw-sfp-2u",
            name="10G/25G SFP+ Core Switch (2U)",
            category="Switches",
            u_height=2,
            power_watts=420.0,
            weight_kg=13.2,
            depth_mm=520,
            port_count=48,
            color="#192636",
            visual_type="switch_sfp",
            description="High-availability 2U spine/core fiber switch with 48x SFP+ and QSFP28.",
        ),
        # Routers & Firewalls
        EquipmentTemplate(
            template_id="ui-udm-pro",
            name="UniFi Dream Machine Pro (UDM-Pro)",
            category="Routers & Firewalls",
            u_height=1,
            power_watts=33.0,
            weight_kg=3.9,
            depth_mm=286,
            port_count=11,
            color="#dfe3e8",
            visual_type="unifi_udm_pro",
            description="UniFi gateway/console: 8x GbE LAN, 1x GbE WAN, 1x 10G SFP+ WAN, 1x 10G SFP+ LAN, 3.5\" HDD bay for Protect, 1.3\" touchscreen.",
        ),
        EquipmentTemplate(
            template_id="fg-100f",
            name="Fortinet FortiGate 100F",
            category="Routers & Firewalls",
            u_height=1,
            power_watts=39.1,
            weight_kg=3.3,
            depth_mm=254,
            port_count=28,
            color="#d2d8e0",
            visual_type="fortinet_100f",
            description="1U NGFW: 22x GE RJ45 (WAN/DMZ/MGMT/HA/LAN), 4x GE SFP, 2x 10G SFP+ FortiLink.",
        ),
        EquipmentTemplate(
            template_id="ng-8300",
            name="Netgate 8300",
            category="Routers & Firewalls",
            u_height=1,
            power_watts=80.0,
            weight_kg=6.1,
            depth_mm=330,
            port_count=12,
            color="#1b2129",
            visual_type="netgate_8300",
            description="1U pfSense Plus / TNSR gateway: 4x 10G SFP+, 4x 1G SFP, 3x 2.5G RJ45, 1x IPMI, PCIe expansion.",
        ),
        EquipmentTemplate(
            template_id="fg-600f",
            name="Fortinet FortiGate 600F",
            category="Routers & Firewalls",
            u_height=1,
            power_watts=255.0,
            weight_kg=7.1,
            depth_mm=380,
            port_count=34,
            color="#c7cfd9",
            visual_type="fortinet_600f",
            description="1U Enterprise NGFW: 16x GE RJ45, 2x MGMT/HA, 8x GE SFP, 4x 10G SFP+, 4x 25G SFP28 ULL.",
        ),
        EquipmentTemplate(
            template_id="rtr-ent-1u",
            name="Enterprise Rack Router",
            category="Routers & Firewalls",
            u_height=1,
            power_watts=65.0,
            weight_kg=4.5,
            depth_mm=320,
            port_count=8,
            color="#223642",
            visual_type="router",
            description="WAN edge router with dual 10G SFP+ and 6x 1GbE routed interfaces.",
        ),
        EquipmentTemplate(
            template_id="fw-ngfw-1u",
            name="Next-Gen Firewall Appliance (1U)",
            category="Routers & Firewalls",
            u_height=1,
            power_watts=95.0,
            weight_kg=5.1,
            depth_mm=360,
            port_count=12,
            color="#35242b",
            visual_type="firewall",
            description="1U NGFW security appliance with threat inspection & HA port.",
        ),
        EquipmentTemplate(
            template_id="fw-ngfw-2u",
            name="Next-Gen Firewall Appliance (2U)",
            category="Routers & Firewalls",
            u_height=2,
            power_watts=240.0,
            weight_kg=11.4,
            depth_mm=480,
            port_count=24,
            color="#3a232b",
            visual_type="firewall",
            description="2U datacenter firewall appliance with redundant power and fiber bypass.",
        ),
        # Voice & Telephony
        EquipmentTemplate(
            template_id="gs-ucm6300-1u",
            name="Grandstream UCM6300 IP PBX (PABX)",
            category="Voice & Telephony",
            u_height=1,
            power_watts=22.0,
            weight_kg=2.5,
            depth_mm=187,
            port_count=19,
            color="#1c2026",
            visual_type="grandstream_ucm6300",
            description="1U rackmount IP PBX (PABX): 8x FXS, 8x FXO RJ11 telephony ports, 3x GbE RJ45 (WAN/LAN/HA), color LCD, USB 3.0 & SD slot.",
        ),
        # Security & CCTV
        EquipmentTemplate(
            template_id="dahua-nvr-2u",
            name="Dahua 2U NVR",
            category="Security & CCTV",
            u_height=2,
            power_watts=45.0,
            weight_kg=9.5,
            depth_mm=456,
            port_count=8,
            color="#1b2028",
            visual_type="dahua_nvr_2u",
            description="2U 8-HDD Network Video Recorder (e.g. NVR5832/NVR5864): dual GbE, HDMI/VGA, front USB & navigation dial.",
        ),
        EquipmentTemplate(
            template_id="dahua-nvr-1_5u",
            name="Dahua 1.5U NVR",
            category="Security & CCTV",
            u_height=2,
            power_watts=30.0,
            weight_kg=6.2,
            depth_mm=415,
            port_count=4,
            color="#1b2028",
            visual_type="dahua_nvr_1_5u",
            description="1.5U 4-HDD Network Video Recorder (e.g. NVR5416/NVR5432): occupies 2U rack space with 0.5U clearance above.",
        ),
        # Patch Panels & Cable Mgmt
        EquipmentTemplate(
            template_id="pp-24cat6-1u",
            name="24-Port Cat6 Patch Panel",
            category="Patch Panels & Cable Mgmt",
            u_height=1,
            power_watts=0.0,
            weight_kg=1.1,
            depth_mm=110,
            port_count=24,
            color="#20242a",
            visual_type="patch_rj45",
            description="1U 24-port Cat6A shielded RJ45 patch panel with label strips.",
        ),
        EquipmentTemplate(
            template_id="pp-48key-2u",
            name="48-Port Keystone Patch Panel",
            category="Patch Panels & Cable Mgmt",
            u_height=2,
            power_watts=0.0,
            weight_kg=2.0,
            depth_mm=120,
            port_count=48,
            color="#1e2228",
            visual_type="patch_keystone",
            description="2U 48-port modular keystone patch panel with rear support bar.",
        ),
        EquipmentTemplate(
            template_id="odf-12lc-dx-1u",
            name="12-Port Duplex LC ODF",
            category="Patch Panels & Cable Mgmt",
            u_height=1,
            power_watts=0.0,
            weight_kg=1.8,
            depth_mm=250,
            port_count=12,
            color="#2a2f37",
            visual_type="odf_lc_duplex",
            description="1U sliding fiber ODF with 12x LC duplex SM adapters (24 cores), splice tray & fiber management.",
        ),
        EquipmentTemplate(
            template_id="odf-24lc-1u",
            name="24-Port LC ODF",
            category="Patch Panels & Cable Mgmt",
            u_height=1,
            power_watts=0.0,
            weight_kg=1.8,
            depth_mm=250,
            port_count=24,
            color="#2a2f37",
            visual_type="odf_lc_simplex",
            description="1U sliding fiber ODF with 24x LC simplex SM adapters (24 cores), splice tray & fiber management.",
        ),
        EquipmentTemplate(
            template_id="cm-brush-1u",
            name="1U Brush/Finger Cable Manager",
            category="Patch Panels & Cable Mgmt",
            u_height=1,
            power_watts=0.0,
            weight_kg=0.8,
            depth_mm=85,
            port_count=0,
            color="#1b1f24",
            visual_type="cable_manager",
            description="1U horizontal cable organizer with nylon brush pass-through.",
        ),
        # Servers & Storage
        EquipmentTemplate(
            template_id="dell-r360-1u",
            name="Dell PowerEdge R360",
            category="Servers & Storage",
            u_height=1,
            power_watts=220.0,
            weight_kg=12.5,
            depth_mm=585,
            port_count=4,
            color="#22272f",
            visual_type="dell_r360",
            description="1U entry enterprise server: 1x Xeon E-2400, 4x 3.5\" hot-swap bays, iDRAC9, dual redundant PSU.",
        ),
        EquipmentTemplate(
            template_id="dell-r760-2u",
            name="Dell PowerEdge R760",
            category="Servers & Storage",
            u_height=2,
            power_watts=650.0,
            weight_kg=26.0,
            depth_mm=736,
            port_count=16,
            color="#20252d",
            visual_type="dell_r760",
            description="2U flagship dual-socket Xeon Scalable server: 16x 2.5\" NVMe/SAS/SATA bays, iDRAC9, dual hot-swap PSU.",
        ),
        EquipmentTemplate(
            template_id="hpe-dl380-2u",
            name="HPE ProLiant DL380",
            category="Servers & Storage",
            u_height=2,
            power_watts=600.0,
            weight_kg=23.5,
            depth_mm=727,
            port_count=16,
            color="#21262d",
            visual_type="hpe_dl380",
            description="2U dual-socket Xeon Scalable server: 16x 2.5\" SFF Smart Carrier bays, iLO 6, dual redundant PSU.",
        ),
        EquipmentTemplate(
            template_id="hpe-dl20-1u",
            name="HPE ProLiant DL20",
            category="Servers & Storage",
            u_height=1,
            power_watts=180.0,
            weight_kg=8.0,
            depth_mm=382,
            port_count=4,
            color="#232830",
            visual_type="hpe_dl20",
            description="1U short-depth server (382mm): 1x Xeon E-2400, 4x 2.5\" SFF hot-swap bays, iLO 6, redundant PSU.",
        ),
        EquipmentTemplate(
            template_id="syno-16bay-3u",
            name="Synology 16-Bay RackStation NAS",
            category="Servers & Storage",
            u_height=3,
            power_watts=180.0,
            weight_kg=18.0,
            depth_mm=700,
            port_count=16,
            color="#1c2026",
            visual_type="synology_16bay",
            description="3U 16-bay (4x4) 3.5\"/2.5\" enterprise RackStation NAS with dual redundant PSUs and PCIe 10GbE expansion.",
        ),
        EquipmentTemplate(
            template_id="srv-1u",
            name="1U Rack Server",
            category="Servers & Storage",
            u_height=1,
            power_watts=350.0,
            weight_kg=14.5,
            depth_mm=720,
            port_count=8,
            color="#2b313a",
            visual_type="server_1u",
            description="1U dual-socket rack server with 8x 2.5\" NVMe/SAS hot-swap bays.",
        ),
        EquipmentTemplate(
            template_id="srv-2u",
            name="2U Compute Node",
            category="Servers & Storage",
            u_height=2,
            power_watts=650.0,
            weight_kg=23.0,
            depth_mm=760,
            port_count=12,
            color="#282f38",
            visual_type="server_2u",
            description="2U high-density virtualization host with 12x drive bays & dual PSUs.",
        ),
        EquipmentTemplate(
            template_id="sto-4u-nas",
            name="4U Storage Array / NAS",
            category="Servers & Storage",
            u_height=4,
            power_watts=850.0,
            weight_kg=38.5,
            depth_mm=820,
            port_count=24,
            color="#252c35",
            visual_type="storage_4u",
            description="4U 24-bay enterprise SAN/NAS storage chassis with redundant controllers.",
        ),
        # Power & Accessories
        EquipmentTemplate(
            template_id="pwr-pdu-1u",
            name="1U Horizontal PDU",
            category="Power & Accessories",
            u_height=1,
            power_watts=15.0,
            weight_kg=2.4,
            depth_mm=180,
            port_count=8,
            color="#24272d",
            visual_type="pdu",
            description="1U metered horizontal rack PDU with 8 outlets & breaker switch.",
        ),
        EquipmentTemplate(
            template_id="pwr-ups-2u",
            name="2U Rackmount UPS",
            category="Power & Accessories",
            u_height=2,
            power_watts=45.0,
            weight_kg=26.5,
            depth_mm=490,
            port_count=6,
            color="#1f242c",
            visual_type="ups",
            description="2U 1500VA/1350W online double-conversion UPS with LCD status panel.",
        ),
        EquipmentTemplate(
            template_id="acc-shelf-1u",
            name="1U Vented Cantilever Shelf",
            category="Power & Accessories",
            u_height=1,
            power_watts=0.0,
            weight_kg=3.0,
            depth_mm=350,
            port_count=0,
            color="#2a2e35",
            visual_type="shelf",
            description="1U heavy-duty perforated steel shelf for non-rackmount gear.",
        ),
        EquipmentTemplate(
            template_id="acc-blank-1u",
            name="1U Blanking Panel",
            category="Power & Accessories",
            u_height=1,
            power_watts=0.0,
            weight_kg=0.4,
            depth_mm=15,
            port_count=0,
            color="#1d2127",
            visual_type="blanking",
            description="1U airflow management blanking plate.",
        ),
        EquipmentTemplate(
            template_id="acc-blank-2u",
            name="2U Blanking Panel",
            category="Power & Accessories",
            u_height=2,
            power_watts=0.0,
            weight_kg=0.8,
            depth_mm=15,
            port_count=0,
            color="#1d2127",
            visual_type="blanking",
            description="2U brushed-metal thermal blanking plate.",
        ),
    ]


class EquipmentLibrary:
    """In-memory repository of built-in and user-defined equipment templates."""

    def __init__(self) -> None:
        self._builtin: List[EquipmentTemplate] = default_equipment_templates()
        self._custom: List[EquipmentTemplate] = []

    @property
    def all_templates(self) -> List[EquipmentTemplate]:
        return [*self._builtin, *self._custom]

    @property
    def custom_templates(self) -> List[EquipmentTemplate]:
        return list(self._custom)

    def get(self, template_id: str) -> Optional[EquipmentTemplate]:
        for tmpl in self.all_templates:
            if tmpl.template_id == template_id:
                return tmpl
        return None

    def add_custom(
        self,
        name: str,
        category: str,
        u_height: int,
        power_watts: float,
        weight_kg: float,
        color: str,
        visual_type: str,
        depth_mm: int = 400,
        port_count: int = 0,
        description: str = "",
    ) -> EquipmentTemplate:
        tmpl = EquipmentTemplate(
            template_id=f"custom-{uuid.uuid4().hex[:8]}",
            name=name.strip(),
            category=category.strip() or "Custom",
            u_height=max(1, int(u_height)),
            power_watts=max(0.0, float(power_watts)),
            weight_kg=max(0.0, float(weight_kg)),
            depth_mm=max(10, int(depth_mm)),
            port_count=max(0, int(port_count)),
            color=color,
            visual_type=visual_type,
            is_custom=True,
            description=description.strip(),
        )
        self._custom.append(tmpl)
        return tmpl

    def load_custom_templates(self, templates: List[EquipmentTemplate]) -> None:
        existing_ids = {t.template_id for t in self._builtin}
        self._custom = []
        seen = set(existing_ids)
        for tmpl in templates:
            if tmpl.template_id not in seen:
                tmpl.is_custom = True
                self._custom.append(tmpl)
                seen.add(tmpl.template_id)

    def grouped_templates(self, search_query: str = "") -> Dict[str, List[EquipmentTemplate]]:
        """Group templates by category, preserving standard category order."""
        q = search_query.strip().lower()
        grouped: Dict[str, List[EquipmentTemplate]] = {cat: [] for cat in CATEGORIES}
        for tmpl in self.all_templates:
            if q:
                haystack = f"{tmpl.name} {tmpl.category} {tmpl.u_height}u {tmpl.description}".lower()
                if q not in haystack:
                    continue
            grouped.setdefault(tmpl.category, []).append(tmpl)
        # Drop empty categories when filtering
        return {cat: items for cat, items in grouped.items() if items}


def build_sample_rack(library: EquipmentLibrary) -> Rack:
    """Create a realistic populated 42U enterprise network rack for quick demos."""
    rack = Rack(name="DC1-RowA-Rack04 (Core)", total_u=42, numbering_top_down=False)
    placements = [
        ("pp-24cat6-1u", 42, "PP-IDF-01", "", "Cat6A trunk links to floor panels"),
        ("cm-brush-1u", 41, "CM-TOP-01", "", "Horizontal patch routing"),
        ("sw-48poe-1u", 40, "SW-ACC-01", "10.10.1.11", "Workstation & AP PoE+ access"),
        ("cm-brush-1u", 39, "CM-MID-01", "", ""),
        ("sw-sfp-1u", 38, "SW-CORE-01", "10.10.0.1", "Primary 25G SFP28 leaf/core"),
        ("sw-sfp-1u", 37, "SW-CORE-02", "10.10.0.2", "Secondary HA 25G SFP28 core"),
        ("fw-ngfw-1u", 35, "FW-EDGE-01", "192.168.254.1", "Active perimeter NGFW"),
        ("rtr-ent-1u", 34, "RTR-WAN-01", "198.51.100.2", "Dual-ISP BGP edge router"),
        ("acc-blank-2u", 31, "", "", "Cold-aisle thermal containment"),
        ("srv-1u", 28, "VMH-NODE-01", "10.20.1.101", "KVM/Proxmox compute host"),
        ("srv-1u", 27, "VMH-NODE-02", "10.20.1.102", "KVM/Proxmox compute host"),
        ("srv-2u", 24, "APP-COMP-01", "10.20.2.10", "Database & analytics compute"),
        ("sto-4u-nas", 18, "SAN-POOL-01", "10.20.5.10", "24x 16TB ZFS primary array"),
        ("pwr-pdu-1u", 10, "PDU-A-MID", "10.10.99.21", "Circuit A metered feed"),
        ("pwr-ups-2u", 1, "UPS-MAIN-01", "10.10.99.10", "1500VA online battery backup"),
    ]
    for tid, start_u, host, ip, notes in placements:
        tmpl = library.get(tid)
        if tmpl and rack.can_place(start_u, tmpl.u_height):
            unit = tmpl.create_unit(start_u=start_u, hostname=host)
            unit.ip_address = ip
            unit.notes = notes
            rack.add_unit(unit)
    return rack
