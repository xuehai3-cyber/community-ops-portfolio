# -*- coding: utf-8 -*-
"""
诛仙2 社区运营仿真沙盘（P4）
玩家侧论坛 + 运营后台 + 关键词加权监控 + 数据看板 + 周报复盘
注意：全部数据为仿真生成，页面显著标注，不冒充真实社区数据。
"""
import json
import random
import time
from datetime import datetime, timedelta
from pathlib import Path

import streamlit as st

st.set_page_config(page_title="诛仙2 · 社区运营沙盘（仿真）", page_icon="🏘️", layout="wide")

# ---------------- 人设 ----------------
ARCHETYPES = {
    "外观党": {"tone": "兴奋、晒图、问获取途径", "weight": 0.22,
            "positive": ["这个外观真的绝", "染色也太好看了", "截图发不完"],
            "negative": ["好看是好看，就是太贵", "又是限时，没抢到"]},
    "战力党": {"tone": "算数值、问强度", "weight": 0.18,
            "positive": ["这波属性可以", "保底算下来不亏", "融炼材料够了"],
            "negative": ["数值没提升，纯换皮", "又要肝"]},
    "剧情党": {"tone": "聊设定、考据", "weight": 0.14,
            "positive": ["九尾天狐的设定考据了山海经", "这段剧情有味道"],
            "negative": ["剧情越来越敷衍"]},
    "吐槽党": {"tone": "开喷、挑刺", "weight": 0.16,
            "positive": ["行吧这次还行"],
            "negative": ["又逼氪", "套路太熟了", "这活动是给氪佬准备的吧"]},
    "潜水党": {"tone": "短句、围观", "weight": 0.18,
            "positive": ["路过看看", "蹲一个结论", "+1"],
            "negative": ["不敢说话，怕被喷"]},
    "羊毛党": {"tone": "盯折扣、算返利", "weight": 0.12,
            "positive": ["双十二这折扣可以冲", "返利重置了先充值"],
            "negative": ["福利一年不如一年"]},
}

NAMES = {
    "外观党": ["染色仓库吃灰", "仙狐衣收藏家", "只抽外观", "截图狂魔", "月灵石花光了"],
    "战力党": ["算数值的", "保底计算器", "丹凤铃满融炼", "战力优先", "面板党"],
    "剧情党": ["山海经考据员", "看剧情的", "原著党", "世界观爱好者", "台词本收集者"],
    "吐槽党": ["人间清醒", "策划进来挨打", "不氪不肝", "佛系玩家", "退游边缘"],
    "潜水党": ["路过", "吃瓜群众", "蹲坑", "看帖不说话", "新来的"],
    "羊毛党": ["双十二冲", "返利猎人", "折扣侦探", "薅羊毛", "精打细算"],
}
for k, v in NAMES.items():
    names = [f"{n}{i+1:02d}" if False else n for i, n in enumerate(v)]
    for i in range(len(names), 8):
        names.append(f"{k}{i+1:02d}")
    NAMES[k] = names[:8]

def build_personas():
    people = []
    for arch, cfg in ARCHETYPES.items():
        for name in NAMES[arch][:7]:
            people.append({"name": name, "arch": arch, "tone": cfg["tone"]})
    return people[:40]

PERSONAS = build_personas()

# ---------------- 关键词权重 ----------------
KEYWORDS = {
    "外观": {"words": ["外观", "时装", "染色", "仙狐", "好看"], "weight": 2, "topic": "外观"},
    "抽卡": {"words": ["抽", "保底", "必得", "丹凤铃", "卡池"], "weight": 2, "topic": "抽卡"},
    "福利": {"words": ["福利", "返利", "折扣", "双十二", "返场"], "weight": 1, "topic": "福利"},
    "剧情": {"words": ["剧情", "设定", "山海经", "考据"], "weight": 1, "topic": "剧情"},
    "氪金": {"words": ["氪金", "逼氪", "氪佬", "套路", "坑", "贵"], "weight": -2, "topic": "付费"},
    "技术": {"words": ["卡顿", "掉线", "闪退", "卡"], "weight": -2, "topic": "技术"},
    "失望": {"words": ["失望", "敷衍", "退游", "不想玩"], "weight": -3, "topic": "口碑"},
}

def score_text(text):
    s = 0
    hits = []
    for name, cfg in KEYWORDS.items():
        for w in cfg["words"]:
            if w in text:
                s += cfg["weight"]
                hits.append(name)
                break
    return s, sorted(set(hits))

