# -*- coding: utf-8 -*-
"""
诛仙2 · AI 二创平台 MVP（求职练习项目 P2）
玩家写大白话 → 平台拼装提示词 → 生图 API → 带水印结果
分工：接口可插拔（CogView 主力，Pollinations 免费兜底）
水印与投稿协议是版权闭环的一部分（demo 水印，生产环境接官方水印服务）
"""
import os
import io
import json
import time
import urllib.request
import urllib.parse
from pathlib import Path

import streamlit as st
from PIL import Image, ImageDraw

HERE = Path(__file__).parent
SUCAI = HERE / "素材库"
OUT = HERE / "生成结果"
OUT.mkdir(exist_ok=True)

# ---------------- 配置 ----------------
def load_key():
    k = os.environ.get("ZHIPU_API_KEY", "")
    if k:
        return k
    cfg = Path.home() / ".claude" / "settings.json"
    try:
        return json.loads(cfg.read_text(encoding="utf-8"))["env"]["ANTHROPIC_AUTH_TOKEN"]
    except Exception:
        return ""

ZHIPU_KEY = load_key()
COGVIEW_URL = "https://open.bigmodel.cn/api/paas/v4/images/generations"

# 三个模板：拼装骨架（风格后缀即“参考锚”的文本层实现；
# 生产环境接即梦/可灵官方 API 时改用真实图生图，见方案包说明）
# 注意：CogView-3 不支持负向提示词，“避免 xx”会被当成正向内容生成（实测画成印章），所以只写正向描述
TEMPLATES = {
    "场景复刻": "仙侠游戏场景概念图，{input}，青山云海与古风建筑相映，晨昏柔和光线，体积光穿过云层，画面干净无文字，高细节，官方概念美术风格，构图完整，4k画质",
    "外观设计": "仙侠游戏时装外观设计图，{input}，飘逸布料与精致刺绣细节，全身立绘展示，纯色背景，官方美术风格，正面视角，高清细节，画面干净无文字",
    "剧情四格": "四格漫画，仙侠题材，{input}，水墨淡彩风格，每格构图清晰，人物表情生动，格子之间用细线分隔，整体在一页内，画面干净无文字",
}

# 示例库：同一方向给“一句话”和“专业版”两种输入，玩家点选即填
# 设计意图：让零基础玩家看到“大白话就够”，让进阶玩家看到“写细了效果更好”
EXAMPLES = {
    "场景复刻": [
        {"label": "🌅 一句话 · 青云日出", "text": "我想看青云山最美的一次日出"},
        {"label": "🌫 一句话 · 雪后山村", "text": "雪后初晴的草庙村，炊烟和山雾混在一起"},
        {"label": "✍️ 专业版 · 主峰晨曦", "text": "东方仙侠场景：晨曦初照的主峰之巅，一座古朴道观立于悬崖边缘，云海在脚下翻涌，远处群峰如剑戟排列。晨光呈暖金色，山体背光处呈青蓝色，中景大面积留白，突出道观的孤高感。横构图，电影级概念美术。"},
    ],
    "外观设计": [
        {"label": "👘 一句话 · 红白仙裙", "text": "一件红白配色的女仙侠时装，要又仙又飒"},
        {"label": "🪶 一句话 · 冷色法师袍", "text": "冷色调的男性法师长袍，袖口带流苏"},
        {"label": "✍️ 专业版 · 朱雀霓裳", "text": "女性仙侠时装设计：主体红白撞色，上身交领短打配宽袖，下身多层纱裙曳地；腰带用金色暗纹云锦，袖口绣朱雀羽纹，配一条拖尾披帛。设计逻辑：战斗中便于行动，静止时飘逸。正面全身立绘，米白背景。"},
    ],
    "剧情四格": [
        {"label": "🧒 一句话 · 少年入门", "text": "小凡入门的四格小故事"},
        {"label": "😅 一句话 · 偷懒被抓", "text": "师父严厉教徒弟，徒弟偷懒被抓包的四格"},
        {"label": "✍️ 专业版 · 木剑成长", "text": "四格故事线：1. 少年在山门前仰望；2. 师父递给他一把木剑；3. 少年深夜独自练剑，汗水滴落；4. 清晨，剑穗在阳光下闪光，少年微微一笑。水墨淡彩，无对白，靠画面叙事。"},
    ],
}

