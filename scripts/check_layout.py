#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_layout.py —— OUT_ 产物段落架构 + 正文零元内容（零执行说明）机检

覆盖口径（唯一来源）：
  references/layout/输出文件段落架构.md（骨架、通用铁律）
  references/07_文件命名与归属规范.md（正文白名单与禁词表）

检查码：
  T01 标题 vN 与文件名不一致 / 缺 vN / 标题带日期
  T02 H2 章节编号非「一、二、三…」连续（零、/ 跳号 / 重号）
  T03 正文（引号外）出现中文数字集数「第一集」
  T04 骨架外多出编号章节 / 必需章节缺失 / 章节顺序颠倒（S 系合并展示为 S01-S03）
  S01 缺少必需章节   S02 必需章节顺序错   S03 骨架外多余章节   S04 文件类型未识别
  S05 剧本正文出现三类行之外的解释段 / 缺场景头或「（本集完）」
  S06 锚定缺「EN 对照与画布登记名」   S07 手册视频段缺 1–4 子节
  M01 日期/时间戳痕迹   M02 确认/生命周期状态词   M03 修订/勘误词
  M04 迁移/对齐说明   M05 版本对比/改动结论   M06 日志/报错/机检过程
  M07 执行者自述/运行环境说明   M08 指向 _meta 的说明指针   M09 非法元内容章节标题
  W01 疑裸 R# 引用（WARN）  W02 八段标签序疑异（WARN）  W03 空节（WARN）

豁免（防误杀）：
  · 引号（"" / 「」 / 『』）内的角色台词先剥离再查禁词——台词逐字保真优先。
  · 负面提示词小节内不查 M03/M04（「不变形/已废弃」类负面词可能含近义词）。
  · 交付清单（delivery）只关 M06（机检 FAIL/WARN 字样是 09§七 规定字段），其余全查。