# ---------------- 种子帖（玩家口吻） ----------------
SEED = [
    ("外观党", "仙狐衣今天抽到了，染色之后真的绝，放两张截图给姐妹们看", ["外观"]),
    ("外观党", "背饰流云摇月是不是只能抽？没有直购吗", ["外观"]),
    ("战力党", "丹凤铃守势220，配满融炼的话面板能涨一大截，已备好材料", ["抽卡"]),
    ("战力党", "15抽保底算了一下，比之前那个池子良心", ["抽卡"]),
    ("剧情党", "九尾天狐的设定考据了山海经吧？这段文案有味道", ["剧情"]),
    ("吐槽党", "又是限时卡池加双倍充值，套路太熟了，吃点好的吧", ["付费"]),
    ("吐槽党", "双十二看着热闹，算下来还是要氪金", ["付费"]),
    ("羊毛党", "充值返利重置了，双十二这折扣可以先冲一波", ["福利"]),
    ("羊毛党", "时装五折返场，星澜这套终于等到", ["福利", "外观"]),
    ("潜水党", "蹲一个大佬结论：丹凤铃值不值得冲", ["抽卡"]),
    ("潜水党", "路过看看有没有外观返场", ["外观"]),
    ("战力党", "澜霄宫500次上限，非洲人顶不住，建议留券", ["抽卡"]),
    ("吐槽党", "今天维护后有点卡顿，进图掉帧", ["技术"]),
    ("外观党", "仙狐发和仙狐靴都出了，就差仙狐衣，纠结要不要继续抽", ["外观", "抽卡"]),
]

def init_state():
    if "posts" not in st.session_state:
        posts = []
        base = datetime.now() - timedelta(days=6)
        for i, (arch, text, tags) in enumerate(SEED):
            s, hits = score_text(text)
            posts.append({
                "id": i + 1,
                "author": NAMES[arch][i % 7],
                "arch": arch,
                "text": text,
                "tags": tags,
                "likes": random.randint(3, 60),
                "comments": [],
                "pinned": False,
                "official": False,
                "time": (base + timedelta(hours=i * 8)).strftime("%m-%d %H:%M"),
                "score": s,
                "hits": hits,
            })
        st.session_state.posts = posts
        st.session_state.next_id = len(posts) + 1
        st.session_state.day = 7

def add_post(author, arch, text, official=False):
    s, hits = score_text(text)
    st.session_state.posts.append({
        "id": st.session_state.next_id,
        "author": author, "arch": arch, "text": text,
        "tags": sorted(set(hits)), "likes": 0, "comments": [],
        "pinned": False, "official": official,
        "time": datetime.now().strftime("%m-%d %H:%M"),
        "score": s, "hits": hits,
    })
    st.session_state.next_id += 1

def react(official_post):
    """运营发帖后，按人设权重生成反应"""
    reactions = []
    text = official_post["text"]
    score, hits = score_text(text)
    for p in PERSONAS:
        cfg = ARCHETYPES[p["arch"]]
        if random.random() > cfg["weight"] * 1.6:
            continue
        if score >= 0:
            base = random.choice(cfg["positive"])
        else:
            base = random.choice(cfg["negative"])
        if "外观" in hits and p["arch"] == "外观党":
            base = f"这套外观真好看，怎么获取？"
        if "付费" in hits and p["arch"] == "吐槽党":
            base = "又来了，钱包顶不住"
        if "抽卡" in hits and p["arch"] == "战力党":
            base = "算了下保底，能接受"
        official_post["comments"].append({"author": p["name"], "arch": p["arch"], "text": base})
        official_post["likes"] += 1
        reactions.append((p["name"], base))
    return reactions

# ---------------- 页面 ----------------
st.markdown("""
<style>
  .stApp{background:#f7f5f0}
  .sim-banner{background:#fdf1ea;border:1px solid #e8c9bd;color:#8a3a2a;border-radius:10px;
    padding:10px 14px;font-size:13px;margin-bottom:14px}
  .post{background:#fffdf9;border:1px solid #e7dfcf;border-radius:12px;padding:14px 16px;margin-bottom:10px}
  .post .meta{font-size:12px;color:#8a7f74;margin-bottom:6px}
  .post .body{font-size:14.5px;color:#1f2328;line-height:1.7}
  .post .tags{margin-top:8px}
  .tag{display:inline-block;font-size:11px;padding:1px 8px;border-radius:999px;
    background:#f1ede4;color:#6b7280;margin-right:6px}
  .tag.neg{background:#fbe9e7;color:#a8402f}
  .cmt{font-size:13px;color:#5d6572;margin:4px 0 0 10px}
  .kpi{background:#fffdf9;border:1px solid #e7dfcf;border-radius:10px;padding:14px 16px}
  .kpi b{display:block;font-size:24px}
  .kpi span{font-size:12px;color:#6b7280}
</style>
""", unsafe_allow_html=True)

