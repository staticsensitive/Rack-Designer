"""Data models for the Interactive Network Rack Builder."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set


BTU_PER_WATT = 3.412141633
LBS_PER_KG = 2.2046226218


@dataclass
class EquipmentTemplate:
    """Reusable hardware specification in the equipment library."""

    template_id: str
    name: str
    category: str
    u_height: int
    power_watts: float
    weight_kg: float
    depth_mm: int = 400
    port_count: int = 0
    color: str = "#263238"
    visual_type: str = "generic"
    is_custom: bool = False
    description: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "template_id": self.template_id,
            "name": self.name,
            "category": self.category,
            "u_height": int(self.u_height),
            "power_watts": float(self.power_watts),
            "weight_kg": float(self.weight_kg),
            "depth_mm": int(self.depth_mm),
            "port_count": int(self.port_count),
            "color": self.color,
            "visual_type": self.visual_type,
            "is_custom": bool(self.is_custom),
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EquipmentTemplate":
        return cls(
            template_id=str(data.get("template_id") or f"custom-{uuid.uuid4().hex[:8]}"),
            name=str(data.get("name", "Custom Equipment")),
            category=str(data.get("category", "Custom")),
            u_height=max(1, int(data.get("u_height", 1))),
            power_watts=max(0.0, float(data.get("power_watts", 0.0))),
            weight_kg=max(0.0, float(data.get("weight_kg", 1.0))),
            depth_mm=max(10, int(data.get("depth_mm", 400))),
            port_count=max(0, int(data.get("port_count", 0))),
            color=str(data.get("color", "#263238")),
            visual_type=str(data.get("visual_type", "generic")),
            is_custom=bool(data.get("is_custom", False)),
            description=str(data.get("description", "")),
        )

    def create_unit(self, start_u: int, hostname: str = "") -> "InstalledUnit":
        """Instantiate an InstalledUnit from this template at the given 1-based bottom U."""
        return InstalledUnit(
            instance_id=uuid.uuid4().hex,
            template_id=self.template_id,
            name=self.name,
            category=self.category,
            u_height=self.u_height,
            start_u=start_u,
            hostname=hostname,
            ip_address="",
            notes="",
            mounting="Front",
            power_watts=self.power_watts,
            weight_kg=self.weight_kg,
            depth_mm=self.depth_mm,
            port_count=self.port_count,
            color=self.color,
            visual_type=self.visual_type,
        )


@dataclass
class InstalledUnit:
    """A concrete piece of equipment mounted inside a rack.

    `start_u` uses 1-based bottom-up internal slot coordinates:
    a unit occupies `[start_u, start_u + u_height - 1]`.
    """

    instance_id: str
    template_id: str
    name: str
    category: str
    u_height: int
    start_u: int
    hostname: str = ""
    ip_address: str = ""
    notes: str = ""
    mounting: str = "Front"
    power_watts: float = 0.0
    weight_kg: float = 0.0
    depth_mm: int = 400
    port_count: int = 0
    color: str = "#263238"
    visual_type: str = "generic"

    @property
    def end_u(self) -> int:
        return self.start_u + self.u_height - 1

    def occupied_slots(self) -> Set[int]:
        return set(range(self.start_u, self.start_u + self.u_height))

    def display_title(self) -> str:
        return self.hostname.strip() if self.hostname.strip() else self.name

    def clone(self) -> "InstalledUnit":
        return InstalledUnit.from_dict(self.to_dict())

    def to_dict(self) -> Dict[str, Any]:
        return {
            "instance_id": self.instance_id,
            "template_id": self.template_id,
            "name": self.name,
            "category": self.category,
            "u_height": int(self.u_height),
            "start_u": int(self.start_u),
            "hostname": self.hostname,
            "ip_address": self.ip_address,
            "notes": self.notes,
            "mounting": self.mounting,
            "power_watts": float(self.power_watts),
            "weight_kg": float(self.weight_kg),
            "depth_mm": int(self.depth_mm),
            "port_count": int(self.port_count),
            "color": self.color,
            "visual_type": self.visual_type,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "InstalledUnit":
        mounting = str(data.get("mounting", "Front"))
        if mounting not in ("Front", "Rear", "Both"):
            mounting = "Front"
        return cls(
            instance_id=str(data.get("instance_id") or uuid.uuid4().hex),
            template_id=str(data.get("template_id", "generic")),
            name=str(data.get("name", "Equipment")),
            category=str(data.get("category", "Custom")),
            u_height=max(1, int(data.get("u_height", 1))),
            start_u=max(1, int(data.get("start_u", 1))),
            hostname=str(data.get("hostname", "")),
            ip_address=str(data.get("ip_address", "")),
            notes=str(data.get("notes", "")),
            mounting=mounting,
            power_watts=max(0.0, float(data.get("power_watts", 0.0))),
            weight_kg=max(0.0, float(data.get("weight_kg", 0.0))),
            depth_mm=max(10, int(data.get("depth_mm", 400))),
            port_count=max(0, int(data.get("port_count", 0))),
            color=str(data.get("color", "#263238")),
            visual_type=str(data.get("visual_type", "generic")),
        )


@dataclass
class Rack:
    """19-inch server/network rack model with collision checking and telemetry."""

    name: str = "Core Network Rack 01"
    total_u: int = 42
    numbering_top_down: bool = False
    units: List[InstalledUnit] = field(default_factory=list)
    custom_templates: List[EquipmentTemplate] = field(default_factory=list)

    def can_place(
        self,
        start_u: int,
        u_height: int,
        ignore_instance_id: Optional[str] = None,
    ) -> bool:
        """Return True if a unit of `u_height` fits at `start_u` without overlap."""
        if u_height < 1:
            return False
        if start_u < 1 or (start_u + u_height - 1) > self.total_u:
            return False
        candidate_slots = set(range(start_u, start_u + u_height))
        for unit in self.units:
            if ignore_instance_id and unit.instance_id == ignore_instance_id:
                continue
            if candidate_slots & unit.occupied_slots():
                return False
        return True

    def find_unit(self, instance_id: str) -> Optional[InstalledUnit]:
        for unit in self.units:
            if unit.instance_id == instance_id:
                return unit
        return None

    def add_unit(self, unit: InstalledUnit) -> bool:
        if not self.can_place(unit.start_u, unit.u_height, ignore_instance_id=unit.instance_id):
            return False
        if self.find_unit(unit.instance_id) is not None:
            return False
        self.units.append(unit)
        return True

    def remove_unit(self, instance_id: str) -> Optional[InstalledUnit]:
        for idx, unit in enumerate(self.units):
            if unit.instance_id == instance_id:
                return self.units.pop(idx)
        return None

    def move_unit(self, instance_id: str, new_start_u: int) -> bool:
        unit = self.find_unit(instance_id)
        if unit is None:
            return False
        if not self.can_place(new_start_u, unit.u_height, ignore_instance_id=instance_id):
            return False
        unit.start_u = new_start_u
        return True

    def max_occupied_u(self) -> int:
        if not self.units:
            return 0
        return max(u.end_u for u in self.units)

    def can_resize(self, new_total_u: int) -> bool:
        return new_total_u >= max(1, self.max_occupied_u())

    def used_u(self) -> int:
        occupied: Set[int] = set()
        for unit in self.units:
            occupied.update(unit.occupied_slots())
        return len(occupied)

    def available_u(self) -> int:
        return max(0, self.total_u - self.used_u())

    def total_power_watts(self) -> float:
        return sum(u.power_watts for u in self.units)

    def total_btu_hr(self) -> float:
        return self.total_power_watts() * BTU_PER_WATT

    def total_weight_kg(self) -> float:
        return sum(u.weight_kg for u in self.units)

    def total_weight_lbs(self) -> float:
        return self.total_weight_kg() * LBS_PER_KG

    def display_slot_number(self, internal_u: int) -> int:
        """Convert 1-based bottom-up internal U to the active rail label number."""
        if self.numbering_top_down:
            return self.total_u - internal_u + 1
        return internal_u

    def display_u_range(self, unit: InstalledUnit) -> str:
        """Human-readable U range honoring top-down vs bottom-up numbering."""
        a = self.display_slot_number(unit.start_u)
        b = self.display_slot_number(unit.end_u)
        low, high = min(a, b), max(a, b)
        if low == high:
            return f"U{low}"
        return f"U{low}–U{high}"

    def sorted_units_top_to_bottom(self) -> List[InstalledUnit]:
        return sorted(self.units, key=lambda u: u.end_u, reverse=True)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": 1,
            "name": self.name,
            "total_u": int(self.total_u),
            "numbering_top_down": bool(self.numbering_top_down),
            "units": [u.to_dict() for u in self.units],
            "custom_templates": [t.to_dict() for t in self.custom_templates],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Rack":
        total_u = max(4, min(60, int(data.get("total_u", 42))))
        rack = cls(
            name=str(data.get("name", "Network Rack")),
            total_u=total_u,
            numbering_top_down=bool(data.get("numbering_top_down", False)),
        )
        for tmpl_data in data.get("custom_templates", []):
            rack.custom_templates.append(EquipmentTemplate.from_dict(tmpl_data))
        for unit_data in data.get("units", []):
            unit = InstalledUnit.from_dict(unit_data)
            if rack.can_place(unit.start_u, unit.u_height):
                rack.units.append(unit)
        return rack

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2)

    @classmethod
    def from_json(cls, payload: str) -> "Rack":
        return cls.from_dict(json.loads(payload))
