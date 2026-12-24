#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
run_layout_tests.py —— check_layout.py 与 project_status.py 的基线测试

用法：python scripts/tests/run_layout_tests.py
退出码：全部期望吻合 = 0；任一不符 = 1。全程不删除任何文件（改写类测试内存备份后还原）。
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent
CHECK = SCRIPTS / "check_layout.py"
STATUS = SCRIPTS / "project_status.py"
CASES = HERE / "layout_cases"

HEADER_OUT = "# 《样片》{title}（v1）\n\n"


def wrap_h2(title, body="正文。\n"):
    return f"## {title}\n\n{body}\n"


CASES_DEF = [
    # (文件名, 类型强制或 None, 期望 FAIL 码集合(子集判断), 期望无 FAIL 布尔, 说明)
    ("OUT_样片_1-10集大纲_初版_v1.md", None, [], True,
     "大纲合规正例（章节骨架+白名单零元内容）", """# 《样片》分集大纲（v1）

## 一、题材与定位

古风甜宠，竖屏短剧。

## 二、主要人物设定

林晚：外冷内热。

## 三、故事核心设定

月光邮局只在雨夜开门。

## 四、分集大纲

### 第1集：《雨夜来信》（90秒 · 竖屏）
核心情节：林晚收到无名信。
核心笑点：认错门。
情感弧线：戒备到好奇。

## 五、创作特色

冷幽默。
"""),
    ("OUT_样片_第1集剧本_雨夜_v1.md", "juben", [], True,
     "剧本合规正例（台词含禁词『已确认/终版』但引号内豁免，不被误杀）", """# 《样片》第1集剧本：雨夜来信（v1｜90s｜9:16｜真人）

> 90s｜9:16｜甜宠｜对应分镜 S1-S3

### 1-1 夜 外 邮局门口

△ 林晚收伞走进邮筒旁，雨水顺着伞骨滴落。
林晚（压低声音，半信半疑）："这条规矩已确认，别问为什么。"
△ 门缝里透出暖黄的光。

### 1-2 夜 内 邮局柜台

△ 掌柜把信封推过桌面，目光停在邮戳上。
掌柜（平静）："终版只写一遍，切记。"

（本集完）
"""),
    ("OUT_样片_角色锚定_林晚_v1.md", "role", [], True, "角色锚定正例", """# 角色锚定词 · 林晚（第1集）v1

## 一、风格基底（原样引用）

style_anchor 原文。

## 二、锚定词（JSON：name/aliases/asset_id/canvas_ref/face/hair/outfit/body/signature）

{"name": "林晚"}

## 三、一句话引用格式（@登记名：特征锁）

@林晚-三视图-v1：杏色短外套低马尾

## 四、重生成提示词（重生成用）

full body three views...

## 五、EN 对照与画布登记名

EN: Lin Wan
@林晚-三视图-v1
"""),
    ("OUT_样片_场景锚定_邮局_v1.md", "scene", [], True, "场景锚定正例", """# 场景锚定 · 月光邮局（第1集）v1

## 一、风格基底

style_anchor 原文。

## 二、空间布局（俯视真源）

L 形柜台，北侧大门。

## 三、分场景：A 门厅

空间布局 / 可视化要素 / 禁用 / 引用格式。

## 四、场景分级与视图（L1/L2/L3）

L1 主场景。

## 五、一句话引用格式

@邮局门厅-v1：雨夜木框玻璃门

## 六、出图自检项

门窗方位一致。

## 七、EN 对照与画布登记名

@邮局门厅-v1
"""),
    ("OUT_样片_道具锚定_第1集_v1.md", "prop", [], True, "道具锚定正例", """# 道具锚定 · 第1集关键道具 v1

## 一、黄铜邮戳

不可漂变特征 / 正面提示词 / 负面提示词 / 一句话引用。

## 二、EN 对照与画布登记名

@黄铜邮戳-v1
"""),
    ("OUT_样片_穿搭锚定_第1集_v1.md", "outfit", [], True, "穿搭锚定正例", """# 穿搭锚定 · 第1集角色穿搭 v1

## 一、居家套装

不可漂变特征 / 锚定词 JSON / 一句话引用 / 配套小物。

## 二、工作外出套装（同构）

同上结构。

## 三、第1集换装时间线

第1集 1-1 至 1-4。

## 四、EN 对照与画布登记名

@林晚-穿搭-v1
"""),
    ("OUT_样片_第1集分镜_初排_v1.md", "fenjing", [], True, "分镜正例（含附录与自检清单白名单）", """# 《样片》第1集 · 90s分镜（v1）

## 一、全集风格（每段原样引用）

style_anchor。

## 二、成片时间线总表

S1 0:00–0:13。

## 三、分镜正文

### S1 · 雨夜登门
#### 【视频1】0:00–0:13 · 邮局门厅 · 3 镜
【0–4s】中景 35mm 浅景深 推（平视）：林晚走近。情绪：警觉 音效：雨声
切法：硬切

## 附录A 切镜卡模板

模板内容。

## 自检清单

- [ ] 时长齐。
"""),
    ("OUT_样片_第1集画布操作手册_初版_v1.md", "manual", [], True, "手册正例（三总章+视频四子节+附录）", """# 《样片》第1集 · 画布操作手册（v1）

## 一、通用设定

风格基底 / 负面词串 / 世界设定 / 参考资产表。

## 二、成片总装序

【视频1】→【视频2】。

## 三、切镜卡

后期统一制作，不生成。

## 四、【视频1】13s · 邮局门厅

### 1. 分镜图提示词

首帧（0s）：中景，35mm。

### 2. 视频提示词（可直接复制）

提示词正文。

### 3. 挂载与参数

底图=@邮局门厅-v1。

### 4. 衔接

下一段首帧承接。

## 五、【视频2】14s · 柜台

### 1. 分镜图提示词

首帧（0s）：近景。

### 2. 视频提示词（可直接复制）

提示词正文。

### 3. 挂载与参数

底图=@柜台-v1。

### 4. 衔接

硬切。

## 附录A 生产备注

生成参数表。
"""),
    ("OUT_样片_E01_交付清单_v1.md", "delivery", [], True, "交付清单正例（机检 FAIL/WARN 字样允许）", """# 交付清单 · 样片 E1（v1）

| 项 | 值 |
|---|---|
| 集/版本 | E01 / 手册v1 |
| 机检 | h3_lint FAIL=0 WARN=2 |

## 发布状态

待发。
"""),
    # ---------- 反例 ----------
    ("bad_title_v_mismatch_大纲_v3.md", "dagang", ["T01"], False,
     "反例：标题 v2 ≠ 文件名 v3 且标题带日期", """# 《样片》分集大纲（2026-12-24）（v2）

## 一、题材与定位

x

## 二、主要人物设定

x

## 三、故事核心设定

x

## 四、分集大纲

x

## 五、创作特色

x
"""),
    ("bad_meta_words_剧本_v1.md", "juben", ["M01", "M02", "M03", "M04", "M05", "M06", "M07", "M08"], False,
     "反例：剧本正文混入日期/已确认/终版/修正/勘误/迁移/对比结论/错误日志/环境说明/meta指针", """# 《样片》第1集剧本：雨夜（v1｜90s｜9:16｜真人）

> 90s｜9:16

### 1-1 夜 外 邮局门口

本稿于 2026-12-24 更新，状态已确认，采用终版写法，本版修正了走位并完成勘误。
已迁移旧场次字段，已对齐新版规范；对比结论：优于 v1；错误日志见附录 Traceback。
本次执行因环境限制改由人工降级输出。
变更记录见 _meta.md

（本集完）
"""),
    ("bad_meta_h2_and_pointer_大纲_v2.md", "dagang", ["M09", "M08"], False,
     "反例：夹带「版本记录/迁移说明」非法章节 + 尾行指针", """# 《样片》分集大纲（v2）

## 一、题材与定位

x

## 二、主要人物设定

x

## 三、故事核心设定

x

## 四、分集大纲

x

## 五、创作特色

x

## 六、版本记录

v1→v2 调整。

## 七、迁移说明

从旧模板迁移。

变更记录见 _meta.md
"""),
    ("bad_numbering_大纲_v1.md", "dagang", ["T02", "S01"], False,
     "反例：用「零、」+跳号+缺骨架章", """# 《样片》分集大纲（v1）

## 零、说明

x

## 一、题材与定位

x

## 三、故事核心设定

x

## 五、创作特色

x
"""),
    ("bad_extra_order_分镜_v1.md", "fenjing", ["S02", "S03"], False,
     "反例：骨架章节顺序颠倒且多出编号章", """# 《样片》第1集 · 90s分镜（v1）

## 一、分镜正文

x

## 二、全集风格

x

## 三、创作笔记

x
"""),
    ("bad_script_lines_剧本_v1.md", "juben", ["S05"], False,
     "反例：剧本出现人物介绍/音效独立行与中文数字集数，且缺（本集完）", """# 《样片》第1集剧本：雨夜（v1｜90s｜9:16｜真人）

### 1-1 夜 外 邮局门口

人物介绍：林晚是邮局新来的职员。
音效：雨声加大。
△ 林晚撑伞站定。

（下转第一集续集）
"""),
    ("bad_manual_sub_手册_v1.md", "manual", ["S07", "T03"], False,
     "反例：手册视频段缺挂载与参数子节 + 正文写第一集", """# 《样片》第一集 · 画布操作手册（v1）

## 一、通用设定

x

## 二、成片总装序

x

## 三、切镜卡

x

## 四、【视频1】13s · 门厅

### 1. 分镜图提示词

x

### 2. 视频提示词

x
"""),
    ("OUT_样片_第1集画布操作手册_标识豁免_v1.md", "manual", [], True,
     "标识符豁免正例：资产登记名 @R22_定稿 与路径反引号含『定稿/2026』不得触发 M 系禁词", """# 《样片》第1集 · 画布操作手册（v1）

## 一、通用设定

参考资产表：`90_素材库/定稿/2026-12-04/底图.png` 与 @R22-A_安检区_定稿。

## 二、成片总装序

【视频1】。

## 三、切镜卡

不生成。

## 四、【视频1】13s · 门厅

### 1. 分镜图提示词

首帧（0s）：中景。

### 2. 视频提示词（可直接复制）

参考资产：@R22-A_安检区_定稿；场景：邮局。

### 3. 挂载与参数

底图=@R22-A_安检区_定稿。

### 4. 衔接

硬切。

## 附录A 生产备注

x
"""),
]


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode, p.stdout + p.stderr