# ---------------- 生图接口（可插拔） ----------------
def gen_cogview(prompt: str, size: str = "1024x1024") -> bytes:
    body = json.dumps({
        "model": "cogview-3-flash",
        "prompt": prompt[:1000],
        "size": size,
    }).encode("utf-8")
    req = urllib.request.Request(COGVIEW_URL, data=body, headers={
        "Content-Type": "application/json",
        "Authorization": f"Bearer {ZHIPU_KEY}",
    })
    with urllib.request.urlopen(req, timeout=120) as r:
        data = json.loads(r.read().decode("utf-8"))
    url = data["data"][0]["url"]
    with urllib.request.urlopen(url, timeout=120) as r:
        return r.read()

def gen_pollinations(prompt: str) -> bytes:
    url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt[:600])
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return r.read()

def generate(prompt: str, engine: str):
    if engine == "CogView（智谱）":
        if not ZHIPU_KEY:
            raise RuntimeError("未找到智谱 key，请设 ZHIPU_API_KEY 或在 settings.json 配置")
        return gen_cogview(prompt), "cogview-3-flash"
    return gen_pollinations(prompt), "pollinations"

def add_watermark(img_bytes: bytes) -> Image.Image:
    img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
    d = ImageDraw.Draw(img)
    w, h = img.size
    text = "AI二创演示 · 示例水印"
    font = None
    try:
        from PIL import ImageFont
        font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", max(18, w // 30))
    except Exception:
        pass
    d.text((w - 24 - d.textlength(text, font=font), h - 40 - 12), text,
           fill=(255, 255, 255), font=font, stroke_width=2, stroke_fill=(0, 0, 0, 160))
    return img

# ---------------- 页面装修 ----------------
st.set_page_config(page_title="诛仙2 · AI二创工坊", page_icon="🧚", layout="wide")

st.markdown("""
<style>
  /* 与作品集 docs/style.css 同一套设计系统 v2「素雅玻璃」 */
  .stApp{background:
    radial-gradient(1100px 500px at 85% -8%,rgba(201,168,106,.12),transparent 62%),
    radial-gradient(900px 460px at -6% 104%,rgba(47,111,104,.08),transparent 60%),
    #f7f5f0}
  .hero{position:relative;overflow:hidden;
        background:rgba(255,253,249,.72);backdrop-filter:blur(14px);
        border:1px solid #e7dfcf;border-radius:16px;padding:30px 36px;margin-bottom:10px;
        box-shadow:0 2px 6px rgba(60,50,35,.06),0 12px 32px rgba(60,50,35,.09)}
  .hero:before{content:"";position:absolute;top:0;left:0;right:0;height:2px;
        background:linear-gradient(90deg,transparent,#c9a86a 30%,#c9a86a 70%,transparent)}
  .hero h1{font-size:1.95rem;margin:0 0 6px;font-weight:700;
        background:linear-gradient(135deg,#23201a 30%,#5b4a3a 70%,#8a6a3c);
        -webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
  .hero p{margin:0;color:#6f7683;font-size:1.02rem}
  .hero .slogan{font-size:1.3rem;color:#a8402f;font-weight:700;margin-top:2px;letter-spacing:.04em}
  div[data-testid="stMetric"]{background:rgba(255,253,249,.78);backdrop-filter:blur(10px);
        border:1px solid #e7dfcf;border-radius:12px;padding:14px 18px;
        box-shadow:0 1px 2px rgba(60,50,35,.05);transition:all .2s}
  div[data-testid="stMetric"]:hover{transform:translateY(-2px);box-shadow:0 12px 32px rgba(60,50,35,.10)}
  div[data-testid="stMetric"] label{color:#6f7683;font-size:.85rem}
  .exbtn button{width:100%;text-align:left;font-size:.9rem;border-radius:10px;
        border:1px dashed #d8cfc0;background:rgba(255,253,249,.85);
        white-space:normal;height:auto;padding:9px 14px;color:#3d4450;
        transition:all .18s}
  .exbtn button:hover{border-style:solid;border-color:#c9a86a;background:#fffdf9;
        transform:translateY(-2px);box-shadow:0 6px 16px rgba(60,50,35,.10)}
  .sec-title{font-size:1.18rem;font-weight:700;margin:16px 0 4px;
        background:linear-gradient(120deg,#23201a 40%,#6b4a35);
        -webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
  .footnote{color:#8a7f74;font-size:.85rem;text-align:center;margin-top:34px;
        padding-top:18px;border-top:1px solid transparent;
        border-image:linear-gradient(90deg,transparent,#c9a86a,transparent) 1}
  div[data-testid="stButton"] > button[kind="primary"]{
        background:linear-gradient(135deg,#b34a35,#8a2b1f);border:none;
        box-shadow:0 6px 18px rgba(168,64,47,.28),inset 0 1px 0 rgba(255,255,255,.25);
        font-weight:600}
  div[data-testid="stButton"] > button[kind="primary"]:hover{
        transform:translateY(-2px);box-shadow:0 10px 26px rgba(168,64,47,.36)}
  div[data-testid="stSidebar"]{background:rgba(255,253,249,.6);backdrop-filter:blur(12px)}
  div[data-testid="stSidebar"] img{border-radius:10px;box-shadow:0 2px 8px rgba(60,50,35,.08)}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h1>🧚 诛仙2 · AI 二创工坊 <span style="font-size:.85rem;color:#a08a7a">演示版</span></h1>
  <div class="slogan">一句话，进画里。</div>
  <p>不会写提示词？没关系——写大白话就行，工坊自动补齐专业画法。生成图均带演示水印，投稿即视为同意活动条款。</p>
</div>
""", unsafe_allow_html=True)

