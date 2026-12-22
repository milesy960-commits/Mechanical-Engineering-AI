"""Read-only drawing-record gate. Does not open CAD or certify a design."""
import argparse
from decimal import Decimal
import hashlib
import io
import json
import math
from pathlib import Path
import sys
import zipfile
import zlib

from mechcalc.drawing_verification_config import (
    CHECKS, DESIGN_PROFILES, POPUP_WARNING_KEYWORDS, REQUIRED_FIELDS,
    ROLE_DIMENSIONS, STAGE_DIMENSIONS, UNIMPLEMENTED_KINDS,
    OTHER_FORBIDDEN_NAME_KEYWORDS, IMAGE_EVIDENCE_SUFFIXES,
    TEXT_EVIDENCE_SUFFIXES, EVIDENCE_EXPORT_SUFFIXES,
    COMPARISON_TOLERANCE_LIMITS, EXACT_COUNT_UNITS,
)

DISCLAIMER = "仅表示检查记录齐全,不代表设计正确"
GOOD = {"一致", "满足"}


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _comparison_tolerance_ok(unit, actual, reference, tolerance, basis):
    """Bound declared CAD comparison tolerance before comparing the values."""
    if (unit not in COMPARISON_TOLERANCE_LIMITS or not _text(basis) or
            not all(_number(v) for v in (actual, reference, tolerance)) or tolerance < 0):
        return False
    if unit in EXACT_COUNT_UNITS and any(v < 0 or v % 1 != 0 for v in (actual, reference)):
        return False
    absolute, relative = COMPARISON_TOLERANCE_LIMITS[unit]
    # Compare decimal CAD readings without binary rounding at exact boundaries.
    cap = Decimal(str(absolute))
    if relative is not None:
        cap = min(cap, Decimal(str(relative)) * min(abs(Decimal(str(actual))), abs(Decimal(str(reference)))))
    return Decimal(str(tolerance)) <= cap


def _comparison_delta_ok(actual, reference, tolerance):
    return abs(Decimal(str(actual)) - Decimal(str(reference))) <= Decimal(str(tolerance))


def _dict(value):
    return value if isinstance(value, dict) else {}


def _list(value):
    return value if isinstance(value, list) else []


def _good(value):
    return isinstance(value, str) and value in GOOD


def _same_file(a, b):
    try:
        return a.resolve() == b.resolve() or a.samefile(b)
    except (OSError, RuntimeError):
        return False


def _invalid_json_constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


def _valid_evidence_format(data, suffix):
    """Lightweight signature/encoding checks, not content authenticity checks."""
    if not data:
        return False
    if suffix == ".png":
        return data.startswith(b"\x89PNG\r\n\x1a\n")
    if suffix in (".jpg", ".jpeg"):
        return data.startswith(b"\xff\xd8\xff")
    if suffix == ".webp":
        return len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    if suffix == ".bmp":
        return data.startswith(b"BM")
    if suffix == ".pdf":
        return data.startswith(b"%PDF")
    if suffix in TEXT_EVIDENCE_SUFFIXES:
        try:
            content = data.decode("utf-8-sig")
            if not content.strip() or "\x00" in content:
                return False
            if suffix == ".json":
                json.loads(content, parse_constant=_invalid_json_constant)
            return True
        except (UnicodeError, ValueError, RecursionError):
            return False
    if suffix == ".xlsx":
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                return bool(archive.namelist()) and archive.testzip() is None
        except (zipfile.BadZipFile, OSError, ValueError, RuntimeError, EOFError, zlib.error):
            return False
    return False  # Unknown or legacy binary formats are not silently accepted.