def write_all():
    CASES.mkdir(parents=True, exist_ok=True)
    out = []
    for name, t, exp, ok, desc, body in CASES_DEF:
        p = CASES / name
        p.write_text(body, encoding="utf-8")
        out.append((p, t, exp, ok, desc))
    return out


def main():
    fails = 0
    total = 0
    for p, t, exp_codes, expect_ok, desc in write_all():
        total += 1
        cmd = [sys.executable, str(CHECK), str(p)] + (["--type", t] if t else [])
        rc, out = run(cmd)
        got_codes = {line.split("|")[1].strip() for line in out.splitlines() if line.startswith("FAIL ")}
        missing = [c for c in exp_codes if c not in got_codes]
        good = (rc == 0) if expect_ok else (rc == 1)
        if missing or not good:
            fails += 1
            print(f"✗ FAIL 不符 | {p.name} | {desc}")
            print(f"   期望期望码 {exp_codes} 全中，实得 {sorted(got_codes)}，rc={rc}；缺 {missing}")
        else:
            print(f"✓ {'正例通过' if expect_ok else '反例精准命中'} | {desc}")

    # 项目覆盖骨架（--layout-override）测试
    ov_json = CASES / "override_skeleton.json"
    ov_json.write_text('{"dagang": ["作品简介", "故事大纲"]}', encoding="utf-8")
    ov_md = CASES / "OUT_样片_自定义骨架_大纲_v1.md"
    ov_md.write_text("# 《样片》大纲（v1）\n\n## 一、作品简介\n\nx\n\n## 二、故事大纲\n\ny\n", encoding="utf-8")
    total += 1
    rc, out = run([sys.executable, str(CHECK), str(ov_md), "--layout-override", str(ov_json)])
    if rc == 0:
        print("✓ 项目自定义骨架生效 | --layout-override 接管骨架判定")
    else:
        fails += 1
        print(f"✗ --layout-override 失败\n{out}")

    # project_status.py 门禁与流转测试（内存备份还原，不删文件）
    sdir = HERE / "status_cases"
    (sdir / "Projects").mkdir(parents=True, exist_ok=True)
    (sdir / "00_原著与大纲" / "样片").mkdir(parents=True, exist_ok=True)
    out_f = sdir / "00_原著与大纲" / "样片" / "OUT_样片_1-10集大纲_初版_v1.md"
    out_f.write_text("x", encoding="utf-8")
    pf = sdir / "Projects" / "PROJECT_样片.md"
    orig = "# PROJECT_样片\n\n## 2. 环节状态表\n\n| 环节 | 状态 | 当前主版 | 更新时间 |\n|---|---|---|---|\n" + \
        "\n".join(f"| {k} {lbl} | ⏸ 待开始 | — | — |" for k, lbl in
                  [("一", "小说"), ("二", "剧本"), ("三", "风格"), ("四", "资产"),
                   ("五", "分镜"), ("六", "视频提示词"), ("七", "检查与交付")]) + "\n"
    pf.write_text(orig, encoding="utf-8")
    status_cases = [
        (["--project-dir", str(sdir)], 0, "状态读取正例（输出进度与 next）", True),
        (["--project-dir", str(sdir), "--mark", "二", "已确认"], 3, "门禁：未加 --creator-confirmed 拒绝标已确认", False),
        (["--project-dir", str(sdir), "--mark", "二", "就绪"], 3, "门禁：别名『就绪』禁止直接写入（拒绝非四态输入）", False),
        (["--project-dir", str(sdir), "--mark", "二", "终版"], 3, "门禁：非法状态词『终版』拒绝", False),
        (["--project-dir", str(sdir), "--mark", "一", "待确认", "--main-version", "OUT_样片_1-10集大纲_初版_v1.md"], 0,
         "流转：一环标待确认并登记主版", True),
    ]
    try:
        for extra, want_rc, desc, keep in status_cases:
            total += 1
            rc, out = run([sys.executable, str(STATUS)] + extra)
            ok = rc == want_rc and (want_rc != 0 or "进度：" in out)
            if ok:
                print(f"✓ 状态脚本符合预期 | {desc}")
            else:
                fails += 1
                print(f"✗ 状态脚本不符 | {desc} | rc={rc} want={want_rc}\n{out[:300]}")
        # S 档新增门禁：依赖 preflight / 依赖环 / 目录冲突拆批 / --check / standup / .bak
        extra_s = [
            (["--project-dir", str(sdir), "--preflight", "二"], 4, "preflight：一环未确认时拒绝二环开工(rc=4)"),
            (["--project-dir", str(sdir), "--mark", "一", "已确认", "--creator-confirmed"], 0, "确认一环（带 --creator-confirmed）"),
            (["--project-dir", str(sdir), "--preflight", "二"], 0, "preflight：一环已确认后二环放行(rc=0)"),
            (["--project-dir", str(sdir), "--deps", '{"二":["三"],"三":["二"]}', "--parallel-plan"], 3, "依赖环：二↔三循环依赖被拒绝(rc=3)"),
            (["--project-dir", str(sdir), "--deps", '{"三":["二"],"四":["二"]}', "--parallel-plan"], 0, "并行计划：三/四同占 02 目录被自动拆入不同批次"),
            (["--project-dir", str(sdir), "--check"], 0, "--check：全四态标准写法通过(rc=0)"),
            (["--project-dir", str(sdir), "--standup"], 0, "--standup：脚本输出 standup 报表(rc=0)"),
        ]
        try:
            for extra, want_rc, desc in extra_s:
                total += 1
                rc, out = run([sys.executable, str(STATUS)] + extra)
                if rc == want_rc:
                    print(f"✓ S 档门禁符合预期 | {desc}")
                else:
                    fails += 1
                    print(f"✗ S 档门禁不符 | {desc} | rc={rc} want={want_rc}\n{out[:300]}")
            # 缺失行自动补齐测试：把「七」行删掉后 --mark 七 待确认 应自动补回末尾
            orig_text = orig
            no7 = "\n".join(l for l in orig_text.splitlines() if not l.startswith("| 七 "))
            pf.write_text(no7 + "\n", encoding="utf-8")
            rc7, _ = run([sys.executable, str(STATUS), "--project-dir", str(sdir), "--mark", "七", "待确认"])
            total += 1
            t7 = pf.read_text(encoding="utf-8")
            if rc7 == 0 and "| 七 检查与交付 | 🟡 待确认 |" in t7 and t7.index("| 六 ") < t7.index("| 七 "):
                print("✓ --mark 缺失行自动按序号补齐")
            else:
                fails += 1
                print("✗ --mark 缺失行补齐失败")
            pf.write_text(orig, encoding="utf-8")
            # 非标准状态 --check 拒绝 + .bak 备份存在性
            pf.write_text(orig.replace("⏸ 待开始", "✅ 就绪", 1), encoding="utf-8")
            rc_bad, _ = run([sys.executable, str(STATUS), "--project-dir", str(sdir), "--check"])
            total += 1
            if rc_bad == 4:
                print("✓ --check 拒绝非标准写法（就绪混入）")
            else:
                fails += 1
                print(f"✗ --check 应拒绝非标准状态，实得 rc={rc_bad}")
            pf.write_text(orig, encoding="utf-8")
            run([sys.executable, str(STATUS), "--project-dir", str(sdir), "--mark", "一", "进行中"])
            total += 1
            if (sdir / "Projects" / "PROJECT_样片.md.bak").is_file():
                print("✓ 状态写入自动备份 .bak 生成")
            else:
                fails += 1
                print("✗ 状态写入未生成 .bak 备份")
        finally:
            pf.write_text(orig, encoding="utf-8")
        # 最后一例必须真正落盘且主版与目录一致（先置回待确认再断言）
        run([sys.executable, str(STATUS), "--project-dir", str(sdir), "--mark", "一", "待确认",
             "--main-version", "OUT_样片_1-10集大纲_初版_v1.md"])
        total += 1
        content = pf.read_text(encoding="utf-8")
        if "🟡 待确认" in content and "OUT_样片_1-10集大纲_初版_v1.md" in content:
            print("✓ 状态脚本落盘核对 | PROJECT.md 写入图标+四态枚举且主版已更新")
        else:
            fails += 1
            print("✗ 状态脚本落盘不符")
    finally:
        pf.write_text(orig, encoding="utf-8")

    print(f"—— 段落架构与状态测试汇总：{total - fails}/{total} 通过 ——")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
