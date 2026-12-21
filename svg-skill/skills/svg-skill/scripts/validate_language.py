#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""强制执行本技能中文优先的可见文本策略。"""
import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ASCII_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9_+#./:-]*")
EPILOG = """示例：
  python3 scripts/validate_language.py --svg out.svg --plan out.layout.json --strict --json

退出码：
  0  PASS（所有可见文本均符合 metadata.language 策略）
  1  FAIL（存在未获批准的英文 token、无效的 data-svga-text-kind，或 XML 错误）
"""
def error(code, message, text_id=None):
    item = {"code": code, "message": message}
    if text_id:
        item["text_id"] = text_id
    return item


def local_tag(elem):
    return elem.tag.split("}")[-1].lower()


def visible_text_nodes(root):
    nodes = []
    for elem in root.iter():
        tag = local_tag(elem)
        if tag in {"title", "desc", "text"}:
            nodes.append((elem, elem.attrib.get("data-svga-text", tag)))
    return nodes


def has_tspan_kind(elem):
    return any(
        child is not elem and local_tag(child) == "tspan" and "data-svga-text-kind" in child.attrib
        for child in elem.iter()
    )


def iter_annotated_segments(elem, active_kind=None, honor_root_kind=True):
    """按每个 tspan 的 data-svga-text-kind 生成（文本, 类型）二元组。"""
    elem_kind = elem.attrib.get("data-svga-text-kind") if honor_root_kind else None
    current_kind = elem_kind if elem_kind is not None else active_kind
    if elem.text:
        yield elem.text, current_kind
    for child in elem:
        if local_tag(child) == "tspan":
            yield from iter_annotated_segments(child, active_kind=current_kind, honor_root_kind=True)
        else:
            child_text = "".join(child.itertext())
            if child_text:
                yield child_text, current_kind
        if child.tail:
            yield child.tail, current_kind


def check_fragment(text, kind, text_id, preserved, allowed_kinds, translate_map, errors):
    cleaned = text.strip()
    if not cleaned:
        return
    if kind:
        if kind not in allowed_kinds:
            errors.append(error(
                "E_LANGUAGE_KIND_INVALID",
                f"不支持的文本类型：{kind!r}。允许的类型：{', '.join(sorted(allowed_kinds))}",
                text_id,
            ))
        return
    tokens = ASCII_TOKEN_RE.findall(cleaned)
    unknown = [token for token in tokens if token.lower() not in preserved]
    if unknown:
        annotated = []
        for tok in unknown:
            suggestion = translate_map.get(tok.lower())
            annotated.append(f"{tok}（建议：'{suggestion}'）" if suggestion else tok)
        errors.append(error(
            "E_LANGUAGE_DEFAULT_NOT_ZH",
            f"可见文本在 zh 模式下包含未列入允许清单的英文 token：{', '.join(annotated)}。"
            f"请翻译普通英文，或用 <tspan data-svga-text-kind='...'> 包裹技术术语。",
            text_id,
        ))


def main():
    parser = argparse.ArgumentParser(
        description="根据中文优先的语言策略校验 SVG 可见文本。",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--svg", required=True, help="SVG 文件路径")
    parser.add_argument("--plan", required=True, help="布局方案 JSON 的路径")
    parser.add_argument(
        "--policy",
        default=str(Path(__file__).resolve().parent.parent / "assets" / "language-policy.json"),
        help="language-policy.json 的路径（默认：assets/language-policy.json）",
    )
    parser.add_argument("--strict", action="store_true", help="启用严格检查")
    parser.add_argument("--json", action="store_true", help="向标准输出打印 JSON 报告")
    args = parser.parse_args()

    plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    policy = json.loads(Path(args.policy).read_text(encoding="utf-8"))
    language = plan.get("metadata", {}).get("language", policy.get("default_language", "zh"))
    errors = []

    if language not in {"zh", "en", "mixed"}:
        errors.append(error("E_LANGUAGE_INVALID", f"不支持的 metadata.language：{language}（应为：zh、en、mixed）"))

    try:
        root = ET.parse(args.svg).getroot()
    except ET.ParseError as exc:
        errors.append(error("E_XML_PARSE_FAIL", str(exc)))
        root = None

    preserved = {term.lower() for term in policy.get("preserve_terms", [])}
    allowed_kinds = set(policy.get("preserve_kinds", []))
    translate_map = {k.lower(): v for k, v in policy.get("translate_terms", {}).items()}
    proper_noun_examples = {k.lower(): v for k, v in policy.get("proper_noun_examples", {}).items()}
    require_zh_for_proper = bool(policy.get("proper_noun_requires_zh_annotation", True))
    cjk_re = re.compile(r"[\u4e00-\u9fff]")
    if root is not None and language == "zh":
        for elem, text_id in visible_text_nodes(root):
            tag = local_tag(elem)
            elem_kind = elem.attrib.get("data-svga-text-kind")
            if elem_kind and elem_kind not in allowed_kinds:
                errors.append(error(
                    "E_LANGUAGE_KIND_INVALID",
                    f"不支持的文本类型：{elem_kind!r}。允许的类型：{', '.join(sorted(allowed_kinds))}",
                    text_id,
                ))
                continue
            if has_tspan_kind(elem):
                for segment_text, segment_kind in iter_annotated_segments(elem, active_kind=None, honor_root_kind=False):
                    check_fragment(segment_text, segment_kind, text_id, preserved, allowed_kinds, translate_map, errors)
            else:
                check_fragment("".join(elem.itertext()), elem_kind, text_id, preserved, allowed_kinds, translate_map, errors)

            # 在 zh 模式下，使用 proper_noun / professional_term 的可见 <text> 元素必须包含中文注释
            if require_zh_for_proper and tag == "text":
                full_text = "".join(elem.itertext()).strip()
                used_kinds = {
                    node.attrib.get("data-svga-text-kind")
                    for node in elem.iter()
                    if node.attrib.get("data-svga-text-kind")
                }
                if used_kinds & {"proper_noun", "professional_term"} and full_text and not cjk_re.search(full_text):
                    example_hint = proper_noun_examples.get(full_text.lower(), f"{full_text} 服务/组件")
                    errors.append(error(
                        "E_LANGUAGE_DEFAULT_NOT_ZH",
                        f"专有名词或技术术语 {full_text!r} 位于 <text> 中，在 zh 模式下缺少中文注释。"
                        f"请在同一 <text> 中为其附上中文角色说明（例如 '<tspan data-svga-text-kind=\"proper_noun\">{full_text}</tspan><tspan>（或中文注：{example_hint}）</tspan>'）。",
                        text_id,
                    ))

    report = {
        "status": "PASS" if not errors else "FAIL",
        "language": language,
        "errors": errors,
        "checked": {"svg": str(Path(args.svg).resolve()), "plan": str(Path(args.plan).resolve())},
    }
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.json else report["status"])
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