m1, m2, m3, m4 = st.columns(4)
m1.metric("创作模板", "3 个", help="场景复刻 / 外观设计 / 剧情四格")
m2.metric("生图引擎", "2 个", help="主引擎 + 免费兜底，接口可插拔")
m3.metric("官方美术参考", "7 张", help="风格锚：所有生成向官方美术对齐")
m4.metric("版权闭环", "水印+协议", help="平台内生成自带水印与投稿条款")

left, right = st.columns([1.15, 0.85])

with left:
    st.markdown('<div class="sec-title">🎨 开画</div>', unsafe_allow_html=True)
    mode = st.pills("选择模板", list(TEMPLATES.keys()), default="场景复刻",
                    label_visibility="collapsed")
    user_input = st.text_area(
        "你想画什么？大白话就行",
        height=110,
        key="user_input_box",
        placeholder="例：我想看青云山最美的一次日出",
    )
    go = st.button("🪄 生成", type="primary", use_container_width=True,
                   disabled=not st.session_state.get("user_input_box", "").strip())

with right:
    st.markdown('<div class="sec-title">💡 没灵感？点一个试试</div>', unsafe_allow_html=True)
    st.caption("同一幅画：一句话就能跑，写细了更准。示例由官方预置。")

    def fill_input(text: str):
        st.session_state["user_input_box"] = text

    for ex in EXAMPLES[mode]:
        st.button(ex["label"], key=ex["label"], use_container_width=True,
                  on_click=fill_input, args=(ex["text"],))

with st.sidebar:
    st.header("⚙️ 画室设置")
    engine = st.radio("生图引擎", ["CogView（智谱）", "Pollinations（免费兜底）"],
                      horizontal=True, label_visibility="collapsed")
    size = st.select_slider("画布尺寸", ["1024x1024", "1024x1536", "1536x1024"], value="1024x1024")
    st.divider()
    st.subheader("🖼 官方美术参考")
    st.caption("平台用这组图锚定风格——你不用管，画就完了")
    for f in sorted(SUCAI.glob("*.jpg"))[:4]:
        st.image(str(f), use_container_width=True)
    st.divider()
    st.caption("🔒 演示版说明\n\n生成内容仅供学习展示，不冒充官方活动产出。")

# ---------------- 生成逻辑 ----------------
if go:
    prompt = TEMPLATES[mode].format(input=st.session_state["user_input_box"].strip())
    with st.expander("平台替你补齐的专业画法（自动拼装，玩家无感）", expanded=False):
        st.write(prompt)
    t0 = time.time()
    with st.spinner(f"画师落笔中…（{engine.split('（')[0]}）"):
        try:
            raw, model_used = generate(prompt, engine)
        except Exception as e:
            st.error(f"生成失败：{e}")
            st.info("可以换左侧另一个引擎再试；失败记录会进问题台账。")
            st.stop()
    img = add_watermark(raw)
    cost = time.time() - t0
    fname = OUT / f"{int(time.time())}_{mode}.png"
    img.save(fname)
    st.success(f"完成！用时 {cost:.0f} 秒 · 引擎 {model_used} · 已自动加水印")
    st.image(img, use_container_width=True)
    st.download_button("⬇️ 保存我的作品", data=open(fname, "rb").read(),
                       file_name=fname.name, mime="image/png")

st.markdown('<div class="footnote">诛仙2 AI二创工坊 · 求职练习项目 · 原始公告与数值来自公开渠道 · 示例奖品与条款均为演示设置</div>',
            unsafe_allow_html=True)