init_state()
st.title("🏘️ 诛仙2 · 社区运营沙盘")
st.markdown('<div class="sim-banner">⚠️ 仿真演示：本页所有玩家、帖子、数据均为程序模拟生成，用于演示社区运营的「动作 → 反应 → 复盘」链路，不代表真实社区数据。</div>', unsafe_allow_html=True)

def render_post(p):
    tags = "".join(f'<span class="tag{" neg" if p["score"]<0 else ""}">{t}</span>' for t in p["tags"])
    pin = "📌 " if p["pinned"] else ""
    off = "🔵 官方 · " if p["official"] else ""
    cmts = "".join(f'<div class="cmt">↳ {c["author"]}（{c["arch"]}）：{c["text"]}</div>' for c in p["comments"][:8])
    st.markdown(f'''<div class="post">
      <div class="meta">{pin}{off}{p["author"]}（{p["arch"]}） · {p["time"]} · 👍 {p["likes"]}</div>
      <div class="body">{p["text"]}</div>
      <div class="tags">{tags}</div>{cmts}
    </div>''', unsafe_allow_html=True)

tab_plaza, tab_ops, tab_radar, tab_dash, tab_report = st.tabs(
    ["社区广场", "运营后台", "监控雷达", "数据看板", "AI 周报"])

# 社区广场
with tab_plaza:
    c1, c2 = st.columns([2, 1])
    with c1:
        st.subheader("帖子流")
        posts = sorted(st.session_state.posts, key=lambda x: (not x["pinned"], -x["id"]))
        for p in posts[:30]:
            render_post(p)
    with c2:
        st.subheader("在线玩家（40 位仿真 persona）")
        arch_count = {}
        for p in PERSONAS:
            arch_count[p["arch"]] = arch_count.get(p["arch"], 0) + 1
        for a, n in arch_count.items():
            st.markdown(f"- {a}：{n} 人")
        st.caption("人设决定他们对不同内容的反应：外观党追外观，吐槽党盯付费，战力党算数值。")

# 运营后台
with tab_ops:
    st.subheader("发一条运营内容")
    kind = st.radio("类型", ["爆料帖", "活动公告", "福利帖"], horizontal=True)
    text = st.text_area("内容", height=100,
        placeholder="例：新外观「仙狐衣」返场，双十二期间限时获取")
    pin = st.checkbox("置顶")
    if st.button("发布并观察社区反应", type="primary", disabled=not text.strip()):
        arch = {"爆料帖": "官方小助手", "活动公告": "官方运营", "福利帖": "官方福利官"}[kind]
        add_post(arch, kind, text, official=True)
        newp = st.session_state.posts[-1]
        newp["pinned"] = pin
        reacts = react(newp)
        st.success(f"已发布。{len(reacts)} 位玩家做出反应（评论/点赞）。")
        for name, t in reacts[:10]:
            st.write(f"- {name}：{t}")
    st.divider()
    st.subheader("发奖励 / 置顶管理")
    st.caption("演示版：奖励发放只记录动作，不做真实发放。")
    if st.button("给本周活跃玩家发 88 仙钞（示例）"):
        st.session_state.setdefault("rewards", []).append(
            {"time": datetime.now().strftime("%m-%d %H:%M"), "item": "仙钞 88", "to": "本周活跃 Top10"})
        st.success("已记录：仙钞 88 → 本周活跃 Top10（仿真）")
    for r in st.session_state.get("rewards", []):
        st.write(f"- {r['time']} {r['item']} → {r['to']}")

# 监控雷达
with tab_radar:
    st.subheader("关键词加权监控")
    posts = st.session_state.posts
    total = sum(p["score"] for p in posts)
    pos = sum(1 for p in posts if p["score"] > 0)
    neg = sum(1 for p in posts if p["score"] < 0)
    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(f'<div class="kpi"><b>{total:+d}</b><span>舆情指数（加权）</span></div>', unsafe_allow_html=True)
    c2.markdown(f'<div class="kpi"><b>{pos}</b><span>正向帖</span></div>', unsafe_allow_html=True)
    c3.markdown(f'<div class="kpi"><b>{neg}</b><span>负向帖</span></div>', unsafe_allow_html=True)
    c4.markdown(f'<div class="kpi"><b>{len(posts)}</b><span>监控帖数</span></div>', unsafe_allow_html=True)

    st.markdown("**词库与权重**")
    rows = []
    for name, cfg in KEYWORDS.items():
        rows.append({"主题": name, "权重": cfg["weight"], "触发词": "、".join(cfg["words"]), "归类": cfg["topic"]})
    st.dataframe(rows, use_container_width=True, hide_index=True)

    st.markdown("**主题聚合**")
    topic_stat = {}
    for p in posts:
        for h in p["hits"]:
            topic_stat.setdefault(h, {"count": 0, "score": 0})
            topic_stat[h]["count"] += 1
            topic_stat[h]["score"] += p["score"]
    if topic_stat:
        st.dataframe([{"主题": k, "提及次数": v["count"], "加权得分": v["score"]} for k, v in sorted(topic_stat.items(), key=lambda x: -x[1]["count"])],
                     use_container_width=True, hide_index=True)

    st.markdown("**负向 Top 3（需跟进）**")
    negp = sorted([p for p in posts if p["score"] < 0], key=lambda x: x["score"])[:3]
    for p in negp:
        st.markdown(f"> {p['text']} —— {p['author']}（{p['arch']}），加权 {p['score']:+d}")

