#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "pillow>=10.0.0",
#   "cairosvg>=2.7.1",
# ]
# ///
"""以原子暂存方式编排 SVG 的 schema、结构、语言、颜色与几何校验。"""
import subprocess
import json
import os
import argparse
import re
import sys
import hashlib
import shlex
import secrets
import shutil
import tempfile
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

# 推断技能根目录
SKILL_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_ROOT / "scripts"
VALIDATE_SVG_SCRIPT = SCRIPTS_DIR / "validate_svg.py"
GEOMETRY_SCRIPT = SCRIPTS_DIR / "validate_geometry.py"
COLOR_SCRIPT = SCRIPTS_DIR / "validate_color.py"
LANGUAGE_SCRIPT = SCRIPTS_DIR / "validate_language.py"
FIX_SVG_SCRIPT = SCRIPTS_DIR / "fix_svg.py"
OPTIMIZE_SVG_SCRIPT = SCRIPTS_DIR / "optimize_svg.py"

EPILOG = """示例：
  python3 scripts/run_pipeline.py --svg /tmp/draft.svg --plan out.layout.json --output-svg out.svg --cleanup-draft --strict --json
  python3 scripts/run_pipeline.py --svg out.svg --plan out.layout.json --in-place --strict --json

退出码：
  0  SUCCESS（所有校验门禁与优化均通过）
  1  FAILED（达到最大重试次数或流水线停滞）
  2  FAILED（校验器崩溃或报告解析错误）
  3  REPAIR_REQUIRED（校验门禁失败；请查看输出中的 errors）
  4  PARTIAL_SUCCESS / POST_PROCESS_FAIL（SVG 已就绪，位图转换失败）
"""

AUTO_FIXABLE = ["E_VIEWBOX_MISSING", "E_VIEWBOX_INVALID", "E_A11Y_MISSING", "E_SECURITY_STYLE_CONTENT"]
ID_RE = re.compile(r"^[a-z0-9-]+$")
PORT_REF_RE = re.compile(r"^[a-z0-9-]+\.[a-z0-9-]+$")
HEX6_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
VIEWBOX_RE = re.compile(r"^-?\d+(\.\d+)? -?\d+(\.\d+)? \d+(\.\d+)? \d+(\.\d+)?$")


@contextmanager
def staging_dir(fallback_parent):
    """生成一个可写的暂存目录；当系统临时目录受限时，回退到输出文件旁边的目录。"""
    temp_ctx = None
    stage_path = None
    try:
        temp_ctx = tempfile.TemporaryDirectory()
        stage_path = Path(temp_ctx.name)
        probe = stage_path / ".write-probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
    except Exception:
        if temp_ctx is not None:
            try:
                temp_ctx.cleanup()
            except Exception:
                pass
        temp_ctx = None
        stage_path = Path(fallback_parent) / f".svga-stage-{os.getpid()}-{secrets.token_hex(4)}"
        stage_path.mkdir(parents=True, exist_ok=True)
        probe = stage_path / ".write-probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
        print(f"[*] 暂存回退（系统临时目录受限）：{stage_path}", file=sys.stderr)
    try:
        yield str(stage_path)
    finally:
        if stage_path is not None:
            shutil.rmtree(stage_path, ignore_errors=True)
        if temp_ctx is not None:
            try:
                temp_ctx.cleanup()
            except Exception:
                pass


def get_file_hash(path):
    try:
        with open(path, 'rb') as f:
            return hashlib.md5(f.read()).hexdigest()
    except Exception:
        return None


def run_cmd(cmd, env=None):
    res = subprocess.run(cmd, capture_output=True, text=True, env=env)
    return res.returncode, res.stdout, res.stderr


def _is_num(val):
    return isinstance(val, (int, float)) and not isinstance(val, bool)