def verify_records(checklist, report, *, base_dir):
    """Check declarations, evidence bytes and cross-record consistency only."""
    blocks = []
    root = Path(base_dir).resolve()
    evidence_files = []
    seen_hashes = {}
    def block(category, location, reason):
        blocks.append({"category": category, "location": location, "reason": reason})

    def file_path(value, location):
        try:
            if _text(value):
                path = (root / value).resolve()
                if not path.is_relative_to(root):
                    block("缺证据", location, "解析后的路径位于清单所在项目目录之外")
                    return None
                if path.is_file() and path.stat().st_size > 0:
                    return path
        except (OSError, ValueError, RuntimeError):
            pass
        block("缺证据", location, "文件不存在、不是普通文件、无法访问或大小为0")
        return None

    def evidence(value, location):
        if not isinstance(value, list) or not value:
            block("缺证据", location, "必须提供非空证据文件路径列表")
            return False
        valid = True
        for i, reference in enumerate(value):
            loc = f"{location}[{i}]"
            path = file_path(reference, loc)
            if path is None:
                valid = False
                continue
            try:
                data = path.read_bytes()
                # Validate the declared extension, not a symlink target's suffix.
                if not _valid_evidence_format(data, Path(reference).suffix.lower()):
                    block("缺证据", loc, "证据格式不符、内容为空、无法解析或格式不受支持")
                    valid = False
                    continue
                digest = hashlib.sha256(data).hexdigest()
                if digest in seen_hashes:
                    block("缺证据", loc, f"证据SHA-256重复，已用于 {seen_hashes[digest]}")
                    valid = False
                    continue
                seen_hashes[digest] = loc
                evidence_files.append({"location": loc, "path": path.relative_to(root).as_posix(),
                                       "sha256": digest, "size_bytes": len(data)})
            except (OSError, ValueError, RuntimeError):
                block("缺证据", loc, "无法读取或验证证据文件")
                valid = False
        return valid

    def need(condition, location, reason, category="未核验项"):
        if not condition:
            block(category, location, reason)

    doc, report = _dict(checklist), _dict(report)
    need(doc.get("schema_version") == 1 and type(doc.get("schema_version")) is int,
         "schema_version", "缺少或不支持的模板版本")
    need(_text(doc.get("project_id")), "project_id", "缺项目编号")
    model = _dict(doc.get("model"))
    model_type = model.get("type")
    need(model_type in ("part", "assembly"), "model.type", "本规范仅支持含零件或装配模型的交付")
    original = file_path(model.get("path"), "model.path")
    model_hash = None
    if original is not None:
        try:
            model_hash = hashlib.sha256(original.read_bytes()).hexdigest()
        except OSError:
            pass
    need(model_hash is not None, "model.sha256", "无法复核原始模型文件")
    need(model_hash is not None and model.get("sha256") == model_hash,
         "model.sha256", "登记SHA-256与实际模型文件不一致或未登记")
    deliverable = model.get("deliverable")
    need(deliverable in ("model_only", "model_and_drawing"), "model.deliverable", "交付范围未声明")
    if deliverable == "model_and_drawing":
        file_path(model.get("drawing_path"), "model.drawing_path")
    elif model.get("drawing_path"):
        block("未核验项", "model.drawing_path", "声明仅模型但同时提供图纸，不得跳过图纸核对")

    checks = _dict(doc.get("checks"))
    for name in CHECKS:
        entry = _dict(checks.get(name))
        result = entry.get("result")
        evidence(entry.get("evidence"), f"checks.{name}.evidence")
        may_skip = (name == "assembly" and model_type == "part") or (
            name == "engineering_drawing" and deliverable == "model_only" and not model.get("drawing_path"))
        if result == "不适用":
            need(may_skip and _text(entry.get("reason")), f"checks.{name}", "不可豁免或缺不适用理由")
        elif result != "通过":
            block("未核验项", f"checks.{name}", "检查未通过或未填写；" + str(entry.get("reason", "")))
        elif may_skip:
            block("未核验项", f"checks.{name}", "交付范围不适用，应明确填写不适用及依据")
    need(set(checks) == set(CHECKS), "checks", "缺失或未知检查项")

    method = _dict(doc.get("drawing_method"))
    need(method.get("mode") in ("macro", "screen", "mixed"), "drawing_method.mode", "未声明绘图方式")
    need(_text(method.get("cad_app")) and _text(method.get("cad_version")),
         "drawing_method", "缺 CAD 软件和实际版本（SolidWorks 应含 SP）")
    if _text(method.get("cad_app")) and "solidworks" in method["cad_app"].casefold():
        need(_text(method.get("cad_version")) and "sp" in method["cad_version"].casefold(),
             "drawing_method.cad_version", "SolidWorks 需记录实际SP版本")
    if method.get("mode") in ("macro", "mixed"):
        macros = _list(method.get("macros"))
        need(bool(macros), "drawing_method.macros", "宏或混合方式必须登记使用的全部宏")
        for i, macro in enumerate(macros):
            m = _dict(macro)
            need(_text(m.get("filename")) and _text(m.get("version")), f"macros[{i}]", "缺宏文件名或版本")

    popup = _dict(doc.get("popup_log"))
    need(popup.get("all_events_recorded") is True and isinstance(popup.get("events"), list),
         "popup_log", "必须显式确认完整记录所有弹窗，零弹窗也须声明", "未处理警告")
    for i, raw in enumerate(_list(popup.get("events"))):
        event, loc = _dict(raw), f"popup_log.events[{i}]"
        message = event.get("original_text")
        evidence(event.get("evidence"), loc + ".evidence")
        need(all(_text(event.get(k)) for k in ("original_text", "cause", "action")) and event.get("status") == "已处理",
             loc, "缺原文、原因、处理方式或尚未处理", "未处理警告")
        if _text(message) and any(k.casefold() in message.casefold() for k in POPUP_WARNING_KEYWORDS):
            need(event.get("reported_before_dismissal") is True and _text(event.get("user_decision")),
                 loc, "警告类弹窗必须先报告用户并记录决定，禁止自行关闭", "未处理警告")
            need(evidence(event.get("user_report_evidence"), loc + ".user_report_evidence"),
                 loc, "警告缺向用户报告和决定的证据", "未处理警告")

    if model_type == "assembly":
        assembly = _dict(doc.get("assembly"))
        for field in ("interference_count", "unconstrained_count", "floating_count"):
            need(type(assembly.get(field)) is int and assembly[field] == 0,
                 f"assembly.{field}", "缺零问题的检查记录或存在未解决问题")
        need(assembly.get("mates_verified") is True, "assembly.mates_verified", "配合/自由度未核对")

    update = _dict(doc.get("parameter_update"))
    copy = file_path(update.get("copy_path"), "parameter_update.copy_path")
    need(original is not None and copy is not None and not _same_file(original, copy),
         "parameter_update.copy_path", "必须使用与原始文件不同的副本（不得为链接或同一文件）")
    need(update.get("original_unchanged") is True and update.get("copy_isolated") is True,
         "parameter_update", "未确认原件未修改及副本引用隔离")
    before, changed, restored = (update.get(k) for k in ("before", "changed", "restored"))
    need(_text(update.get("parameter")) and _text(update.get("unit")) and
         all(_number(v) for v in (before, changed, restored)) and before != changed and before == restored,
         "parameter_update", "缺关键参数、单位、有效变更或恢复记录")
    need(update.get("rebuild_changed") == "通过" and update.get("rebuild_restored") == "通过",
         "parameter_update", "修改或恢复后的重建未通过")

    if deliverable == "model_and_drawing":
        drawing = _dict(doc.get("engineering_drawing"))
        for field in ("dimension_chain_closed", "title_block_matches", "parts_list_matches", "critical_dimensions_marked"):
            need(drawing.get(field) is True, f"engineering_drawing.{field}", "缺通过记录")

    # Model evidence determines scope; P0 only supplies the planned identities.
    part_list = _dict(doc.get("part_objects"))
    use_part_list = model_type == "part" and deliverable == "model_only" and bool(part_list.get("source"))
    scope_start = len(blocks)
    scope_name = "part_objects" if use_part_list else "bom"
    bom = part_list if use_part_list else _dict(doc.get("bom"))
    source_model = file_path(bom.get("source_model"), scope_name + ".source_model")
    need(original is not None and source_model is not None and _same_file(original, source_model),
         scope_name + ".source_model", "清单必须来自本次原始模型")
    if use_part_list:
        need(bom.get("source") == "part_feature_tree" and bom.get("all_instances_reconciled") is True,
             scope_name, "须从重开后的特征树及实体文件夹逐项核对")
        for field in ("feature_tree_evidence", "body_folder_evidence"):
            refs = bom.get(field)
            evidence(refs, scope_name + "." + field)
            need(bool(_list(refs)) and all(_text(r) and Path(r).suffix.lower() in IMAGE_EVIDENCE_SUFFIXES
                 for r in _list(refs)), scope_name + "." + field, "必须提供独立截图", "缺证据")
        need(type(bom.get("body_count")) is int and bom["body_count"] > 0,
             scope_name + ".body_count", "无法核验实际实体数量")
        need(bom.get("model_sha256") == model_hash and model_hash is not None,
             scope_name + ".model_sha256", "对象清单须绑定实际模型SHA-256")
    else:
        evidence(bom.get("evidence"), "bom.evidence")
        formats = {"screenshot": IMAGE_EVIDENCE_SUFFIXES, "export": EVIDENCE_EXPORT_SUFFIXES}
        fmt = bom.get("evidence_format")
        need(isinstance(fmt, str) and fmt in formats and any(
            _text(p) and Path(p).suffix.lower() in formats[fmt] for p in _list(bom.get("evidence"))),
            "bom.evidence_format", "必须附BOM截图或导出文件", "缺证据")
        need(bom.get("source") == ("assembly_bom" if model_type == "assembly" else "model_part_table") and
             bom.get("all_instances_reconciled") is True,
             "bom", "需以模型零件表/BOM为源并确认所有实例已逐项转录")
    if not use_part_list and part_list.get("source"):
        block("未核验项", "part_objects", "装配或带图纸的交付必须使用BOM，不得以单零件清单代替")
    objects = {}
    roles = {k: [] for k in ("shaft", "key", "gear", "bearing", "other")}
    for i, raw in enumerate(_list(bom.get("objects"))):
        obj, loc = _dict(raw), f"{scope_name}.objects[{i}]"
        oid, codes = obj.get("id"), obj.get("roles")
        if codes == ["other"] and _text(obj.get("name")) and any(
                word.casefold() in obj["name"].casefold() for word in OTHER_FORBIDDEN_NAME_KEYWORDS):
            block("未核验项", loc, "名称显示为承载或传动件,不得归为other")
            continue
        valid = (_text(oid) and "::" not in oid and oid not in objects and
                 (_text(obj.get("body_name")) if use_part_list else _text(obj.get("bom_row"))) and _text(obj.get("name")) and
                 type(obj.get("quantity")) is int and obj["quantity"] == 1 and
                 isinstance(codes, list) and bool(codes) and
                 all(isinstance(r, str) and r in roles for r in codes) and len(set(codes)) == len(codes) and
                 ("other" not in codes or (codes == ["other"] and _text(obj.get("classification_basis")))))
        if not valid:
            block("未核验项", loc, "BOM实例须有唯一ID、表行、名称、数量1、有效角色；other须说明理由")
            continue
        objects[oid] = obj
        for role in codes:
            roles[role].append(oid)
    if use_part_list:
        body_names = [obj.get("body_name") for obj in objects.values()]
        need(len(set(body_names)) == len(body_names) and bom.get("body_count") == len(objects),
             scope_name + ".body_count", "实体数量与零件清单登记不一致；多余、重复或缺失实体未核验")
    scope_known = len(blocks) == scope_start and bool(objects)
    profile = doc.get("design_type")
    minimum = DESIGN_PROFILES.get(profile) if isinstance(profile, str) else None
    need(minimum is not None and bool(objects), "design_type/BOM", "未知设计类型或空BOM；不得从验算报告反推")
    if profile in ("spur_gear_drive", "two_stage_spur_reducer"):
        need(model_type == "assembly", "model.type", "齿轮传动/减速器须使用装配体BOM及装配检查")
    for role, count in (minimum or {}).items():
        need(len(roles[role]) >= count, f"bom.roles.{role}", f"该设计类型至少需要 {count} 个此类实例", "缺必验项")

    stages = {}
    used_gears = set()
    for i, raw in enumerate(_list(bom.get("gear_stages"))):
        s = _dict(raw)
        sid, pinion, gear = s.get("id"), s.get("pinion_id"), s.get("gear_id")
        if not (_text(sid) and "::" not in sid and sid not in stages and sid not in objects and
                _text(pinion) and _text(gear) and pinion != gear and pinion in roles["gear"] and gear in roles["gear"] and
                pinion not in used_gears and gear not in used_gears and _text(s.get("pairing_basis"))):
            block("未核验项", f"bom.gear_stages[{i}]", "传动级须与BOM齿轮实例一一关联并说明装配配对依据")
            continue
        stages[sid] = s
        used_gears.update((pinion, gear))
    need(used_gears == set(roles["gear"]), "bom.gear_stages", "BOM齿轮缺传动级关联", "缺必验项")
    if profile in ("spur_gear_drive", "two_stage_spur_reducer"):
        need(len(stages) == (2 if profile == "two_stage_spur_reducer" else 1),
             "bom.gear_stages", "传动级数量与设计类型不符", "缺必验项")

    rows = {}
    items = _list(report.get("items"))
    need(bool(items), "report.items", "验算报告为空或格式错误", "缺必验项")
    for i, raw in enumerate(items):
        row, loc = _dict(raw), f"report.items[{i}]"
        rid, kind, field = (row.get(k) for k in ("id", "kind", "field"))
        status = row.get("status")
        if not _good(status):
            block("验算不满足" if status in ("不满足", "不一致") else "未核验项", loc,
                  f"{rid}/{field}: {status}; {row.get('reason', '')}")
        quality = row.get("source_quality")
        if isinstance(quality, str) and quality not in ("verified", "已核验"):
            block("未核验项", loc, "来源质量非已核验（包括估读值）")
        if not all(_text(v) for v in (rid, kind, field)):
            block("未核验项", loc, "验算行缺ID、kind或field")
            continue
        if rid in rows and kind != rows[rid][0]:
            block("未核验项", loc, "同一ID声明不同kind")
            continue
        group = rows.setdefault(rid, (kind, {}))[1]
        if field in group:
            block("未核验项", loc, "同一ID重复字段")
        group[field] = row
    need(report.get("overall") == "整体通过", "report.overall", "验算报告未整体通过",
         "验算不满足" if any(_dict(x).get("status") in ("不满足", "不一致") for x in items) else "未核验项")

    plans = report.get("planned_ids")
    if plans is None:
        # Legacy P0 id=planned_id::kind is an existing pre-CAD declaration.
        plans = sorted({rid.split("::", 1)[0] for rid in rows if "::" in rid})
    valid_plans = isinstance(plans, list) and all(_text(v) and "::" not in v for v in plans)
    need(valid_plans and bool(plans) and len(set(plans)) == len(plans), "report.planned_ids", "缺有效且唯一的P0计划编号")
    planned = set(plans) if valid_plans else set()
    mappings = {}
    for oid, obj in {**objects, **stages}.items():
        pid = obj.get("planned_id")
        if not (_text(pid) and pid in planned and pid not in mappings.values()):
            block("未核验项", f"{scope_name}.objects/{oid}/planned_id", "计划编号缺失、未知或重复")
        else:
            mappings[oid] = pid
    need(set(mappings.values()) == planned, scope_name + ".planned_id", "计划编号与实际对象/传动级未一一对应")
    for rid, (kind, _) in rows.items():
        if "::" in rid:
            need(rid == f"{rid.split('::', 1)[0]}::{kind}" and rid.split("::", 1)[0] in planned,
                 "report.items/" + rid, "P0验算编号未关联计划对象")
        else:
            need(False, "report.items/" + rid, "P1要求P0验算编号为planned_id::kind")

    def report_id(oid, kind):
        return f"{mappings.get(oid, oid)}::{kind}"

    required, dims = set(), set()
    def add(oid, *kinds):
        required.update((oid, kind) for kind in kinds)
    for oid in roles["shaft"]:
        add(oid, "shaft_torsion_min_diameter", "shaft_bending_torsion")
        if profile in ("spur_gear_drive", "two_stage_spur_reducer"):
            # One stage result may supply a complete shaft state, or three independent rows.
            if report_id(oid, "stage") in rows:
                add(oid, "stage")
            else:
                add(oid, "shaft_power", "shaft_speed", "shaft_torque")
    for oid in roles["key"]:
        add(oid, "parallel_key")
    for oid in roles["bearing"]:
        add(oid, "rolling_bearing_life")
    for sid in stages:
        add(sid, "stage", "gear_ratio", "speed_ratio", "spur_center_distance", "spur_gear_strength")
        dims.update((sid, kind, field, unit) for kind, field, unit in STAGE_DIMENSIONS)
    for role, spec in ROLE_DIMENSIONS.items():
        for oid in roles[role]:
            dims.update((oid, kind, field, unit) for kind, field, unit in spec)
    missing = []
    for oid, kind in sorted(required):
        rid = report_id(oid, kind)
        group = rows.get(rid)
        if group is None or group[0] != kind:
            missing.append({"object_id": oid, "kind": kind, "report_id": rid})
            block("缺必验项", rid, "未声明的必验项")
        else:
            absent = set(REQUIRED_FIELDS[kind]) - set(group[1])
            if absent:
                missing.append({"object_id": oid, "kind": kind, "report_id": rid, "fields": sorted(absent)})
                block("缺必验项", rid, "未声明的必验字段: " + ", ".join(sorted(absent)))
            if kind not in UNIMPLEMENTED_KINDS:
                for field in REQUIRED_FIELDS[kind]:
                    row = group[1].get(field)
                    if row is not None:
                        need(_number(row.get("submitted")) and
                             _number(row.get("minimum_required") if row.get("status") == "满足" else row.get("calculated")) and
                             _text(row.get("source")) and _text(row.get("input_source")),
                             f"{rid}/{field}", "缺P0提交值、复算/最低需求值或来源记录")
        if kind in UNIMPLEMENTED_KINDS:
            block("未核验项", rid, "现有独立验算CLI尚不支持该必验项")

    # Extra verified dimension declarations from P0 are mandatory as well.
    for oid, pid in mappings.items():
        for rid, (kind, group) in rows.items():
            if rid != f"{pid}::{kind}":
                continue
            for row in group.values():
                for field, spec in _dict(row.get("geometry_values")).items():
                    spec = _dict(spec)
                    if _text(field) and _text(spec.get("unit")):
                        dims.add((oid, kind, field, spec["unit"]))
    readbacks = {}
    choices = []
    for i, raw in enumerate(_list(doc.get("critical_dimensions"))):
        entry, loc = _dict(raw), f"critical_dimensions[{i}]"
        oid, kind, field, unit = (entry.get(k) for k in ("object_id", "kind", "field", "unit"))
        readback_evidence = evidence(entry.get("evidence"), loc + ".evidence")
        if not all(_text(v) for v in (oid, kind, field, unit)) or oid not in set(objects) | set(stages):
            block("未核验项", loc, "尺寸读回缺有效BOM对象、kind、字段或单位")
            continue
        key = (oid, kind, field, unit)
        if key in readbacks:
            block("未核验项", loc, "重复尺寸记录")
        category = entry.get("category")
        rid = report_id(oid, kind)
        group = rows.get(rid)
        row = group[1].get(field) if group is not None and group[0] == kind else None
        geometry = {}
        if group is not None and group[0] == kind:
            for report_row in group[1].values():
                geometry.update(_dict(report_row.get("geometry_values")))
        required_dimension = any((oid, kind, field) == d[:3] for d in dims)
        if category == "design_choice":
            # Cannot reclassify a P0 or required dimension (even with another unit).
            eligible = not required_dimension and row is None and field not in geometry
            need(eligible, loc, "design_choice不得替代P0/必验尺寸")
            tolerance_ok = _comparison_tolerance_ok(unit, entry.get("model_value"), entry.get("design_value"),
                                                    entry.get("comparison_tolerance"), entry.get("tolerance_basis"))
            need(tolerance_ok, loc + ".comparison_tolerance", "容差超上限、为负、非有限值、单位未登记或依据为空")
            ok = (eligible and readback_evidence and entry.get("report_value") is None and
                  tolerance_ok and
                  _comparison_delta_ok(entry["model_value"], entry["design_value"], entry["comparison_tolerance"]) and
                  _text(entry.get("model_locator")) and _text(entry.get("design_basis")) and
                  entry.get("result") == "通过")
            need(ok, loc, "design_choice须有独立证据、实测值、设计值、定位与依据且对照一致")
            if ok:
                choices.append({"object_id": oid, "kind": kind, "field": field, "unit": unit,
                                "model_value": entry["model_value"], "design_value": entry["design_value"], "model_locator": entry["model_locator"],
                                "说明": "未经强度验算的设计取值"})
            readbacks[key] = entry
            continue
        need(category == "verified", loc, "尺寸类别须为verified或design_choice")
        if category == "verified":
            readbacks[key] = entry
        if field == "model" and kind == "rolling_bearing_life" and group is not None and group[0] == kind:
            row = group[1].get("basic_dynamic_capacity_n")
            reference = row.get("model") if row else None
        elif field in geometry:
            spec = _dict(geometry[field])
            reference = spec.get("value")
            row = next((r for r in group[1].values() if field in _dict(r.get("geometry_values"))), None)
            need(spec.get("unit") == unit, loc, "P0几何字段单位不一致")
        else:
            reference = row.get("submitted") if row else None
            if row and row.get("unit") is not None:
                need(row["unit"] == unit, loc, "P0提交值单位不一致")
        stated, actual = entry.get("report_value"), entry.get("model_value")
        tol = entry.get("comparison_tolerance")
        if field == "model":
            tolerance_ok = unit == "型号" and _number(tol) and tol == 0 and _text(entry.get("tolerance_basis"))
            consistent = tolerance_ok and _text(reference) and reference == stated == actual
        else:
            tolerance_ok = _comparison_tolerance_ok(unit, actual, reference, tol, entry.get("tolerance_basis"))
            consistent = (tolerance_ok and _number(stated) and reference == stated and _comparison_delta_ok(actual, stated, tol))
        need(tolerance_ok, loc + ".comparison_tolerance", "容差超上限、为负、非有限值、单位未登记或依据为空")
        need(consistent and entry.get("result") == "通过" and row is not None and _good(row.get("status")),
             loc, "读回值、报告提交值、单位/容差依据或对照结果不完整/不一致")
    verified_keys = {key for key, entry in readbacks.items() if entry.get("category") == "verified"}
    for oid, kind, field, unit in sorted(dims - verified_keys):
        block("未核验项", f"{oid}::{kind}/{field}", f"缺关键尺寸读回（{unit}）")
    need(bool(readbacks), "critical_dimensions", "不可用空尺寸列表代替读回")

    return {"overall": "未完成" if blocks else "记录完整", "说明": DISCLAIMER,
            "blockers": blocks, "未声明的必验项": missing if scope_known else "范围未确定",
            "未经强度验算的设计取值": choices, "model_sha256": model_hash, "evidence_files": evidence_files}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checklist", type=Path)
    parser.add_argument("verification_report", type=Path)
    args = parser.parse_args(argv)
    try:
        checklist = json.loads(args.checklist.read_text(encoding="utf-8-sig"))
        report = json.loads(args.verification_report.read_text(encoding="utf-8-sig"))
        result = verify_records(checklist, report, base_dir=args.checklist.resolve().parent)
    except (OSError, ValueError, TypeError, OverflowError, RuntimeError) as exc:
        result = {"overall": "未完成", "说明": DISCLAIMER,
                  "blockers": [{"category": "未核验项", "location": "input", "reason": str(exc)}],
                  "未声明的必验项": "范围未确定", "evidence_files": []}
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    return 0 if result["overall"] == "记录完整" else 1


if __name__ == "__main__":
    raise SystemExit(main())