退出码：0 = 无 FAIL；1 = 有 FAIL；2 = 用法/读取错误。
"""
import argparse
import json
import re
import sys
from pathlib import Path

CN_NUM = "零一二三四五六七八九十百"
CN_TO_INT = {c: i for i, c in enumerate("零一二三四五六七八九", 0)}
CN_TO_INT.update({"十": 10, "百": 100})

# ---- 禁词规则：引号剥离后逐行匹配（code 名与 layout §一、07 禁词表一一对应）----
META_RULES = [
    ("M01", "日期/时间戳痕迹", re.compile(
        r"(19|20)\d{2}\s*[-/.年]\s*\d{1,2}\s*[-/.月]\s*\d{1,2}|\d{1,2}\s*月\s*\d{1,2}\s*日|"
        r"(生成日期|创建时间|更新时间[:：]\s*\d)")),
    ("M02", "确认/生命周期状态词", re.compile(
        r"已确认|待确认|未确认|已废弃|废弃版|已作废|作废稿|终版|最终版|定稿")),
    ("M03", "修订/勘误词", re.compile(
        r"修正|勘误|修订记录|修改说明|修订说明|已修复|修复说明|调整说明|二次校对")),
    ("M04", "迁移/对齐说明", re.compile(
        r"迁移说明|已迁移|字段迁移|迁移自|已对齐|对齐(?:规范|模板|架构|标准)|同步自|搬运自")),
    ("M05", "版本对比/改动结论", re.compile(
        r"对比结论|相比上一版|与\s*v\d+\s*对比|较\s*v\d+\s*改|本版改动|本次修改|修改原因|"
        r"调整原因|改动说明|改动一览|修改汇总")),
    ("M06", "日志/报错/机检过程", re.compile(
        r"错误日志|报错日志|执行日志|运行日志|Traceback|Exception\s*:|FAIL\b|WARN\b|"
        r"exit\s*code|退出码|机检结果|自检结果|自检过程|通过率")),
    ("M07", "执行者自述/环境说明", re.compile(
        r"本次执行|本次任务|以下为本次|我已(?:将|把|按|在)|作为(?:AI|人工智能)|模型无法|"
        r"环境限制|人工降级|自动降级为|降级代替|回执记录|归档记录|上下文压缩")),
    ("M08", "指向 _meta 的说明指针", re.compile(
        r"变更记录见|详见[^\n]{0,12}_meta|见\s*`?[^\s`]*_meta")),
]
BAD_H2_TITLES = re.compile(
    r"版本记录|变更记录|修改记录|修订记录|更新日志|迁移说明|迁移记录|修正说明|勘误|"
    r"自检报告|机检日志|错误日志|执行日志|运行日志|对比结论|改动说明|与上版对比|版本对比|回执")

# 编号章白名单外的合法非编号 H2（骨架模板明确允许）
ALLOWED_UNNUMBERED_H2 = re.compile(
    r"^(附录[A-ZＡ-Ｚ]?\b|附录[A-ZＡ-Ｚ]\s|自检清单|发布状态|使用规则|模板\s*[A-ZＡ-Ｚ])")

EIGHT_LABELS = [
    ("参考资产", re.compile(r"^[ \t]*(?:[-*]\s*)?\*{0,2}参考资产\*{0,2}[ \t]*[:：]", re.M)),
    ("风格基底", re.compile(r"^[ \t]*(?:[-*]\s*)?\*{0,2}(?:风格基底|风格)\*{0,2}[ \t]*[:：]", re.M)),
    ("场景", re.compile(r"^[ \t]*(?:[-*]\s*)?\*{0,2}场景\*{0,2}[ \t]*[:：]", re.M)),
    ("站位", re.compile(r"^[ \t]*(?:[-*]\s*)?\*{0,2}站位\*{0,2}[ \t]*[:：]", re.M)),
    ("角色", re.compile(r"^[ \t]*(?:[-*]\s*)?\*{0,2}角色\*{0,2}[ \t]*[:：]", re.M)),
    ("道具", re.compile(r"^[ \t]*(?:[-*]\s*)?\*{0,2}道具\*{0,2}[ \t]*[:：]", re.M)),
    ("画面", re.compile(r"^[ \t]*(?:[-*]\s*)?\*{0,2}画面\s*\d+", re.M)),
    ("约束", re.compile(r"^[ \t]*(?:[-*]\s*)?\*{0,2}约束\*{0,2}[ \t]*[:：]", re.M)),
]


class Report:
    def __init__(self, name):
        self.name = name
        self.items = []

    def fail(self, code, line, msg):
        self.items.append(("FAIL", code, line, msg))

    def warn(self, code, line, msg):
        self.items.append(("WARN", code, line, msg))

    @property
    def n_fail(self):
        return sum(1 for i in self.items if i[0] == "FAIL")

    @property
    def n_warn(self):
        return sum(1 for i in self.items if i[0] == "WARN")


def strip_quotes(s):
    """剥离台词/原著名引号内容，防止台词里的『已确认』『第一集』被误判。"""
    s = re.sub(r'"[^"\n]*"', "", s)
    s = re.sub(r'"[^"\n]*"', "", s)
    s = re.sub(r"「[^」\n]*」", "", s)
    s = re.sub(r"『[^』\n]*』", "", s)
    return s


def strip_identifiers(s):
    """剥离反引号代码/路径与 @资产引用 token（资产登记名含『定稿』等字样属名字一部分，禁词不查）。"""
    s = re.sub(r"`[^`\n]*`", "", s)
    s = re.sub(r"@[^\s，。、；：:（）()【】\[\]|\"“”「」]+", "", s)
    return s


def cn_val(s):
    if s == "十":
        return 10
    if "十" in s:
        a, _, b = s.partition("十")
        return (CN_TO_INT.get(a, 1) if a else 1) * 10 + (CN_TO_INT.get(b, 0) if b else 0)
    return CN_TO_INT.get(s)


def parse_md(text):
    lines = text.lstrip("\ufeff").replace("\r\n", "\n").split("\n")
    fence = False
    h1, h2s = None, []
    for i, ln in enumerate(lines, 1):
        if ln.lstrip().startswith(("```", "~~~")):
            fence = not fence
            continue
        if fence:
            continue
        if ln.startswith("# ") and h1 is None:
            h1 = (i, ln[2:].strip())
        elif ln.startswith("## ") and not ln.startswith("### "):
            h2s.append((i, ln[3:].strip()))
    return lines, h1, h2s


def detect_type(fname, h1):
    fn = fname
    h = h1 or ""
    for keys, t in [
        (("角色锚定",), "role"), (("场景锚定",), "scene"), (("道具锚定",), "prop"),
        (("穿搭",), "outfit"), (("交付清单",), "delivery"),
        (("画布操作手册", "提示词手册"), "manual"),
        (("分镜",), "fenjing"), (("剧本",), "juben"),
        (("分集大纲", "集大纲"), "dagang"), (("大纲",), "outline_other"),
        (("槽位预算",), "slot"), (("模板",), "tpl"), (("REF_", "映射"), "refmap"),
    ]:
        if any(k in fn for k in keys):
            return t
    for keys, t in [
        (("角色锚定",), "role"), (("场景锚定",), "scene"), (("道具锚定",), "prop"),
        (("穿搭锚定",), "outfit"), (("交付清单",), "delivery"), (("画布操作手册",), "manual"),
        (("分镜",), "fenjing"), (("剧本",), "juben"), (("分集大纲",), "dagang"),
        (("REF_",), "refmap"),
    ]:
        if any(k in h for k in keys):
            return t
    return None


def core_title(t):
    t = re.sub(r"^[一二三四五六七八九十]+[、.]\s*", "", t)
    t = re.sub(r"^第?\d+[集节]?\s*", "", t) if False else t
    t = re.sub(r"（[^）]*）", "", t).strip()
    return t


def check_h2_numbering(rep, h2s, allow_extra_check=True):
    nums = []
    for ln, t in h2s:
        if ALLOWED_UNNUMBERED_H2.match(t):
            continue
        m = re.match(r"^([零一二三四五六七八九十]+)、", t)
        if not m:
            rep.warn("T02", ln, f"H2「{t}」未按「一、二、三…」编号")
            continue
        v = cn_val(m.group(1))
        if m.group(1) == "零":
            rep.fail("T02", ln, f"H2 禁用「零、」：{t}")
        nums.append((ln, v, t))
    seq = [v for _, v, _ in nums]
    for idx, (ln, v, t) in enumerate(nums):
        want = idx + 1
        if v != want:
            rep.fail("T02", ln, f"章节编号不连续：应为「{want}、」实为「{t[:10]}」（跳号/重号/乱序）")


def check_skeleton(rep, h2s, expected, prefix_match=()):
    """expected: 去编号后的核心标题列表（有序）。前缀匹配的项放入 prefix_match。"""
    items = []
    for ln, t in h2s:
        if ALLOWED_UNNUMBERED_H2.match(t):
            continue
        items.append((ln, core_title(t), t))

    def hit(exp, got):
        return got == exp or exp in prefix_match and got.startswith(exp)

    matched = []
    for e in expected:
        found = [x for x in items if hit(e, x[1])]
        if not found:
            rep.fail("S01", 0, f"缺少必需章节：{e}")
        else:
            matched.append((e, found[0][0]))
    seq_appear = [e for e, _ in sorted(matched, key=lambda x: x[1])]
    if seq_appear != [e for e in expected if e in seq_appear]:
        rep.fail("S02", 0, "必需章节顺序颠倒，正确顺序应为：" + " → ".join(expected))

    def hit_any(got):
        return any(hit(e, got) for e in expected)
    for ln, c, raw in items:
        if not hit_any(c):
            rep.fail("S03", ln, f"骨架外多余章节「{raw}」（模板只允许骨架章+附录类白名单）")


def check_common(rep, lines, h1, h2s, ftype, fname, strict_h2=True):
    # T01 标题与版本
    fm = re.search(r"_v(\d+)(?=\.md$|$)", fname)
    file_v = int(fm.group(1)) if fm else None
    if not h1:
        rep.fail("T01", 1, "缺少一级标题（首行应为 # 标题）")
    else:
        ln, t = h1
        if re.search(r"(19|20)\d{2}[-/.年]\d{1,2}", t):
            rep.fail("T01", ln, "标题含日期（铁律：标题不带日期）")
        vm = re.search(r"v(\d+)", t)
        if not vm:
            rep.fail("T01", ln, "标题未标版本号 vN")
        elif file_v is not None and int(vm.group(1)) != file_v:
            rep.fail("T01", ln, f"标题 v{vm.group(1)} 与文件名版本 v{file_v} 不一致")

    # M 系禁词（含非法 H2 标题检查）
    in_neg = False
    fence = False
    for i, raw in enumerate(lines, 1):
        s = raw.strip()
        if raw.lstrip().startswith(("```", "~~~")):
            fence = not fence
            continue
        if raw.startswith("## "):
            h2title = raw.lstrip("#").strip()
            in_neg = "负面" in h2title
            if BAD_H2_TITLES.search(h2title):
                rep.fail("M09", i, f"非法元内容章节标题「{h2title}」（过程记录只进 _meta.md）")
        if s.startswith("- [ ]") or s.startswith("- [x]"):
            # 自检勾选项属于模板允许项，仅查日期与 meta 指针
            rules = [r for r in META_RULES if r[0] in ("M01", "M08")]
        else:
            rules = META_RULES
            if ftype == "delivery":
                rules = [r for r in rules if r[0] != "M06"]
            if in_neg:
                rules = [r for r in rules if r[0] not in ("M03", "M04")]
        body = strip_identifiers(strip_quotes(raw))
        if not body.strip():
            continue
        for code, label, pat in rules:
            m = pat.search(body)
            if m:
                rep.fail(code, i, f"{label}：「{m.group(0)}」→ 过程说明只进 _meta.md")

    # T03 中文集数（引号外）
    fence3 = False
    for i, raw in enumerate(lines, 1):
        if raw.lstrip().startswith("```"):
            fence3 = not fence3
            continue
        if fence3:
            continue
        m = re.search(r"第[一二三四五六七八九十百]+集", strip_identifiers(strip_quotes(raw)))
        if m:
            rep.fail("T03", i, f"集数须用阿拉伯数字「第1集」，实为「{m.group(0)}」")

    # 章节编号 & 空节 W03
    check_h2_numbering(rep, h2s)
    for idx, (ln, t) in enumerate(h2s):
        end = h2s[idx + 1][0] - 1 if idx + 1 < len(h2s) else len(lines)
        inner = [l for l in lines[ln:end] if l.strip() and not l.strip().startswith("### ")]
        # 只把 H3 当作小节的章交给 H3 判：若有 H3 则不视为空节
        has_h3 = any(l.startswith("### ") for l in lines[ln:end])
        if not inner and not has_h3:
            rep.warn("W03", ln, f"章节「{t}」为空节（缺项应写「—」或「待环节X」）")


def check_juben(rep, lines, h2s):
    scene_heads = [(i, l) for i, l in enumerate(lines, 1) if l.startswith("### ")]
    if not scene_heads or not any(re.match(r"^### \d+-\d+\s", l) for _, l in scene_heads):
        rep.fail("S05", 0, "剧本缺少编号场景头「### X-1 时间 内/外 地点」")
    if "（本集完）" not in [l.strip() for l in lines] and "(本集完)" not in [l.strip() for l in lines]:
        rep.fail("S05", 0, "剧本结尾缺「（本集完）」")
    fence = False
    dialogue = re.compile(r"^[^\s（(]{1,16}([(（][^:：]*)?\s*[：:]\s*")
    for i, raw in enumerate(lines, 1):
        if raw.lstrip().startswith("```"):
            fence = not fence
            continue
        if fence:
            continue
        s = raw.strip()
        if not s or s.startswith("#") or s.startswith(">") or s in ("---", "***", "___"):
            continue
        if re.match(r"^\d+-\d+\s", s):
            continue
        if s.startswith("△") or dialogue.match(s) or s in ("（本集完）", "(本集完)"):
            continue
        rep.fail("S05", i, f"剧本正文出现三类行之外的段落/标签：「{s[:28]}」（解释段禁止落正文）")


def check_manual(rep, lines, h2s):
    vids = [(ln, t) for ln, t in h2s if "【视频" in t]
    if len(vids) < 1:
        rep.fail("S01", 0, "手册未找到任何「【视频N】」段落")
        return
    for idx, (ln, t) in enumerate(h2s):
        if "【视频" not in t:
            continue
        end = h2s[idx + 1][0] if idx + 1 < len(h2s) else len(lines) + 1
        seg = lines[ln:end]
        sub = [x for x in seg if x.startswith("### ")]
        need = ["分镜图提示词", "视频提示词", "挂载与参数", "衔接"]
        got = []
        for h in sub:
            name = re.sub(r"^#+\s*\d+\.\s*", "", h).strip()
            got.append(name)
        for n in need:
            if not any(g.startswith(n) for g in got):
                rep.fail("S07", ln, f"{t[:14]} 缺少子节「{n}」（手册四子节：1分镜图/2视频/3挂载参数/4衔接）")
        # 八段顺序宽松检测（W02）
        for j, h in enumerate(sub):
            if "视频提示词" in h and "分镜图" not in h:
                sline = seg.index(h)
                eline = seg.index(sub[j + 1]) if j + 1 < len(sub) else len(seg)
                chunk = "\n".join(seg[sline:eline])
                pos_list = []
                for label, pat in EIGHT_LABELS:
                    m = pat.search(chunk)
                    if m:
                        pos_list.append((m.start(), label))
                pos_list.sort()
                labels_found = [l for _, l in pos_list]
                if len(labels_found) >= 5:
                    want = [l for l in ["参考资产", "风格基底", "场景", "站位", "角色", "道具", "画面", "约束"]
                            if l in labels_found]
                    if labels_found != want:
                        rep.warn("W02", ln, f"{t[:12]} 视频提示词八段标签顺序疑异：{'→'.join(labels_found)}")


def check_file(path, ftype=None, overrides=None):
    overrides = overrides or {}
    raw = Path(path).read_bytes().decode("utf-8-sig")
    lines, h1, h2s = parse_md(raw)
    h1_text = h1[1] if h1 else ""
    t = ftype or detect_type(Path(path).name, h1_text)
    rep = Report(f"{Path(path).name}" + (f" [type={t}]" if t else ""))
    if not t:
        rep.fail("S04", 0, "未识别文件类型（文件名/H1 不含大纲/剧本/锚定/分镜/手册/交付清单，可用 --type 指定）")
        return rep
    rep.name = f"{Path(path).name} [{t}]"
    check_common(rep, lines, h1, h2s, t, Path(path).name)

    if t in overrides:
        ov = overrides[t]
        if ov:
            check_skeleton(rep, h2s, ov, prefix_match=("分场景",))
    elif t == "dagang":
        check_skeleton(rep, h2s, ["题材与定位", "主要人物设定", "故事核心设定", "分集大纲", "创作特色"])
    elif t == "juben":
        check_juben(rep, lines, h2s)
    elif t == "role":
        check_skeleton(rep, h2s, ["风格基底", "锚定词", "一句话引用格式",
                                  "重生成提示词", "EN 对照与画布登记名"])
    elif t == "scene":
        check_skeleton(rep, h2s, ["风格基底", "空间布局", "分场景", "场景分级与视图",
                                  "一句话引用格式", "出图自检项", "EN 对照与画布登记名"], prefix_match=("分场景",))
    elif t == "prop":
        last = core_title(h2s[-1][1]) if h2s else ""
        if last != "EN 对照与画布登记名":
            rep.fail("S06", h2s[-1][0] if h2s else 0, "道具锚定最后一章须为「EN 对照与画布登记名」")
        if len(h2s) < 2:
            rep.fail("S01", 0, "道具锚定缺少道具条目章节")
    elif t == "outfit":
        cores = [core_title(x[1]) for x in h2s]
        if not cores or cores[-1] != "EN 对照与画布登记名":
            rep.fail("S06", 0, "穿搭锚定最后一章须为「EN 对照与画布登记名」")
        if len(cores) < 2 or not cores[-2].endswith("换装时间线"):
            rep.fail("S01", 0, "穿搭锚定倒数第二章须为「换装时间线」")
    elif t == "fenjing":
        check_skeleton(rep, h2s, ["全集风格", "成片时间线总表", "分镜正文"])
    elif t == "manual":
        check_skeleton(rep, [x for x in h2s if "【视频" not in x[1] and not x[1].startswith("附录")],
                        ["通用设定", "成片总装序", "切镜卡"])
        check_manual(rep, lines, h2s)
    elif t == "refmap":
        if not any(("总表" in x[1] or ("R#" in x[1] and "登记名" in x[1])) for x in h2s):
            rep.warn("W03", 0, "REF 映射缺「总表」章节")
    elif t == "delivery":
        if not any("发布状态" in x[1] for x in h2s):
            rep.fail("S01", 0, "交付清单缺「发布状态」章节（09§七）")
    # W01 裸 R# 疑似引用（剥离标识符后判）
    for i, raw_l in enumerate(lines, 1):
        if raw_l.lstrip().startswith("#"):
            continue
        body = strip_identifiers(strip_quotes(raw_l))
        if re.search(r"(参考|引用|挂载)\s*R\d+\b(?![^\n]*@)", body):
            rep.warn("W01", i, "疑似裸 R# 引用（应写 @登记名：特征锁，R# 仅作括注）")
    return rep


def collect_targets(project_dir):
    root = Path(project_dir)
    out = []
    for d in sorted(root.iterdir()):
        if not d.is_dir() or not re.match(r"^0[0-5]_", d.name):
            continue
        for p in sorted(d.rglob("*.md")):
            parts = set(p.parts)
            if "Archived" in parts or "qc" in parts:
                continue
            n = p.name
            if n.startswith("OUT_"):
                out.append(p)
            elif n.startswith("REF_") and ("映射" in n or "REF" in n):
                out.append(p)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="OUT_ 段落架构与正文零元内容机检")
    ap.add_argument("files", nargs="*", help="要检查的 .md 文件路径")
    ap.add_argument("--project-dir", help="项目根目录（批量扫描 00–05 环节的 OUT_ 与 REF_ 映射）")
    ap.add_argument("--type",
                    choices=["dagang", "outline_other", "juben", "role", "scene", "prop", "outfit",
                             "refmap", "slot", "tpl", "fenjing", "manual", "delivery"],
                    help="强制指定文件类型（单文件时使用）")
    ap.add_argument("--layout-override", help="项目自定义段落骨架 JSON（{\"类型\": [必需核心标题,...]}；值为 null 跳过该类骨架检查）")
    args = ap.parse_args(argv)

    overrides = None
    if args.layout_override:
        try:
            overrides = json.loads(Path(args.layout_override).read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as e:
            print(f"--layout-override 读取失败：{e}", file=sys.stderr)
            return 2

    paths = [Path(f) for f in args.files]
    if args.project_dir:
        paths += collect_targets(args.project_dir)
    if not paths:
        print("用法错误：至少给一个文件，或 --project-dir 指定项目根目录", file=sys.stderr)
        return 2
    if args.type and len(paths) > 1:
        print("用法错误：--type 只能配合单个文件使用", file=sys.stderr)
        return 2

    tf = tw = 0
    for p in paths:
        if not p.is_file():
            print(f"读取失败：{p} 不存在", file=sys.stderr)
            return 2
        rep = check_file(str(p), args.type, overrides)
        for lv, code, ln, msg in rep.items:
            loc = f"第{ln}行 " if ln else ""
            print(f"{lv} {rep.name} | {code} | {loc}{msg}")
        tf += rep.n_fail
        tw += rep.n_warn
    print(f"—— 汇总：{len(paths)} 文件，FAIL={tf}，WARN={tw} ——")
    return 1 if tf else 0


if __name__ == "__main__":
    sys.exit(main())