def validate_layout_plan_schema(plan_path):
    """与 assets/layout-plan.schema.json 对齐的轻量级标准库校验器。"""
    try:
        plan = json.loads(Path(plan_path).read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"解析布局计划 JSON 失败：{exc}"]

    if not isinstance(plan, dict):
        return ["布局计划的根节点必须是 JSON 对象"]

    errors = []
    allowed_root = {
        "canvas", "metadata", "slots", "creative_zone", "palette",
        "color_system", "layout_constraints", "zones", "nodes", "text_boxes", "edges",
    }
    required_root = {"canvas", "metadata", "palette", "color_system", "nodes", "text_boxes"}
    for key in sorted(required_root - set(plan.keys())):
        errors.append(f"缺少必需的根字段：{key}")
    for key in sorted(set(plan.keys()) - allowed_root):
        errors.append(f"存在未预期的根字段：{key}")

    canvas = plan.get("canvas")
    if isinstance(canvas, dict):
        for k in set(canvas.keys()) - {"viewBox", "aspect_ratio", "safe_area"}:
            errors.append(f"存在未预期的 canvas 字段：{k}")
        vb = canvas.get("viewBox")
        if not isinstance(vb, str) or not VIEWBOX_RE.match(vb):
            errors.append("canvas.viewBox 缺失或格式错误")
        if "aspect_ratio" in canvas and canvas["aspect_ratio"] not in {"16:9", "4:3", "1:1", "2.4:1", "2.35:1", "custom"}:
            errors.append(f"无效的 canvas.aspect_ratio：{canvas.get('aspect_ratio')}")
        sa = canvas.get("safe_area")
        if not isinstance(sa, dict) or not all(k in sa and _is_num(sa[k]) for k in ("x", "y", "width", "height")):
            errors.append("canvas.safe_area 必须包含数值型的 x、y、width、height")
    elif "canvas" in plan:
        errors.append("canvas 必须是对象")

    meta = plan.get("metadata")
    if isinstance(meta, dict):
        for k in set(meta.keys()) - {"theme", "platform", "language", "background_style"}:
            errors.append(f"存在未预期的 metadata 字段：{k}")
        if meta.get("theme") not in {"bg_dark", "bg_light", "dark", "light"}:
            errors.append(f"无效的 metadata.theme：{meta.get('theme')}")
        if not isinstance(meta.get("platform"), str):
            errors.append("metadata.platform 必须是字符串")
        if "language" in meta and meta["language"] not in {"zh", "en", "mixed"}:
            errors.append(f"无效的 metadata.language：{meta['language']}")
        if "background_style" in meta and meta["background_style"] not in {"dot", "line", "solid"}:
            errors.append(f"无效的 metadata.background_style：{meta['background_style']}")

    palette = plan.get("palette")
    if isinstance(palette, dict):
        for k in set(palette.keys()) - {"background", "primary", "text"}:
            errors.append(f"存在未预期的 palette 字段：{k}")
        for k in ("background", "primary", "text"):
            if not isinstance(palette.get(k), str) or not HEX6_RE.match(palette[k]):
                errors.append(f"palette.{k} 必须是 6 位十六进制颜色")

    cs = plan.get("color_system")
    if isinstance(cs, dict):
        for k in set(cs.keys()) - {"theme", "diagram_type", "role_map", "custom_tokens"}:
            errors.append(f"存在未预期的 color_system 字段：{k}")
        if cs.get("theme") not in {"bg_dark", "bg_light", "dark", "light"}:
            errors.append(f"无效的 color_system.theme：{cs.get('theme')}")
        if not isinstance(cs.get("role_map"), dict):
            errors.append("color_system.role_map 必须是对象")
        if "custom_tokens" in cs:
            ct = cs.get("custom_tokens")
            if not isinstance(ct, dict) or any(not isinstance(v, str) or not HEX6_RE.match(v) for v in ct.values()):
                errors.append("color_system.custom_tokens 必须是将 token 名称映射到 6 位十六进制颜色的对象")

    for idx, zone in enumerate(plan.get("zones", []) if isinstance(plan.get("zones"), list) else []):
        if not isinstance(zone, dict):
            errors.append(f"zones[{idx}] 必须是对象")
            continue
        for k in set(zone.keys()) - {"id", "rect", "parent_zone", "nodes", "label", "padding"}:
            errors.append(f"存在未预期的 zones[{idx}] 字段：{k}")
        if not isinstance(zone.get("id"), str) or not ID_RE.match(zone["id"]):
            errors.append(f"无效的 zones[{idx}].id：{zone.get('id')}")
        r = zone.get("rect")
        if not isinstance(r, dict) or not all(k in r and _is_num(r[k]) for k in ("x", "y", "w", "h")) or r["w"] <= 0 or r["h"] <= 0:
            errors.append(f"无效的 zones[{idx}].rect")
        if "parent_zone" in zone and (not isinstance(zone["parent_zone"], str) or not ID_RE.match(zone["parent_zone"])):
            errors.append(f"无效的 zones[{idx}].parent_zone：{zone.get('parent_zone')}")

    for idx, node in enumerate(plan.get("nodes", []) if isinstance(plan.get("nodes"), list) else []):
        if not isinstance(node, dict):
            errors.append(f"nodes[{idx}] 必须是对象")
            continue
        for k in set(node.keys()) - {"id", "rect", "padding", "reserved", "ports"}:
            errors.append(f"存在未预期的 nodes[{idx}] 字段：{k}")
        if not isinstance(node.get("id"), str) or not ID_RE.match(node["id"]):
            errors.append(f"无效的 nodes[{idx}].id：{node.get('id')}")
        r = node.get("rect")
        if not isinstance(r, dict) or not all(k in r and _is_num(r[k]) for k in ("x", "y", "w", "h")) or r["w"] <= 0 or r["h"] <= 0:
            errors.append(f"无效的 nodes[{idx}].rect")
        if not isinstance(node.get("ports"), dict):
            errors.append(f"nodes[{idx}].ports 必须是对象")

    for idx, tb in enumerate(plan.get("text_boxes", []) if isinstance(plan.get("text_boxes"), list) else []):
        if not isinstance(tb, dict):
            errors.append(f"text_boxes[{idx}] 必须是对象")
            continue
        for k in set(tb.keys()) - {"id", "node", "zone", "role", "rect", "reserved_overlap"}:
            errors.append(f"存在未预期的 text_boxes[{idx}] 字段：{k}")
        if "role" in tb and tb["role"] not in {"default", "legend", "zone_label"}:
            errors.append(f"无效的 text_boxes[{idx}].role：{tb.get('role')}")
        if not isinstance(tb.get("id"), str) or not ID_RE.match(tb["id"]):
            errors.append(f"无效的 text_boxes[{idx}].id：{tb.get('id')}")
        r = tb.get("rect")
        if not isinstance(r, dict) or not all(k in r and _is_num(r[k]) for k in ("x", "y", "w", "h")) or r["w"] <= 0 or r["h"] <= 0:
            errors.append(f"无效的 text_boxes[{idx}].rect")

    for idx, edge in enumerate(plan.get("edges", []) if isinstance(plan.get("edges"), list) else []):
        if not isinstance(edge, dict):
            errors.append(f"edges[{idx}] 必须是对象")
            continue
        for k in set(edge.keys()) - {"id", "from", "to", "directed", "route", "waypoints", "min_clearance"}:
            errors.append(f"存在未预期的 edges[{idx}] 字段：{k}")
        if not isinstance(edge.get("id"), str) or not ID_RE.match(edge["id"]):
            errors.append(f"无效的 edges[{idx}].id：{edge.get('id')}")
        for end_key in ("from", "to"):
            if not isinstance(edge.get(end_key), str) or not PORT_REF_RE.match(edge[end_key]):
                errors.append(f"无效的 edges[{idx}].{end_key}：{edge.get(end_key)}")
        if edge.get("route") not in {"straight", "orthogonal", "bezier"}:
            errors.append(f"无效的 edges[{idx}].route：{edge.get('route')}")
        wps = edge.get("waypoints")
        if not isinstance(wps, list) or len(wps) < 2:
            errors.append(f"edges[{idx}].waypoints 必须至少包含 2 个点")

    return errors


