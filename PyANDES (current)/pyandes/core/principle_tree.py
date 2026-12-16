# -*- coding: utf-8 -*-
"""Cây nguyên lý 2 cấp (mô phỏng ``*principle-tree*`` của Andes gốc).

Mỗi **nhóm cha** (vd Động lực học) gồm nhiều **nguyên lý con** (``principle-key``
xuất hiện trong các ``defrule``). Cây này dùng để:

- nhóm kỹ năng trong tab *Kỹ năng* theo chuyên đề (2 cấp), và
- tổng hợp mức nắm vững BKT từ cấp nguyên lý con lên cấp nhóm cha.

Không phụ thuộc Qt/CLIPSpy; chỉ là dữ liệu + hàm thuần.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

PRIOR_MASTERY = 0.30


@dataclass(frozen=True)
class PrincipleGroup:
    """Một nhóm cha trong cây nguyên lý."""

    key: str
    label_key: str
    children: Tuple[str, ...]


# Thứ tự nhóm theo mạch chương trình; mỗi ``principle-key`` xuất hiện đúng 1 lần.
PRINCIPLE_TREE: Tuple[PrincipleGroup, ...] = (
    PrincipleGroup(
        "kinematics", "kb.tree.kinematics",
        ("kb.p.kinematics", "kb.p.projectile", "kb.p.vec_proj", "kb.p.vec_proj_y"),
    ),
    PrincipleGroup(
        "dynamics", "kb.tree.dynamics",
        (
            "kb.p.newton2", "kb.p.newton2_x", "kb.p.newton2_x_friction",
            "kb.p.newton2_incline", "kb.p.newton2_incline_f", "kb.p.normal_y",
            "kb.p.normal_friction", "kb.p.normal_incline", "kb.p.weight",
            "kb.p.kinetic_friction", "kb.p.atwood", "kb.p.fbd",
        ),
    ),
    PrincipleGroup(
        "work_energy", "kb.tree.work_energy",
        (
            "kb.p.work_def", "kb.p.work_energy_theorem", "kb.p.kinetic_energy",
            "kb.p.potential_energy", "kb.p.elastic_pe", "kb.p.mech_power",
            "kb.p.energy_conservation", "kb.p.hooke",
        ),
    ),
    PrincipleGroup(
        "momentum", "kb.tree.momentum",
        (
            "kb.p.momentum", "kb.p.impulse", "kb.p.momentum_conservation",
            "kb.p.elastic_collision",
        ),
    ),
    PrincipleGroup(
        "circular_rotational", "kb.tree.circular_rotational",
        (
            "kb.p.centripetal_acceleration", "kb.p.centripetal_force",
            "kb.p.angular_velocity", "kb.p.circular_speed", "kb.p.torque",
            "kb.p.newton2_rotation", "kb.p.rotational_ke", "kb.p.angular_momentum",
        ),
    ),
    PrincipleGroup(
        "gravitation", "kb.tree.gravitation",
        (
            "kb.p.gravitation", "kb.p.orbital_velocity", "kb.p.gravitational_pe",
            "kb.p.escape_velocity",
        ),
    ),
    PrincipleGroup(
        "fluids", "kb.tree.fluids",
        (
            "kb.p.pressure", "kb.p.hydrostatic", "kb.p.buoyancy",
            "kb.p.continuity", "kb.p.bernoulli", "kb.p.flow_rate",
        ),
    ),
    PrincipleGroup(
        "circuits", "kb.tree.circuits",
        (
            "kb.p.ohm_law", "kb.p.series_resistance", "kb.p.parallel_resistance",
            "kb.p.electric_power", "kb.p.kirchhoff",
        ),
    ),
    PrincipleGroup(
        "electrostatics", "kb.tree.electrostatics",
        (
            "kb.p.coulomb", "kb.p.electric_field", "kb.p.electric_potential",
            "kb.p.electric_potential_energy", "kb.p.capacitance",
            "kb.p.capacitors_series", "kb.p.capacitors_parallel", "kb.p.uniform_field",
        ),
    ),
    PrincipleGroup(
        "magnetism", "kb.tree.magnetism",
        (
            "kb.p.magnetic_force", "kb.p.magnetic_force_charge",
            "kb.p.magnetic_field_wire", "kb.p.magnetic_flux", "kb.p.faraday",
            "kb.p.motional_emf", "kb.p.solenoid_field",
        ),
    ),
    PrincipleGroup(
        "waves", "kb.tree.waves",
        (
            "kb.p.wave_speed", "kb.p.wave_period", "kb.p.pendulum",
            "kb.p.string_wave", "kb.p.fringe_spacing", "kb.p.standing_wave",
            "kb.p.doppler", "kb.p.path_difference",
        ),
    ),
    PrincipleGroup(
        "optics", "kb.tree.optics",
        (
            "kb.p.snell", "kb.p.lens", "kb.p.magnification",
            "kb.p.critical_angle", "kb.p.lens_power", "kb.p.mirror",
        ),
    ),
    PrincipleGroup(
        "math", "kb.tree.math",
        ("kb.p.math_pythagoras", "kb.p.math_linear", "kb.p.direct_proportion"),
    ),
    PrincipleGroup(
        "chemistry", "kb.tree.chemistry",
        ("kb.p.chem_moles", "kb.p.chem_molarity"),
    ),
)

_GROUP_INDEX: Dict[str, PrincipleGroup] = {g.key: g for g in PRINCIPLE_TREE}
_CHILD_INDEX: Dict[str, str] = {
    child: g.key for g in PRINCIPLE_TREE for child in g.children
}


def all_principle_keys() -> Tuple[str, ...]:
    """Toàn bộ ``principle-key`` con có trong cây."""
    return tuple(child for g in PRINCIPLE_TREE for child in g.children)


def group_of(principle_key: str) -> Optional[str]:
    """Trả về khóa nhóm cha của một nguyên lý con (hoặc ``None`` nếu chưa xếp)."""
    return _CHILD_INDEX.get(principle_key)


def get_group(group_key: str) -> Optional[PrincipleGroup]:
    return _GROUP_INDEX.get(group_key)


def aggregate_group(
    group_key: str, mastery: Dict[str, float], prior: float = PRIOR_MASTERY
) -> Tuple[float, int]:
    """Mức nắm vững trung bình của nhóm cha trên các nguyên lý con **đã quan sát**.

    Trả về ``(giá_trị, số_nguyên_lý_đã_quan_sát)``. Nếu chưa quan sát nguyên lý
    nào thì trả về ``prior`` với ``0``.
    """
    group = _GROUP_INDEX.get(group_key)
    if group is None:
        return prior, 0
    observed = [mastery[c] for c in group.children if c in mastery]
    if not observed:
        return prior, 0
    return sum(observed) / len(observed), len(observed)


def display_rows(
    mastery: Dict[str, float], prior: float = PRIOR_MASTERY
) -> List[Tuple[str, float, List[Tuple[str, float]]]]:
    """Dựng các dòng hiển thị cho tab Kỹ năng.

    Chỉ trả về những nhóm có ít nhất một nguyên lý con đã được quan sát. Mỗi dòng:
    ``(group_key, group_mastery, [(child_key, child_mastery), ...])``.
    """
    rows: List[Tuple[str, float, List[Tuple[str, float]]]] = []
    for group in PRINCIPLE_TREE:
        children = [(c, mastery[c]) for c in group.children if c in mastery]
        if not children:
            continue
        group_value = sum(v for _, v in children) / len(children)
        rows.append((group.key, group_value, children))
    return rows