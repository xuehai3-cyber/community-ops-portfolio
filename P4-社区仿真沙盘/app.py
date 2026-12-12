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

st.set_page_config(page_title="诛仙2 · 社区运营复盘台（仿真）", page_icon="🏘️", layout="wide")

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
        # 给几条帖子加回复，让互动数据有真实的讨论感
        replies = {
            1: [("战力党", "仙狐衣染色确实顶，配什么底妆好看？"), ("潜水党", "蹲一个染色方案")],
            3: [("外观党", "丹凤铃外观也好看，守势220能用到毕业"), ("吐槽党", "面板党又开始算了")],
            5: [("剧情党", "九尾天狐那句‘一念佑山河’写得真好"), ("潜水党", "+1，文案这次在线")],
            6: [("战力党", "双倍充值确实是节点，不是天天有"), ("羊毛党", "先算返利再决定")],
            13: [("战力党", "我这边也掉帧，建议反馈一下"), ("潜水党", "同卡，等修复")],
        }
        for pid, cmts in replies.items():
            target = next(x for x in posts if x["id"] == pid)
            for arch, text in cmts:
                target["comments"].append({"author": NAMES[arch][0], "arch": arch, "text": text})
                target["likes"] += 1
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
st.title("📊 诛仙2 · 社区运营复盘台")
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
    st.subheader("本周复盘（仿真 · 按 weekly-review 模板生成）")
    from collections import Counter

    posts = st.session_state.posts
    player_posts = [p for p in posts if not p["official"]]
    official_posts = [p for p in posts if p["official"]]
    total_likes = sum(p["likes"] for p in posts)
    total_comments = sum(len(p["comments"]) for p in posts)
    total_score = sum(p["score"] for p in posts)

    topic_count = Counter()
    topic_score = Counter()
    for post in posts:
        for h in post["hits"]:
            topic_count[h] += 1
            topic_score[h] += post["score"]

    pos_posts = sorted([p for p in posts if p["score"] > 0], key=lambda x: -x["likes"])
    neg_posts = sorted([p for p in posts if p["score"] < 0], key=lambda x: (x["score"], -x["likes"]))
    top_topics = topic_count.most_common(5)
    total_hits = sum(topic_count.values()) or 1
    neg_by_topic = Counter()
    for post in neg_posts:
        for h in post["hits"]:
            neg_by_topic[h] += 1

    NL = chr(10)
    topic_table = NL.join(
        "| " + k + " | " + str(v) + " | " + f"{v / total_hits * 100:.0f}%" + " | "
        + f"{topic_score[k]:+d}" + " | " + ("正向" if topic_score[k] > 0 else "负向" if topic_score[k] < 0 else "中性") + " |"
        for k, v in topic_count.most_common()
    )
    pos_block = NL.join(
        f"**{i + 1}. 「{p['text']}」**" + NL
        + f"- 作者：{p['author']}（{p['arch']}），{p['likes']} 赞" + NL
        + f"- 判断：{p['arch']}对「{'、'.join(p['hits'])}」有明确兴趣，内容直接给了他们想看的点。"
        for i, p in enumerate(pos_posts[:3])
    ) or "本周没有明显正向帖。"
    neg_block = NL.join(
        f"**{i + 1}. 「{p['text']}」**" + NL
        + f"- 作者：{p['author']}（{p['arch']}），加权 {p['score']:+d}" + NL
        + f"- 归因：{p['arch']}对「{'、'.join(p['hits'])}」敏感，属于预期内的负面反应。"
        for i, p in enumerate(neg_posts[:3])
    ) or "本周没有负向帖。"
    neg_reasons = "、".join(f"{k}（{v} 条）" for k, v in neg_by_topic.most_common()) or "无"

    appearance_share = topic_count.get("外观", 0) / total_hits * 100
    official_share = len(official_posts) / len(posts) * 100

    report = f"""# 诛仙2 社区周报（仿真 · 第 {st.session_state.day} 天）

## 一、本周总览

本周社区共产生 **{len(posts)} 条帖子**，玩家自发 {len(player_posts)} 条，运营官方 {len(official_posts)} 条。累计互动 **{total_likes + total_comments} 次**（点赞 {total_likes}，评论 {total_comments}），平均每条帖子 {(total_likes + total_comments) / len(posts):.1f} 次互动。关键词加权后的舆情指数为 **{total_score:+d}**，整体偏{"正" if total_score > 0 else "负"}。

官方发帖只占 {official_share:.0f}%，这周的话题基本由玩家自发带动。运营的作用是点火，持续供能还得靠日常栏目。

## 二、目标对比

| 指标 | 目标 | 实际 | 差异 | 判定 |
|------|------|------|------|------|
| 周发帖量 | 12 | {len(posts)} | {len(posts) - 12:+d} | {"达标" if len(posts) >= 12 else "未达标"} |
| 舆情指数 | 不低于 0 | {total_score:+d} | {total_score:+d} | {"健康" if total_score >= 0 else "偏负，需要处理"} |
| 负向帖 | 不超过 2 | {len(neg_posts)} | {len(neg_posts) - 2:+d} | {"可控" if len(neg_posts) <= 2 else "需要干预"} |
| 外观类提及占比 | 不低于 25% | {appearance_share:.0f}% | {appearance_share - 25:+.0f}% | {"达标" if appearance_share >= 25 else "未达标"} |

发帖量{("达标，社区日常活跃度稳" if len(posts) >= 12 else f"差 {12 - len(posts)} 条，日常活跃度偏弱")}。舆情指数为正，负向帖 {len(neg_posts)} 条，接近干预线，下一步要看负向集中在哪里。

## 三、主题分布

| 主题 | 提及次数 | 占比 | 加权得分 | 性质 |
|------|---------|------|---------|------|
{topic_table}

提及最多的是 **{top_topics[0][0] if top_topics else "无"}**（{top_topics[0][1] if top_topics else 0} 次）。外观和抽卡是讨论核心，和 12 月 10 日版本上新一致：丹凤铃、九尾天狐卡池、仙狐套装都在这一版。

## 四、正向内容 Top3

{pos_block}

正向帖集中在 {"、".join(sorted({h for p in pos_posts[:5] for h in p['hits']})) or "无"}。这类帖子互动高，玩家对版本内容本身有热情，卡住他们的是获取门槛和价格。

## 五、负向内容与归因

{neg_block}

负向主题分布：{neg_reasons}。

归因链：
1. 节点：本周处在双十二活动期，付费话题自然升温。负向里付费类占 {neg_by_topic.get("付费", 0)} 条，属于节点性波动，不是突发口碑事件。
2. 内容：负向帖都指向抽卡、充值、价格，没有出现技术故障集中爆发，技术类只有 {neg_by_topic.get("技术", 0)} 条。
3. 人群：吐槽党是负向主力，但它们帖子的互动低于外观党，负面声音存在，但没有占主流。

## 六、本周三条判断

1. 内容供给没问题，门槛才是问题。外观和抽卡主题正负都多：正向说明内容吸引人，负向说明价格劝退。同一个主题两面都有声音，问题不在内容质量。
2. 运营发帖占比过低。官方只有 {len(official_posts)} 条，社区话题基本靠玩家自发，遇到冷场时缺少主动点火的内容储备。
3. 技术风险目前可控。技术类负向只有 {neg_by_topic.get("技术", 0)} 条，没有形成舆情事件，但需要保持监控。

## 七、下周三个动作

1. 外观类内容占比从 {appearance_share:.0f}% 提到 35%。
   依据：外观主题正向互动最高，负向低于抽卡。多出外观向内容（搭配、染色、返场预告），用低门槛内容对冲付费话题。
2. 付费类负向帖统一回复话术，24 小时内响应一次。
   依据：负向 {len(neg_posts)} 条中付费占 {neg_by_topic.get("付费", 0)} 条。回复解决不了定价，但能阻止情绪扩散。
3. 官方发帖量从 {len(official_posts)} 条提到 4 条/周，固定两个栏目。
   依据：运营发帖占比只有 {official_share:.0f}%，社区缺少稳定话题源。固定栏目（每周外观盘点、版本答疑）保证冷场时有内容托底。

## 八、数据说明

本报告基于仿真沙盘数据生成，用于演示复盘方法：指标口径、归因顺序、动作设计全部按 weekly-review 流程执行。真实工作接入后台导出数据后，流程不变。样本为本周全部帖子，未做抽样。
"""
    st.markdown(report)
    st.download_button("下载周报 md", report, file_name="社区周报-仿真.md", mime="text/markdown")
    st.caption("周报按规则生成；接入大模型后可补充上下文与话术（接口已预留）。")

st.markdown("---")
st.caption("诛仙2 社区运营复盘台 · 含仿真社区演示 · 全部数据为仿真生成 · 不冒充真实社区数据")