def run_plan_gates(working_svg, plan_path, strict, json_mode=False):
    gates = [
        ("language", LANGUAGE_SCRIPT),
        ("color", COLOR_SCRIPT),
        ("geometry", GEOMETRY_SCRIPT),
    ]
    gate_results = {}
    for name, script_path in gates:
        cmd = [sys.executable, str(script_path), "--svg", working_svg, "--plan", plan_path, "--json"]
        if strict:
            cmd.append("--strict")
        ret, stdout, stderr = run_cmd(cmd)
        parsed = None
        if stdout.strip():
            try:
                parsed = json.loads(stdout.strip())
            except Exception:
                parsed = {"raw": stdout.strip()}
        gate_results[name] = parsed or {"status": "PASS" if ret == 0 else "FAIL"}
        if not json_mode and stdout.strip() and (name != "geometry" or ret != 0):
            print(stdout.strip())
        if ret != 0:
            if stderr.strip():
                print(stderr.strip(), file=sys.stderr)
            return False, name, gate_results
        if not json_mode:
            print(f"{name}_status: PASS")
        else:
            print(f"[*] {name}_status: PASS", file=sys.stderr)
    return True, None, gate_results


def main():
    parser = argparse.ArgumentParser(
        description="工业级 SVG 编排器（原子暂存、迭代合并与完整复验）。",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--svg", required=True, help="输入 SVG 草稿或文件路径")
    parser.add_argument("--plan", help="布局计划 JSON 的路径")
    parser.add_argument("--slug", default="asset", help="用于命名带时间戳输出文件的资源 slug")
    parser.add_argument("--strict", action="store_true", help="在所有校验器中启用严格模式")
    parser.add_argument("--json", action="store_true", help="向 stdout 输出单条结构化 JSON 摘要（诊断信息写入 stderr）")
    parser.add_argument("--max-retries", type=int, default=3, help="自动修复的最大重试次数（默认：3）")
    parser.add_argument("--repair-cmd", help="用于修复错误的外部命令")
    parser.add_argument("--export-format", default="svg", choices=["svg", "png", "all"], help="导出格式（默认：svg）")
    parser.add_argument("--in-place", action="store_true", help="原子地原地更新 --svg，而不是创建带时间戳的副本")
    parser.add_argument("--output-svg", default=None, help="目标 SVG 的规范路径（跨迭代覆盖，而不是创建带时间戳的副本）")
    parser.add_argument("--cleanup-draft", action="store_true", help="校验成功后删除输入的 --svg 草稿文件（仅当它与目标文件不同）")
    parser.add_argument("--supersede", action="append", default=[], help="新交付物成功生成后要删除的旧 SVG 路径（可多个）")
    parser.add_argument("--merge-same-slug", action="store_true", help="成功后删除输出目录中较旧的 YYYYMMDD_HHMMSS_<slug>.svg 交付物")
    parser.add_argument("--keep-failed", action="store_true", help="将失败的暂存 SVG 保留在输出目录中以便调试")
    parser.add_argument("--output-dir", default=os.environ.get("SVG_ARCHITECT_WORKSPACE", os.path.join(os.path.expanduser("~"), "Documents", "workspace", "svg-architect")), help="既未设置 --in-place 也未设置 --output-svg 时使用的输出目录")
    args = parser.parse_args()

    if args.in_place and args.output_svg:
        parser.error("--in-place 与 --output-svg 互斥")

    source_svg = Path(args.svg).resolve()
    out_dir = Path(args.output_dir).resolve()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    target_filename = f"{timestamp}_{args.slug}"

    if args.in_place:
        target_svg = source_svg
        target_png = source_svg.with_suffix(".png")
        out_dir = target_svg.parent
    elif args.output_svg:
        target_svg = Path(args.output_svg).resolve()
        target_png = target_svg.with_suffix(".png")
        out_dir = target_svg.parent
    else:
        target_svg = out_dir / f"{target_filename}.svg"
        target_png = out_dir / f"{target_filename}.png"

    out_dir.mkdir(parents=True, exist_ok=True)

    if args.plan:
        schema_errors = validate_layout_plan_schema(args.plan)
        if schema_errors:
            print(json.dumps({
                "status": "FAIL",
                "gate": "plan_schema",
                "errors": [{"code": "E_PLAN_SCHEMA_INVALID", "message": msg} for msg in schema_errors],
            }, ensure_ascii=False, indent=2))
            sys.exit(3)

    with staging_dir(out_dir) as stage_dir:
        stage_svg_path = Path(stage_dir) / f"{target_filename}.svg"
        stage_png_path = Path(stage_dir) / f"{target_filename}.png"
        shutil.copy(args.svg, stage_svg_path)
        working_svg = str(stage_svg_path.resolve())

        print(f"[*] 流水线暂存：{working_svg}", file=sys.stderr)
        attempt = 0
        attempt_history = set()
        gate_reports = {}

        def abort_with_code(code, fail_payload=None):
            if args.keep_failed and stage_svg_path.exists():
                failed_path = out_dir / f"{target_filename}.failed.svg"
                shutil.copy(stage_svg_path, failed_path)
                print(f"[*] 失败草稿已保留至：{failed_path}", file=sys.stderr)
            if args.json and fail_payload is not None:
                print(json.dumps(fail_payload, ensure_ascii=False, indent=2))
            sys.exit(code)

        while attempt <= args.max_retries:
            val_cmd = [sys.executable, str(VALIDATE_SVG_SCRIPT), '--svg', working_svg, '--json']
            if args.plan:
                val_cmd.extend(['--plan', args.plan])
            if args.strict:
                val_cmd.append('--strict')

            _, stdout, stderr = run_cmd(val_cmd)
            try:
                report = json.loads(stdout.strip())
            except Exception:
                if stderr.strip():
                    print(stderr.strip(), file=sys.stderr)
                abort_with_code(2, {"status": "FAILED", "gate": "svg", "reason": "校验器输出的 JSON 格式错误"})

            gate_reports["svg"] = report
            if report['status'] == 'PASS':
                if args.plan:
                    ok, failed_gate, plan_gate_reports = run_plan_gates(working_svg, args.plan, args.strict, json_mode=args.json)
                    gate_reports.update(plan_gate_reports)
                    if not ok:
                        failed_rep = plan_gate_reports.get(failed_gate, {})
                        abort_with_code(3, {
                            "status": "FAIL",
                            "gate": failed_gate,
                            "errors": failed_rep.get("errors", []),
                            "gates": gate_reports,
                        })
                break

            errors = [e['code'] for e in report['errors']]
            file_hash = get_file_hash(working_svg)
            state_id = hashlib.md5(f"{sorted(errors)}_{file_hash}".encode()).hexdigest()
            if state_id in attempt_history:
                if not args.json:
                    print(stdout.strip())
                abort_with_code(1, {"status": "FAIL", "gate": "svg", "errors": report.get("errors", [])})
            attempt_history.add(state_id)

            fixable = [e for e in errors if e in AUTO_FIXABLE]
            non_fixable = [e for e in errors if e not in AUTO_FIXABLE]

            if fixable:
                fix_cmd = [sys.executable, str(FIX_SVG_SCRIPT), '--svg', working_svg, '--errors', ','.join(fixable)]
                if args.plan:
                    fix_cmd.extend(['--plan', args.plan])
                run_cmd(fix_cmd)
                attempt += 1
                continue

            if non_fixable:
                if args.repair_cmd:
                    env = os.environ.copy()
                    env['SVG_ERRORS'] = ','.join(non_fixable)
                    env['SVG_PATH'] = working_svg
                    run_cmd(shlex.split(args.repair_cmd), env=env)
                    attempt += 1
                    continue
                else:
                    if not args.json:
                        print(stdout.strip())
                    abort_with_code(3, {"status": "FAIL", "gate": "svg", "errors": report.get("errors", [])})
            attempt += 1

        # 最终门禁：在暂存目录中执行后处理
        pp_cmd = [
            sys.executable, str(OPTIMIZE_SVG_SCRIPT), working_svg,
            '--output', working_svg, '--png', str(stage_png_path.resolve()),
            '--format', args.export_format, '--json',
        ]
        _, pp_out, _ = run_cmd(pp_cmd)

        try:
            pp_report = json.loads(pp_out.strip())
        except Exception:
            if not args.json:
                print("status: FAILED")
                print("[💥] 后处理报告格式错误或为空。")
            abort_with_code(4, {"status": "FAILED", "gate": "optimize", "reason": "后处理报告格式错误"})

        # 若 svgo 修改了 SVG，则重新校验
        if pp_report.get('details', {}).get('svgo') == 'SUCCESS':
            reval_cmd = [sys.executable, str(VALIDATE_SVG_SCRIPT), '--svg', working_svg, '--json']
            if args.plan:
                reval_cmd.extend(['--plan', args.plan])
            if args.strict:
                reval_cmd.append('--strict')
            _, reval_out, _ = run_cmd(reval_cmd)
            try:
                reval_report = json.loads(reval_out.strip())
            except Exception:
                abort_with_code(2, {"status": "FAILED", "gate": "post_svgo_svg"})
            if reval_report.get('status') != 'PASS':
                if not args.json:
                    print(reval_out.strip())
                abort_with_code(3, {"status": "FAIL", "gate": "post_svgo_svg", "errors": reval_report.get("errors", [])})
            if args.plan:
                ok, failed_gate, plan_gate_reports = run_plan_gates(working_svg, args.plan, args.strict, json_mode=args.json)
                if not ok:
                    abort_with_code(3, {"status": "FAIL", "gate": f"post_svgo_{failed_gate}", "gates": plan_gate_reports})

        def finalize_cleanup():
            cleaned = []
            if args.cleanup_draft and source_svg.exists() and source_svg != target_svg.resolve():
                source_svg.unlink()
                cleaned.append(str(source_svg))
            for prev_raw in args.supersede:
                for item in prev_raw.split(","):
                    item = item.strip()
                    if not item:
                        continue
                    prev_p = Path(item).resolve()
                    if prev_p.exists() and prev_p != target_svg.resolve() and prev_p.suffix.lower() == ".svg":
                        prev_p.unlink()
                        cleaned.append(str(prev_p))
            if args.merge_same_slug and not (args.in_place or args.output_svg):
                ts_re = re.compile(rf"^\d{{8}}_\d{{6}}_{re.escape(args.slug)}\.svg$")
                for candidate in out_dir.iterdir():
                    if candidate.is_file() and ts_re.match(candidate.name) and candidate.resolve() != target_svg.resolve():
                        candidate.unlink()
                        cleaned.append(str(candidate.resolve()))
                        png_cand = candidate.with_suffix(".png")
                        if png_cand.exists() and png_cand.resolve() != target_png.resolve():
                            png_cand.unlink()
                            cleaned.append(str(png_cand.resolve()))
            return cleaned

        if pp_report['status'] == 'SUCCESS':
            shutil.copy(stage_svg_path, target_svg)
            if args.export_format in ["png", "all"] and stage_png_path.exists():
                shutil.copy(stage_png_path, target_png)
            cleaned_files = finalize_cleanup()
            svg_abs = str(target_svg.resolve())
            png_abs = str(target_png.resolve()) if args.export_format in ["png", "all"] else None
            if args.json:
                print(json.dumps({
                    "status": "SUCCESS",
                    "svg_abs_path": svg_abs,
                    "png_abs_path": png_abs,
                    "cleaned_process_files": cleaned_files,
                    "post_process": pp_report.get("details", {}),
                }, ensure_ascii=False, indent=2))
            else:
                print(f"svg_abs_path: {svg_abs}")
                if png_abs:
                    print(f"png_abs_path: {png_abs}")
                if cleaned_files:
                    print(f"cleaned_process_files: {json.dumps(cleaned_files, ensure_ascii=False)}")
                print("status: SUCCESS")
            sys.exit(0)
        elif pp_report['status'] == 'PARTIAL_SUCCESS':
            shutil.copy(stage_svg_path, target_svg)
            cleaned_files = finalize_cleanup()
            svg_abs = str(target_svg.resolve())
            if args.json:
                print(json.dumps({
                    "status": "PARTIAL_SUCCESS",
                    "svg_abs_path": svg_abs,
                    "cleaned_process_files": cleaned_files,
                    "reason": "位图转换失败。",
                }, ensure_ascii=False, indent=2))
            else:
                print(f"svg_abs_path: {svg_abs}")
                if cleaned_files:
                    print(f"cleaned_process_files: {json.dumps(cleaned_files, ensure_ascii=False)}")
                print("status: PARTIAL_SUCCESS")
                print("reason: 位图转换失败。")
            sys.exit(4)
        else:
            if not args.json:
                print("status: FAILED")
                print(f"reason: {pp_report}")
            abort_with_code(4, {"status": "FAILED", "reason": pp_report})


if __name__ == "__main__":
    main()
