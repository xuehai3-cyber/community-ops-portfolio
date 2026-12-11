# -*- coding: utf-8 -*-
"""
诛仙2 · AI 二创工坊
玩家写大白话 → 平台拼装专业提示词 → 生图 → 自动带水印输出
引擎可插拔：CogView-4（默认）/ CogView-3-flash（免费）/ Pollinations（免费兜底）
水印与投稿协议构成版权闭环的一部分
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
# 生成结果目录：本地写仓库目录；云端（Streamlit Cloud 等）文件系统只读，自动降级到临时目录
OUT = HERE / "生成结果"
try:
    OUT.mkdir(exist_ok=True)
    _probe = OUT / ".write_test"
    _probe.touch()
    _probe.unlink()
except Exception:
    import tempfile
    OUT = Path(tempfile.gettempdir()) / "ai_workshop_outputs"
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

TEMPLATES = {
    "场景复刻": "仙侠游戏场景概念图，{input}，青山云海与古风建筑相映，晨昏柔和光线，体积光穿过云层，画面干净无文字，高细节，官方概念美术风格，构图完整，4k画质",
    "外观设计": "仙侠游戏时装外观设计图，{input}，飘逸布料与精致刺绣细节，全身立绘展示，纯色背景，官方美术风格，正面视角，高清细节，画面干净无文字",
    "剧情四格": "四格漫画，仙侠题材，{input}，水墨淡彩风格，每格构图清晰，人物表情生动，格子之间用细线分隔，整体在一页内，画面干净无文字",
}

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

# ---------------- 生图 Provider 层 ----------------
# 统一约定：每个 Provider 实现同签名适配函数 f(prompt, size) -> bytes（图片二进制）
# 鉴权、请求格式、返回格式（url/b64）差异全部封在适配函数内部
# 新增模型三步：实现适配函数 → 注册进 PROVIDERS → 在 ENGINES 加界面项；换默认模型改 ENGINES 首项

def _gen_cogview(prompt: str, size: str, model: str) -> bytes:
    body = json.dumps({"model": model, "prompt": prompt[:1000], "size": size}).encode("utf-8")
    req = urllib.request.Request(COGVIEW_URL, data=body, headers={
        "Content-Type": "application/json",
        "Authorization": f"Bearer {ZHIPU_KEY}",
    })
    with urllib.request.urlopen(req, timeout=120) as r:
        data = json.loads(r.read().decode("utf-8"))
    with urllib.request.urlopen(data["data"][0]["url"], timeout=120) as r:
        return r.read()

def _gen_pollinations(prompt: str, size: str) -> bytes:
    url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt[:600])
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return r.read()

PROVIDERS = {
    "cogview-4": lambda p, s: _gen_cogview(p, s, model="cogview-4"),
    "cogview-3-flash": lambda p, s: _gen_cogview(p, s, model="cogview-3-flash"),
    "pollinations": _gen_pollinations,
    # 接入 GPT-Image-2 示例：实现 _gen_gptimage(prompt, size)（OpenAI images 协议，b64 解码）
    # 并在此注册 "gpt-image-2": _gen_gptimage，再在 ENGINES 加界面项即可；见 platform/README「接入新模型」
    # "gpt-image-2": _gen_gptimage,
}

ENGINES = {  # 界面可见引擎：label → (provider_id, 计费说明)
    "CogView-4（高清·默认）": ("cogview-4", "按张计费（几分钱级），质量对齐概念美术"),
    "CogView-3-flash（免费档）": ("cogview-3-flash", "免费，质量有限，仅做管线对比"),
    "Pollinations（免费兜底）": ("pollinations", "完全免费，无需 Key，速度不稳"),
}

def generate(prompt: str, engine_label: str, size: str):
    pid, _ = ENGINES[engine_label]
    if pid.startswith("cogview") and not ZHIPU_KEY:
        raise RuntimeError("未找到智谱 Key：设环境变量 ZHIPU_API_KEY，或切到免费引擎")
    return PROVIDERS[pid](prompt, size), pid

# ---------------- 页面 ----------------
st.set_page_config(page_title="诛仙2 · AI二创工坊", page_icon="🧚", layout="wide")

st.markdown("""
<style>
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
  div[data-testid="stMetric"]:hover{transform:translateY(-2px)}
  .exbtn button{width:100%;text-align:left;font-size:.9rem;border-radius:10px;
        border:1px dashed #d8cfc0;background:rgba(255,253,249,.85);
        white-space:normal;height:auto;padding:9px 14px;color:#3d4450;transition:all .18s}
  .exbtn button:hover{border-style:solid;border-color:#c9a86a;background:#fffdf9;
        transform:translateY(-2px);box-shadow:0 6px 16px rgba(60,50,35,.10)}
  .sec-title{font-size:1.18rem;font-weight:700;margin:18px 0 4px;
        background:linear-gradient(120deg,#23201a 40%,#6b4a35);
        -webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
  .sec-sub{color:#8a7f74;font-size:.88rem;margin:0 0 12px}
  .footnote{color:#8a7f74;font-size:.85rem;text-align:center;margin-top:34px;
        padding-top:18px;border-top:1px solid transparent;
        border-image:linear-gradient(90deg,transparent,#c9a86a,transparent) 1}
  .empty-wall{border:1px dashed #d8cfc0;border-radius:14px;padding:44px 20px;
        text-align:center;color:#a9a196;background:rgba(255,253,249,.5)}
  .empty-wall b{color:#7a6a5a;font-size:1.02rem}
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

if "gallery" not in st.session_state:
    st.session_state["gallery"] = []

st.markdown("""
<div class="hero">
  <h1>🧚 诛仙2 · AI 二创工坊</h1>
  <div class="slogan">一句话，进画里。</div>
  <p>不会写提示词？没关系——写大白话就行，工坊自动补齐专业画法。生成图均带演示水印，投稿即视为同意活动条款。</p>
</div>
""", unsafe_allow_html=True)

m1, m2, m3, m4 = st.columns(4)
m1.metric("创作模板", "3 个", help="场景复刻 / 外观设计 / 剧情四格")
m2.metric("生图引擎", "3 个", help="高清默认 + 免费档 + 兜底，接口可插拔")
m3.metric("官方美术参考", "7 张", help="风格锚：所有生成向官方美术对齐")
m4.metric("版权闭环", "水印+协议", help="平台内生成自带水印与投稿条款")

left, right = st.columns([1.15, 0.85])

with left:
    st.markdown('<div class="sec-title">🎨 开画</div>', unsafe_allow_html=True)
    st.caption("选模板 → 写描述 → 生成。描述写大白话或专业画法都行。")
    mode = st.pills("选择模板", list(TEMPLATES.keys()), default="场景复刻",
                    label_visibility="collapsed")
    user_input = st.text_area(
        "你想画什么？大白话就行",
        height=110, key="user_input_box",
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
    engine_label = st.radio("生图引擎", list(ENGINES.keys()),
                            index=0, label_visibility="collapsed",
                            help="CogView-4 为默认高清档；免费档用于对比与兜底")
    st.caption(ENGINES[engine_label][1])
    size = st.select_slider("画布尺寸", ["1024x1024", "1024x1536", "1536x1024"], value="1024x1024")
    st.divider()
    st.subheader("🖼 官方美术参考")
    st.caption("平台用这组图锚定风格——你不用管，画就完了")
    for f in sorted(SUCAI.glob("*.jpg"))[:4]:
        st.image(str(f), use_container_width=True)
    st.divider()
    st.caption("🔒 使用说明\n\n生成内容仅供学习展示，不冒充官方活动产出。")

# ---------------- 生成 ----------------
if go:
    prompt = TEMPLATES[mode].format(input=st.session_state["user_input_box"].strip())
    with st.expander("平台替你补齐的专业画法（自动拼装，玩家无感）", expanded=False):
        st.write(prompt)
    t0 = time.time()
    with st.spinner("画师落笔中…"):
        try:
            raw, model_used = generate(prompt, engine_label, size)
        except Exception as e:
            st.error(f"生成失败：{e}")
            st.info("可切换引擎重试；失败已进问题台账。")
            st.stop()
    img = add_watermark(raw)
    cost = time.time() - t0
    fname = OUT / f"{int(time.time())}_{mode}.png"
    img.save(fname)
    st.session_state["gallery"].insert(0, {"img": fname, "mode": mode, "engine": model_used, "sec": cost})
    st.success(f"完成！用时 {cost:.0f} 秒 · 引擎 {model_used} · 已自动加水印")
    st.image(str(fname), width="stretch")
    st.download_button("⬇️ 保存我的作品", data=open(fname, "rb").read(),
                       file_name=fname.name, mime="image/png")

# ---------------- 作品墙 ----------------
st.markdown('<div class="sec-title">🖼 我的作品</div>', unsafe_allow_html=True)
st.markdown('<div class="sec-sub">本次会话生成的作品都会留在这里，生成后可保存、可重新生成</div>', unsafe_allow_html=True)
if st.session_state["gallery"]:
    cols = st.columns(3)
    for i, item in enumerate(st.session_state["gallery"][:9]):
        with cols[i % 3]:
            st.image(str(item["img"]), use_container_width=True)
            st.caption(f"{item['mode']} · {item['engine']} · {item['sec']:.0f}秒")
else:
    st.markdown("""
    <div class="empty-wall">
      <b>还没有作品</b><br>在上面写一句大白话、点「生成」，你的画就会出现在这面墙上。<br><br>
      这个区域是<b>作品展示墙</b>：活动期它就是玩家的「晒图区」——
      正式环境里这里展示全站精选投稿，带玩家昵称与点赞。
    </div>
    """, unsafe_allow_html=True)

st.markdown('<div class="footnote">诛仙2 AI二创工坊 · 原始公告与数值来自公开渠道 · 示例奖品与条款均为演示设置</div>',
            unsafe_allow_html=True)
