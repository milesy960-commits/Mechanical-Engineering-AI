"""Shared checklist policy; these are record gates, not engineering tolerances."""

POPUP_WARNING_KEYWORDS = (
    "错误", "警告", "无法", "冲突", "过定义", "重建失败", "失败", "悬空",
    "Error", "Warning", "Cannot", "Failed", "Over defined", "Over-defined", "Overdefined", "Rebuild",
)

OTHER_FORBIDDEN_NAME_KEYWORDS = (
    "轴", "齿轮", "齿", "键", "轴承", "shaft", "gear", "key", "bearing", "pinion",
)

IMAGE_EVIDENCE_SUFFIXES = frozenset({".png", ".jpg", ".jpeg", ".webp", ".bmp"})
TEXT_EVIDENCE_SUFFIXES = frozenset({".csv", ".txt", ".json", ".xml", ".tsv", ".log", ".md"})
EVIDENCE_EXPORT_SUFFIXES = frozenset({".csv", ".xlsx", ".pdf", ".json", ".xml", ".txt", ".tsv"})

CHECKS = (
    "drawing_method", "popup_log", "critical_dimensions", "assembly",
    "parameter_update", "engineering_drawing", "calculation_coverage",
)

# Minimum role counts from an independently evidenced BOM or part object list.
# All actual roles trigger checks; the report never defines model scope.
DESIGN_PROFILES = {
    "transmission_shaft": {"shaft": 1},
    "parallel_key_connection": {"key": 1},
    "spur_gear_drive": {"gear": 2},
    "rolling_bearing_support": {"bearing": 1},
    "two_stage_spur_reducer": {"shaft": 3, "gear": 4, "key": 1, "bearing": 1},
}

# Report kind -> mandatory fields in the existing P0 output. Gear strength is
# intentionally not an implemented P0 CLI kind: even a claimed pass cannot release it.
REQUIRED_FIELDS = {
    "shaft_torque": ("torque_nm",), "shaft_power": ("power_kw",),
    "shaft_speed": ("speed_rpm",), "stage": ("power_kw", "speed_rpm", "torque_nm"),
    "speed_ratio": ("ratio",), "gear_ratio": ("ratio",),
    "spur_center_distance": ("center_distance_mm",),
    "parallel_key": ("nominal_length_mm (挤压强度)",),
    "shaft_torsion_min_diameter": ("diameter_mm",),
    "shaft_bending_torsion": ("diameter_mm",),
    "rolling_bearing_life": ("basic_dynamic_capacity_n",),
    "spur_gear_strength": ("contact_strength", "bending_strength"),
}

UNIMPLEMENTED_KINDS = frozenset({"spur_gear_strength"})

# Required model readbacks. Historical reports may omit geometry fields; those
# cases remain blocked. New P0 reports attach actual geometry_values.
ROLE_DIMENSIONS = {
    "shaft": (("shaft_torsion_min_diameter", "diameter_mm", "mm"),
              ("shaft_bending_torsion", "diameter_mm", "mm")),
    "key": (("parallel_key", "nominal_length_mm (挤压强度)", "mm"),
            ("parallel_key", "width_b_mm", "mm"), ("parallel_key", "height_h_mm", "mm")),
    "bearing": (("rolling_bearing_life", "model", "型号"),),
}

STAGE_DIMENSIONS = (("spur_center_distance", "center_distance_mm", "mm"),
                    ("spur_center_distance", "module_mm", "mm"),
                    ("gear_ratio", "pinion_teeth", "齿"), ("gear_ratio", "gear_teeth", "齿"))