# 数据看板
with tab_dash:
    st.subheader("社区数据（仿真）")
    posts = st.session_state.posts
    days = {}
    for i in range(7):
        d = (datetime.now() - timedelta(days=6 - i)).strftime("%m-%d")
        days[d] = 0
    for p in posts:
        d = p["time"][:5]
        if d in days:
            days[d] += 1
    import pandas as pd
    df = pd.DataFrame({"日期": list(days.keys()), "发帖量": list(days.values())})
    df["互动量"] = [random.randint(35, 120) + v * 8 for v in df["发帖量"]]
    df["粉丝净增"] = [random.randint(-20, 90) for _ in df["发帖量"]]
    st.line_chart(df.set_index("日期"))
    c1, c2, c3 = st.columns(3)
    c1.markdown(f'<div class="kpi"><b>{sum(df["互动量"])}</b><span>本周互动总量</span></div>', unsafe_allow_html=True)
    c2.markdown(f'<div class="kpi"><b>{sum(df["粉丝净增"])}</b><span>本周粉丝净增</span></div>', unsafe_allow_html=True)
    c3.markdown(f'<div class="kpi"><b>{len(posts)}</b><span>本周帖子总数</span></div>', unsafe_allow_html=True)
    st.caption("仿真数据：用于演示复盘链路，不来自真实后台。")

# AI 周报
with tab_report:
    st.subheader("本周复盘（按 weekly-review 模板生成）")
    posts = st.session_state.posts
    total = sum(p["score"] for p in posts)
    topic_stat = {}
    for p in posts:
        for h in p["hits"]:
            topic_stat[h] = topic_stat.get(h, 0) + 1
    top_topics = sorted(topic_stat.items(), key=lambda x: -x[1])[:3]
    neg = [p for p in posts if p["score"] < 0]
    report = f"""# 本周社区复盘（仿真 · W{st.session_state.day}）

## 一、目标 vs 实际
| 指标 | 目标 | 实际 | 差异 | 判定 |
|------|------|------|------|------|
| 发帖量 | 12 | {len(posts)} | {len(posts)-12:+d} | {"达标" if len(posts)>=12 else "未达标"} |
| 舆情指数 | ≥0 | {total:+d} | {total:+d} | {"健康" if total>=0 else "偏负"} |
| 负向帖 | ≤2 | {len(neg)} | {len(neg)-2:+d} | {"可控" if len(neg)<=2 else "需干预"} |

## 二、三个关键变化
1. 发帖总量 {len(posts)} 条，覆盖玩家自发与运营发帖。
2. 舆情指数 {total:+d}，{"整体正向" if total>=0 else "整体偏负，需处理付费与技术话题"}。
3. 负向帖 {len(neg)} 条，集中在 {("、".join(sorted({p["hits"][0] for p in neg if p["hits"]})) or "无")}。

## 三、归因
- 正向来源：{"、".join(f"{k}（{v} 次）" for k, v in top_topics) or "暂无"}
- 负向来源：{"；".join(p["text"][:28] + "…" for p in neg[:2]) or "暂无"}
- 排除项：仿真环境无投放与外部事件，波动只看内容本身。

## 四、舆情观察
- 负向原话：
"""
    for p in neg[:3]:
        report += f"  - \"{p['text']}\" —— {p['author']}（{p['arch']}）\n"
    report += """
## 五、下周三个动作
1. 外观类内容占比从 25% 提到 35%（依据：外观主题提及最多，正向互动高）
2. 付费相关帖统一话术模板再回复一轮（依据：负向集中在付费话题）
3. 技术问题（卡顿/掉线）转交并公示处理进度（依据：技术负向容易被放大）

## 六、数据说明
本报告基于仿真沙盘数据生成，用于演示复盘方法；真实数据接入后流程不变。
"""
    st.markdown(report)
    st.download_button("下载周报 md", report, file_name="社区周报-仿真.md", mime="text/markdown")
    st.caption("周报为规则生成；接入大模型后可自动润色与补充上下文（接口已预留）。")

st.markdown("---")
st.caption("诛仙2 社区运营沙盘 · 求职练习项目 · 全部数据为仿真生成 · 不冒充真实社区数据")
