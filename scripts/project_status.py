#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
project_status.py —— 项目七环节状态的 Script-First 唯一读写与门禁入口

铁律（CCPM Script-First + 依赖治理内化）：
  · 问进度、断点续作、汇报状态、standup → 只跑本脚本，不让 LLM 手推状态。
  · 改 PROJECT.md 环节状态 → 只走 `--mark`（脚本内硬编码四态枚举，自动写前备份 .bak，
    时间戳取系统真实时间）；「已确认」须加 `--creator-confirmed`。
  · 开工前门禁 → `--preflight 环节`（上游 depends_on 未全「已确认」则拒绝，退出码 4）；
    `--parallel-plan` 输出无共享目录冲突的并行批次并检测依赖环（有环退出码 3）。

四态（唯一枚举，与 SKILL.md §1.2、07§四、09§四一致）：
  ⏸ 待开始   ·   🔄 进行中   ·   🟡 待确认   ·   ✅ 已确认
（⚠️ 为可叠加异常徽标，不是第五种状态。）

退出码：0 = 通过/正常；2 = 用法/文件错误；3 = 权限或依赖环门禁拒绝；
        4 = preflight 前置未满足 / `--check` 检出非标准状态表。
"""
import argparse
import datetime
import json
import re
import sys
from pathlib import Path

STAGES = [
    ("一", "00_原著与大纲", "小说/大纲"),
    ("二", "01_分集剧本", "剧本"),
    ("三", "02_视觉设定", "风格定调"),
    ("四", "02_视觉设定", "资产锚定"),
    ("五", "03_分镜脚本", "分镜"),
    ("六", "04_视频提示词", "视频提示词"),
    ("七", "05_成片与交付", "检查与交付"),
]
STAGE_ORDER = [s[0] for s in STAGES]
STAGE_DIR = {s[0]: s[1] for s in STAGES}

# 默认七环节依赖 DAG（depends_on）：允许二（剧本）完成后在合理自定义依赖下并行，默认走安全链
DEFAULT_DEPS = {"一": [], "二": ["一"], "三": ["二"], "四": ["三"], "五": ["二", "四"], "六": ["五"], "七": ["六"]}

ENUM = {
    "待开始": "⏸ 待开始",
    "进行中": "🔄 进行中",
    "待确认": "🟡 待确认",
    "已确认": "✅ 已确认",
}
LEGACY = {"就绪": "已确认", "已就绪": "已确认", "未开始": "待开始", "等待前置": "待开始", "有问题": "待确认"}


def canon_status(raw):
    s = (raw or "").strip().replace("⚠️", "").strip()
    s_clean = re.sub(r"[✅🔄⏸⏳🟡]\ufe0f?", "", s).strip()
    if s_clean in ENUM:
        return s_clean
    if s_clean in LEGACY:
        return LEGACY[s_clean]
    return None


def is_standard_cell(raw):
    s = (raw or "").strip().replace("⚠️", "").strip()
    return s in ENUM.values()


def find_project_file(args):
    if args.file:
        p = Path(args.file)
        return p if p.is_file() else None
    if not args.project_dir:
        return None
    pdir = Path(args.project_dir) / "Projects"
    cands = sorted(pdir.glob("PROJECT_*.md")) if pdir.is_dir() else []
    if args.project_name:
        cands = [c for c in cands if args.project_name in c.name]
    return cands[0] if len(cands) == 1 else None


def parse_status_table(text):
    lines = text.split("\n")
    start = None
    for i, l in enumerate(lines):
        if l.startswith("## ") and "环节状态表" in l:
            start = i
            break
    if start is None:
        return None
    header_idx, rows = None, []
    for j in range(start + 1, min(len(lines), start + 80)):
        l = lines[j]
        if j > start + 1 and l.startswith("## "):
            break
        if l.strip().startswith("|"):
            cells = [c.strip() for c in l.strip().strip("|").split("|")]
            if header_idx is None and any("状态" in c for c in cells) and not set(cells[0]) <= set("-: "):
                header_idx = j
                continue
            if header_idx is not None and not set(l.strip()) <= set("|-: "):
                rows.append((j, cells))
    return lines, header_idx, rows


def stage_key_of(cell):
    m = re.search(r"[一二三四五六七]", cell)
    if m:
        return m.group(0)
    for k, _, label in STAGES:
        if label.split("/")[0] in cell:
            return k
    return None


def resolve_key(s):
    s = (s or "").strip()
    if s and s[0] in STAGE_ORDER:
        return s[0]
    for k, _, label in STAGES:
        if s and s in label:
            return k
    return None


def latest_out_version(project_root, stage_key, project_name):
    d = Path(project_root) / STAGE_DIR[stage_key]
    if not d.is_dir():
        return ""
    best_v, best_name = -1, ""
    pat = re.compile(r"_v(\d+)\.md$")
    sd = d / project_name
    subdirs = [sd] if sd.is_dir() else []  # 严格限定本项目子目录，不回退扫别的项目防跨项目误报
    for sd in subdirs:
        for p in sd.glob("OUT_*.md"):
            m = pat.search(p.name)
            if m and int(m.group(1)) > best_v:
                best_v, best_name = int(m.group(1)), p.name
    return best_name


def topo_batches(deps):
    """Kahn 拓扑分层；若图有环返回 None。"""
    remaining = {k: set(deps.get(k, [])) for k in STAGE_ORDER}
    done = set()
    batches = []
    while len(done) < len(STAGE_ORDER):
        layer = [k for k in STAGE_ORDER if k not in done and remaining[k] <= done]
        if not layer:
            return None
        batches.append(layer)
        done.update(layer)
    return batches


def parallel_schedule(deps):
    """拓扑分层后，把共用同一输出目录的环节拆到不同批次（如三/四共占 02_视觉设定），
    返回 (batches, conflicts) —— 既支持并行，又不自相踩文件。"""
    raw = topo_batches(deps)
    if raw is None:
        return None, []
    batches, conflicts = [], []
    for layer in raw:
        cur, used_dirs = [], set()
        overflow = []
        for k in layer:
            d = STAGE_DIR[k]
            if d in used_dirs:
                others = [x for x in cur if STAGE_DIR[x] == d]
                conflicts.append((k, others))
                overflow.append(k)
            else:
                cur.append(k)
                used_dirs.add(d)
        if cur:
            batches.append(cur)
        if overflow:
            # 同层被目录冲突挤出的环节放到下一可用批（递归并入后续层保持拓扑序）
            batches.append(overflow)
    return batches, conflicts


def collect_meta_lines(project_root, project_name):
    entries = []
    root = Path(project_root)
    for d in sorted(root.glob("0[0-5]_*")):
        if not d.is_dir():
            continue
        for meta in list(d.glob(f"*_{project_name}_meta.md")) + list(d.glob("**/*_meta.md")):
            try:
                for line in meta.read_text(encoding="utf-8-sig", errors="replace").splitlines():
                    if re.match(r"^-\s*\[\d{4}-\d{2}-\d{2} \d{2}:\d{2}\]", line.strip()):
                        entries.append((line.strip()[3:19], line.strip()))
            except OSError:
                continue
    # 去重后按时间倒序
    seen, uniq = set(), []
    for ts, line in sorted(entries, key=lambda x: x[0], reverse=True):
        if line not in seen:
            seen.add(line)
            uniq.append(line)
    return uniq


def main(argv=None):
    ap = argparse.ArgumentParser(description="项目七环节状态读写与依赖门禁（Script-First）")
    ap.add_argument("--project-dir", help="项目根目录（自动定位 Projects/PROJECT_*.md）")
    ap.add_argument("--file", help="直接指定 PROJECT.md 路径")
    ap.add_argument("--project-name", help="多个项目时按项目名过滤")
    ap.add_argument("--mark", nargs=2, metavar=("环节", "状态"), help="写入状态，如 --mark 五 待确认")
    ap.add_argument("--main-version", help="配合 --mark 同时更新当前主版文件名")
    ap.add_argument("--creator-confirmed", action="store_true", help="创作者本人已确认（标「已确认」时必带）")
    ap.add_argument("--deps", help="自定义依赖 JSON（文件路径或内联 JSON，如 '{\"四\":[\"二\"]}'）")
    ap.add_argument("--preflight", metavar="环节", help="检查该环节 depends_on 是否全「已确认」")
    ap.add_argument("--creator-override", action="store_true", help="配合 --preflight：创作者明确要求跳级预生成")
    ap.add_argument("--parallel-plan", action="store_true", help="输出依赖分层与无目录冲突的并行批次、循环检测")
    ap.add_argument("--standup", action="store_true", help="输出 standup（已完成/进行中/阻塞/昨日完成/最新动态）")
    ap.add_argument("--check", action="store_true", help="机器校验状态表：七环节齐全且全部为四态标准写法")
    args = ap.parse_args(argv)

    deps = {k: list(v) for k, v in DEFAULT_DEPS.items()}
    if args.deps:
        try:
            raw_d = Path(args.deps).read_text(encoding="utf-8-sig") if Path(args.deps).is_file() else args.deps
            custom = json.loads(raw_d)
        except (OSError, ValueError) as e:
            print(f"--deps 解析失败：{e}", file=sys.stderr)
            return 2
        deps = {k: list(v) for k, v in custom.items()}
        for k in STAGE_ORDER:
            deps.setdefault(k, [])
        for k, vs in deps.items():
            if k not in STAGE_ORDER or any(v not in STAGE_ORDER for v in vs):
                print(f"--deps 含未知环节键：{k} -> {vs}", file=sys.stderr)
                return 2
        if topo_batches(deps) is None:
            # 找出真正卡在环上的节点
            rem = {k: set(v) for k, v in deps.items()}
            done = set()
            while True:
                layer = [k for k in STAGE_ORDER if k not in done and rem[k] <= done]
                if not layer:
                    break
                done.update(layer)
            cyc = [k for k in STAGE_ORDER if k not in done]
            print(f"❌ 依赖环检测失败：环节 {cyc} 存在循环依赖，请解开 depends_on 后再推进。", file=sys.stderr)
            return 3

    pf = find_project_file(args)
    if not pf:
        print("错误：未找到唯一 PROJECT_*.md（用 --file 指定，或检查 Projects/ 下是否多项目需加 --project-name）", file=sys.stderr)
        return 2
    text = pf.read_bytes().decode("utf-8-sig").replace("\r\n", "\n")
    parsed = parse_status_table(text)
    if not parsed or parsed[1] is None:
        print("错误：PROJECT.md 缺「环节状态表」或表头", file=sys.stderr)
        return 2
    lines, _, rows = parsed

    def build_map(rows_):
        m = {}
        for ln_idx, cells in rows_:
            k = stage_key_of(cells[0])
            if k:
                m[k] = (ln_idx, cells)
        return m

    row_by_key = build_map(rows)

    if args.mark:
        key = resolve_key(args.mark[0])
        label = next((lbl for lbl, full in ENUM.items() if args.mark[1].strip() in (lbl, full)), None)
        if not key or label is None:
            print(f"状态门禁拒绝：环节须为一–七，状态须属于 待开始/进行中/待确认/已确认（收到：{args.mark}）", file=sys.stderr)
            return 3
        st = ENUM[label]
        if label == "已确认" and not args.creator_confirmed:
            print("权限门禁拒绝：Agent 永不代替创作者标记「已确认」。确为创作者本人确认时请补 --creator-confirmed。", file=sys.stderr)
            return 3
        if key not in row_by_key:
            # 缺失环节行自动补齐（插入到状态表中按一→七顺序的正确位置）
            label_short = next(s[2] for s in STAGES if s[0] == key)
            new_row = f"| {key} {label_short} | {st} | {args.main_version or '—'} | {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')} |"
            my_idx = STAGE_ORDER.index(key)
            insert_at = rows[-1][0] + 1
            for k in reversed(STAGE_ORDER[:my_idx]):
                if k in row_by_key:
                    insert_at = row_by_key[k][0] + 1
                    break
            else:
                first_k = next((k for k in STAGE_ORDER if k in row_by_key), None)
                if first_k:
                    insert_at = row_by_key[first_k][0]
            pf.with_name(pf.name + ".bak").write_bytes(pf.read_bytes())
            lines.insert(insert_at, new_row)
            pf.write_text("\n".join(lines), encoding="utf-8", newline="\n")
            text = "\n".join(lines)
            parsed = parse_status_table(text)
            lines, _, rows = parsed
            row_by_key = build_map(rows)
        ln_idx, cells = row_by_key[key]
        cells = list(cells)
        while len(cells) < 4:
            cells.append("—")
        cells[1] = st
        if args.main_version:
            cells[2] = args.main_version
        cells[3] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        lines[ln_idx] = "| " + " | ".join(cells) + " |"
        # 写前自动备份 .bak（覆盖同名备份，不删除任何文件）
        pf.with_name(pf.name + ".bak").write_bytes(pf.read_bytes())
        pf.write_text("\n".join(lines), encoding="utf-8", newline="\n")
        parsed = parse_status_table("\n".join(lines))
        lines, _, rows = parsed
        row_by_key = build_map(rows)

    status_of = {}
    for k in STAGE_ORDER:
        if k in row_by_key:
            status_of[k] = canon_status(row_by_key[k][1][1])
        else:
            status_of[k] = None

    if args.check:
        bad = []
        for k in STAGE_ORDER:
            if k not in row_by_key:
                bad.append(f"缺环节行：{k}")
            elif not is_standard_cell(row_by_key[k][1][1]):
                bad.append(f"{k} 状态写法非标准四态：「{row_by_key[k][1][1]}」")
        if bad:
            for b in bad:
                print(f"FAIL project_status | {b}")
            print(f"—— --check 汇总：{len(bad)} 项不符 ——")
            return 4
        print("PASS project_status --check：七环节齐全，全部为四态标准写法。")
        return 0

    if args.preflight:
        key = resolve_key(args.preflight)
        if not key:
            print(f"前置检查失败：未知环节「{args.preflight}」", file=sys.stderr)
            return 2
        unmet = [d for d in deps.get(key, []) if status_of.get(d) != "已确认"]
        if unmet and not args.creator_override:
            print(f"❌ 第{key}环前置未满足：环节 {unmet} 未达「已确认」（当前：{[(d, status_of.get(d)) for d in unmet]}）。"
                  f"请先完成并确认，或创作者明确要求后加 --creator-override。")
            return 4
        msg = "（含创作者跳级指令 --creator-override）" if unmet else ""
        print(f"✅ 第{key}环 preflight 通过{msg}：depends_on={deps.get(key, [])}")
        return 0

    if args.parallel_plan:
        batches, conflicts = parallel_schedule(deps)
        print("依赖拓扑与并行计划（depends_on 声明驱动）：")
        if not batches:
            print("❌ 依赖存在环，无法排期。")
            return 3
        for i, b in enumerate(batches, 1):
            names = [f"{k} {dict((s[0], s[2]) for s in STAGES)[k]}（{status_of.get(k) or '未填'}）" for k in b]
            print(f"  批次 {i}：{' ‖ 可并行 ‖ '.join(names)}")
        if conflicts:
            for k, others in conflicts:
                print(f"  conflicts_with：{k} 与 {others} 同占 {STAGE_DIR[k]} 目录 → 已自动拆入不同批次防写冲突。")
        return 0

    if args.standup:
        root = args.project_dir or str(pf.parent.parent)
        pname = pf.stem.replace("PROJECT_", "")
        done_s = [k for k in STAGE_ORDER if status_of.get(k) == "已确认"]
        doing = [(k, row_by_key[k][1][1], row_by_key[k][1][2] if len(row_by_key[k][1]) > 2 else "—")
                 for k in STAGE_ORDER if status_of.get(k) in ("进行中", "待确认")]
        blocked = []
        for k in STAGE_ORDER:
            if status_of.get(k) == "待开始":
                miss = [d for d in deps.get(k, []) if status_of.get(d) != "已确认"]
                if miss:
                    blocked.append(f"{k} 等待前置 {miss}")
        metas = collect_meta_lines(root, pname) if root and Path(root).is_dir() else []
        yday = (datetime.date.today() - datetime.timedelta(days=1)).strftime("%Y-%m-%d")
        y_lines = [l for l in metas if l.startswith(f"- [{yday} ")]
        print(f"STANDUP · {pname} · {datetime.date.today().isoformat()}")
        print(f"· 已完成（已确认 {len(done_s)}/7）：{done_s or '暂无'}")
        print(f"· 进行中/待确认：{doing or '无'}")
        print(f"· 阻塞点：{blocked or '无'}")
        print(f"· 昨日完成（meta 记录 {len(y_lines)} 条）：")
        for l in y_lines[:10]:
            print(f"    {l}")
        print(f"· 最新动态（最近 5 条 meta）：")
        for l in metas[:5]:
            print(f"    {l}")
        return 0

    # 默认读输出
    confirmed = sum(1 for k in STAGE_ORDER if status_of.get(k) == "已确认")
    next_stage = None
    for k in STAGE_ORDER:
        st = status_of.get(k)
        if st != "已确认":
            unmet = [d for d in deps.get(k, []) if status_of.get(d) != "已确认"]
            if not unmet:
                next_stage = (k, st)
                break
    print(f"项目档案：{pf.name}")
    print("| 环节 | 状态 | 当前主版 | 更新时间 | 目录核对 |")
    print("|---|---|---|---|---|")
    pname = pf.stem.replace("PROJECT_", "")
    for k in STAGE_ORDER:
        if k not in row_by_key:
            continue
        _, cells = row_by_key[k]
        st_label = status_of.get(k) or f"非法值:{cells[1]}"
        latest = latest_out_version(args.project_dir, k, pname) if args.project_dir else ""
        mismatch = ""
        if latest:
            mv = re.search(r"v(\d+)", cells[2] if len(cells) > 2 else "")
            lv = re.search(r"_v(\d+)\.md$", latest)
            if lv and (not mv or mv.group(1) != lv.group(1)):
                mismatch = f"⚠️ 目录最新 {latest}"
        dname = dict((s[0], s[2]) for s in STAGES)[k]
        flag = "（非标准写法，建议 --mark 归一）" if not is_standard_cell(cells[1]) else ""
        tcell = cells[3] if len(cells) > 3 else "—"
        mcell = cells[2] if len(cells) > 2 else "—"
        print(f"| {k} {dname} | {cells[1]}{flag} | {mcell} | {tcell} | {mismatch or '—'} |")

    pct = round(confirmed * 100 / 7)
    print(f"进度：已确认 {confirmed}/7（{pct}%）")
    if next_stage:
        k, st = next_stage
        print(f"下一环节 next：第 {k} 环（当前 {st or '未填'}，depends_on={deps.get(k, [])} 均已确认）")
        print(f"建议：{'可直接继续执行' if st != '待确认' else '催创作者确认最新 OUT_ 主版，确认前不推进下一环'}")
    else:
        print("下一环节 next：暂无可推进环节（前置未齐或全部已确认）。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
