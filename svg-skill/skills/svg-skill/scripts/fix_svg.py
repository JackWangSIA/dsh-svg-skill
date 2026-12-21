#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""自动修复确定性的结构性 SVG 错误（viewBox、无障碍标签、不安全的 CSS）。"""
import xml.etree.ElementTree as ET
import json
import os
import argparse
import re

EPILOG = """示例：
  python3 scripts/fix_svg.py --svg draft.svg --errors E_VIEWBOX_MISSING,E_A11Y_MISSING --plan out.layout.json

退出码：
  0  已完成自动修复尝试（打印“修复状态：SUCCESS”或“修复状态：NO_CHANGE”）
"""

def fix_svg(svg_path, error_codes, plan_path=None):
    ET.register_namespace('', "http://www.w3.org/2000/svg")
    try:
        tree = ET.parse(svg_path)
        root = tree.getroot()
    except: return False
    
    fixed_any = False
    plan = {}
    if plan_path and os.path.exists(plan_path):
        with open(plan_path, 'r', encoding='utf-8') as f: plan = json.load(f)

    for code in error_codes:
        # 1. 修复 viewBox
        if code in ["E_VIEWBOX_MISSING", "E_VIEWBOX_INVALID"] and plan.get('canvas'):
            root.attrib['viewBox'] = plan['canvas']['viewBox']
            fixed_any = True
        
        # 2. 修复无障碍信息
        if code == "E_A11Y_MISSING":
            if not any(c.tag.split('}')[-1] == 'title' for c in root):
                title = ET.Element('{http://www.w3.org/2000/svg}title')
                title.text = plan.get('metadata', {}).get('platform', 'SVG 绘图专家')
                root.insert(0, title)
            if not any(c.tag.split('}')[-1] == 'desc' for c in root):
                desc = ET.Element('{http://www.w3.org/2000/svg}desc')
                desc.text = "已验证的工业级 SVG 资产。"
                root.insert(1, desc)
            fixed_any = True

        # 3. 修复不安全的样式内容（P1-5：强化清理，不误伤本地 URL）
        if code == "E_SECURITY_STYLE_CONTENT":
            for elem in root.iter():
                tag = elem.tag.split('}')[-1]
                if tag == 'style' and elem.text:
                    # 使用正则中和非本地引用
                    elem.text = re.sub(r'url\(\s*[\'"]?(?!#)[^)]*\)', 'url(#removed)', elem.text, flags=re.I)
                    elem.text = re.sub(r'@import|data:|javascript:', '/* removed */', elem.text, flags=re.I)
                    fixed_any = True
                if 'style' in elem.attrib:
                    s = elem.attrib['style']
                    s = re.sub(r'url\(\s*[\'"]?(?!#)[^)]*\)', 'url(#removed)', s, flags=re.I)
                    s = re.sub(r'data:|javascript:', '/* unsafe */', s, flags=re.I)
                    elem.attrib['style'] = s
                    fixed_any = True

    if fixed_any:
        tree.write(svg_path, encoding='utf-8', xml_declaration=True)
    return fixed_any

def main():
    parser = argparse.ArgumentParser(
        description="自动修复确定性的 SVG 问题（E_VIEWBOX_MISSING、E_A11Y_MISSING、E_SECURITY_STYLE_CONTENT）。",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--svg", required=True, help="要原地修复的 SVG 文件路径")
    parser.add_argument("--errors", required=True, help="要修复的错误码，以逗号分隔")
    parser.add_argument("--plan", help="可选的布局方案 JSON 路径")
    args = parser.parse_args()
    error_list = args.errors.split(',')
    success = fix_svg(args.svg, error_list, args.plan)
    print(f"修复状态：{'SUCCESS' if success else 'NO_CHANGE'}")

if __name__ == "__main__": main()
