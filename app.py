"""面试复盘镜 · AI 帮你复盘失败的面试回答
赛道一（AI+求职）参赛作品 · 基于 Streamlit
"""
import os

import streamlit as st
import plotly.graph_objects as go

import core
import store

st.set_page_config(
    page_title="面试复盘镜",
    page_icon="🪞",
    layout="centered",  # 居中版心，排版更聚拢
    initial_sidebar_state="collapsed",
)

# ====================== 全局样式 ======================
st.markdown(
    """
    <style>
      /* 动态渐变背景：彩色且缓慢流动 */
      .stApp {
        background: linear-gradient(-45deg,#e0e7ff,#ede9fe,#fae8ff,#e0f2fe,#dbeafe);
        background-size: 400% 400%;
        animation: bgShift 20s ease infinite;
      }
      @keyframes bgShift {
        0%   { background-position: 0% 50%; }
        50%  { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
      }

      /* 内容入场动画 */
      .block-container {
        max-width: 820px; padding-top: 2.4rem; padding-bottom: 4rem;
        animation: fadeInUp .6s ease both;
      }
      @keyframes fadeInUp {
        from { opacity: 0; transform: translateY(14px); }
        to   { opacity: 1; transform: none; }
      }

      /* 没有侧边栏内容时，隐藏左上角折叠按钮，界面更干净 */
      [data-testid="stSidebarCollapsedControl"] { display: none; }

      /* 卡片半透明 + 毛玻璃，让动态背景透出来 */
      [data-testid="stVerticalBlockBorderWrapper"] {
        background: rgba(255,255,255,0.72) !important;
        backdrop-filter: blur(6px);
        border-radius: 16px !important;
      }

      /* Hero */
      .hero { text-align: center; margin-bottom: 6px; }
      .hero-title {
        font-size: 46px; font-weight: 800; letter-spacing: -1px; margin: 0;
        background: linear-gradient(90deg,#6366f1,#a855f7,#ec4899,#a855f7,#6366f1);
        background-size: 200% auto;
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        background-clip: text;
        animation: textShine 6s linear infinite;
      }
      @keyframes textShine { to { background-position: 200% center; } }
      .hero-sub { color:#475569; font-size:16px; margin: 10px 0 0; line-height:1.7; }
      .hero-badges { margin-top: 16px; }
      .badge {
        display:inline-block; padding:5px 14px; border-radius:999px; font-size:13px;
        font-weight:600; margin:0 4px; background:#eef2ff; color:#4f46e5;
      }
      .badge.pink { background:#fdf2f8; color:#db2777; }
      .badge.green{ background:#ecfdf5; color:#059669; }

      /* 主按钮 */
      div.stButton > button[kind="primary"] {
        background: linear-gradient(90deg,#6366f1,#8b5cf6);
        border: none; border-radius: 12px; font-weight: 700; font-size:16px;
        padding: 0.7rem 0; box-shadow: 0 8px 20px rgba(99,102,241,.35);
        transition: transform .08s ease, box-shadow .2s ease;
      }
      div.stButton > button[kind="primary"]:hover {
        transform: translateY(-1px); box-shadow: 0 10px 26px rgba(99,102,241,.45);
      }
      div.stButton > button[kind="secondary"] { border-radius: 12px; font-weight:600; }

      .stTextInput input, .stTextArea textarea { border-radius: 10px !important; }
      .section-h { font-size:19px; font-weight:700; margin: 4px 0 12px; }
      button[data-baseweb="tab"] { font-size: 16px; font-weight:600; }

      /* 评分大数字 */
      .score-num { font-size:80px; font-weight:800; line-height:1; }
      .score-cap { color:#94a3b8; font-weight:600; letter-spacing:3px; font-size:13px; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ====================== Hero ======================
st.markdown(
    """
    <div class="hero">
      <h1 class="hero-title">🪞 面试复盘镜</h1>
      <p class="hero-sub">第一次找工作，面试完只觉得「答砸了」，却说不清错在哪？<br>
      把题目和你的回答喂进来，AI 像一位毒舌面试官，帮你复盘那场已经结束的面试。</p>
      <div class="hero-badges">
        <span class="badge">赛道一 · AI+求职</span>
        <span class="badge pink">专为应届生 · 校招新人</span>
        <span class="badge green">复盘 + 高分重写 + 压力追问</span>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)
st.write("")

# ====================== 模型配置（静默，不在页面展示） ======================
# 默认用第一个 provider（OpenRouter·DeepSeek V3），key 从 secrets / 环境变量自动读取。
_preset = next(iter(core.PROVIDERS.values()))
base_url = _preset["base_url"]
model = _preset["model"]
try:
    api_key = st.secrets.get("API_KEY", "")
except Exception:
    api_key = ""
if not api_key:
    api_key = os.environ.get(_preset.get("env", ""), "")

# 仅当自动没读到 key 时，才在页面上露出一个最小输入框兜底
if not api_key:
    with st.expander("🔑 还没配置 API Key（点此填入）", expanded=True):
        api_key = st.text_input("API Key", type="password",
                                help=f"去 {_preset['apply']} 申请，或设置环境变量 {_preset.get('env','')}")


def get_client_or_warn():
    if not api_key:
        st.warning("请先填入 API Key（或设置环境变量后刷新）")
        st.stop()
    return core.get_client(api_key, base_url)


# ====================== 主体：两个模式 ======================
tab_review, tab_followup, tab_archive = st.tabs(["📋 复盘分析", "🔥 压力追问", "📈 成长档案"])

# ======== 模式一：复盘分析 ========
with tab_review:
    with st.container(border=True):
        st.markdown("<div class='section-h'>📝 把那场面试还原出来</div>", unsafe_allow_html=True)
        position = st.text_input("🎯 目标岗位（选填，越具体越准）",
                                 placeholder="如：字节跳动 后端开发实习")
        question = st.text_area("❓ 面试官问了你什么", height=80,
                                placeholder="如：你最大的缺点是什么？")
        answer = st.text_area("🗣️ 你当时是怎么答的（如实写，才有复盘价值）", height=150,
                              placeholder="把你当时的真实回答尽量还原出来……")
        go_review = st.button("🪞 开始复盘", type="primary", use_container_width=True)

    if go_review:
        if not question.strip() or not answer.strip():
            st.error("问题和你的回答都要填哦～")
        else:
            client = get_client_or_warn()
            with st.spinner("面试官正在皱着眉头复盘你的回答……"):
                try:
                    result = core.analyze_answer(client, model, question, answer, position)
                except Exception as e:
                    st.error(f"调用失败：{e}")
                    st.stop()
            st.session_state["review_result"] = result
            # 存进成长档案
            store.add_record(position, question,
                             result.get("overall", 0), result.get("scores", {}),
                             result.get("verdict", ""))

    # 展示结果（放在按钮逻辑外，刷新也不丢）
    result = st.session_state.get("review_result")
    if result:
        st.write("")
        overall = int(result.get("overall", 0))
        color = "#22c55e" if overall >= 80 else "#f59e0b" if overall >= 60 else "#ef4444"

        # 评分 + 雷达图 并排
        with st.container(border=True):
            sc1, sc2 = st.columns([1, 1], gap="medium")
            with sc1:
                st.markdown(
                    f"<div style='text-align:center;padding-top:18px'>"
                    f"<div class='score-num' style='color:{color}'>{overall}"
                    f"<span style='font-size:26px;color:#cbd5e1'> /100</span></div>"
                    f"<div class='score-cap'>综合得分</div></div>",
                    unsafe_allow_html=True,
                )
                st.info(f"💬 {result.get('verdict', '')}")
            with sc2:
                scores = result.get("scores", {})
                if scores:
                    cats = list(scores.keys())
                    vals = [int(v) for v in scores.values()]
                    rgb = tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))  # hex -> rgb
                    fillc = f"rgba({rgb[0]},{rgb[1]},{rgb[2]},0.22)"
                    fig = go.Figure(go.Scatterpolar(
                        r=vals + [vals[0]], theta=cats + [cats[0]],
                        mode="lines+markers+text",
                        fill="toself", fillcolor=fillc,
                        line=dict(color=color, width=2.5),
                        marker=dict(size=9, color=color,
                                    line=dict(color="white", width=1.5)),
                        text=[str(v) for v in vals] + [""],
                        texttemplate="%{text}",
                        textposition="top center",
                        textfont=dict(size=13, color=color, family="Arial Black"),
                        hovertemplate="%{theta}：%{r} 分<extra></extra>",
                    ))
                    fig.update_layout(
                        polar=dict(
                            radialaxis=dict(visible=True, range=[0, 100],
                                            showticklabels=False,  # 顶点已标真实分数，刻度数字去掉更清爽
                                            gridcolor="#eef0f5", griddash="dot",
                                            showline=False),
                            angularaxis=dict(tickfont=dict(size=13, color="#475569"),
                                             gridcolor="#eef0f5", linecolor="#e5e7eb",
                                             rotation=90, direction="clockwise"),
                            bgcolor="rgba(0,0,0,0)", gridshape="circular",
                        ),
                        showlegend=False, height=300,
                        margin=dict(l=60, r=60, t=40, b=40),
                        paper_bgcolor="rgba(0,0,0,0)",
                    )
                    st.plotly_chart(fig, use_container_width=True)

        # 致命伤
        with st.container(border=True):
            st.markdown("<div class='section-h'>🔴 致命伤</div>", unsafe_allow_html=True)
            for f in result.get("fatal_flaws", []):
                st.markdown(f"**❌ {f.get('flaw','')}**")
                st.caption(f"　↳ {f.get('why','')}")

        # 面试官内心 OS
        inner = result.get("interviewer_inner_voice", "")
        if inner:
            st.markdown("<div class='section-h'>🧠 面试官的内心 OS</div>", unsafe_allow_html=True)
            st.markdown(
                f"<div style='background:#fff7ed;border-left:4px solid #f59e0b;"
                f"padding:14px 18px;border-radius:10px;color:#7c2d12;font-style:italic'>"
                f"「{inner}」</div>",
                unsafe_allow_html=True,
            )
            st.write("")

        # 高分重写
        rewrite = result.get("rewrite", "")
        if rewrite:
            st.markdown("<div class='section-h'>✨ 如果重来一次（高分参考答案）</div>", unsafe_allow_html=True)
            st.success(rewrite)

        # 要点
        takeaways = result.get("takeaways", [])
        if takeaways:
            with st.container(border=True):
                st.markdown("<div class='section-h'>📌 下次记住</div>", unsafe_allow_html=True)
                for t in takeaways:
                    st.markdown(f"- ✅ {t}")

# ======== 模式二：压力追问 ========
with tab_followup:
    with st.container(border=True):
        st.markdown("<div class='section-h'>🔥 进入压力面</div>", unsafe_allow_html=True)
        st.caption("AI 面试官会顺着你回答里的破绽，一层层追问。看看你扛不扛得住压力面。")
        f_pos = st.text_input("🎯 目标岗位", key="f_pos", placeholder="如：产品经理")
        f_q = st.text_input("❓ 原始问题", key="f_q", placeholder="如：介绍一个你做过的项目")
        f_a = st.text_area("🗣️ 你的初始回答", key="f_a", height=120)

        cc1, cc2 = st.columns([2, 1])
        start = cc1.button("🔥 开始压力面试", type="primary", use_container_width=True)
        reset = cc2.button("🔄 重新开始", use_container_width=True)

    if reset:
        st.session_state.pop("fu_history", None)
        st.session_state.pop("fu_ctx", None)
        st.rerun()

    if start:
        if not f_q.strip() or not f_a.strip():
            st.error("原始问题和初始回答都要填～")
        else:
            client = get_client_or_warn()
            st.session_state["fu_history"] = []
            st.session_state["fu_ctx"] = (f_q, f_a, f_pos)
            with st.spinner("面试官正在准备第一个刁钻问题……"):
                msgs = core.followup_messages(f_q, f_a, f_pos, [])
                reply = core.chat_once(client, model, msgs)
            st.session_state["fu_history"].append({"role": "assistant", "content": reply})
            st.rerun()

    # 展示对话（必须同时有对话历史和上下文，状态才完整）
    history = st.session_state.get("fu_history")
    if history is not None and "fu_ctx" in st.session_state:
        for m in history:
            with st.chat_message("user" if m["role"] == "user" else "assistant",
                                 avatar="🧑" if m["role"] == "user" else "🧐"):
                st.write(m["content"])

        user_reply = st.chat_input("回答面试官的追问……")
        if user_reply:
            client = get_client_or_warn()
            history.append({"role": "user", "content": user_reply})
            f_q, f_a, f_pos = st.session_state["fu_ctx"]
            with st.spinner("面试官在思考下一个追问……"):
                msgs = core.followup_messages(f_q, f_a, f_pos, history)
                reply = core.chat_once(client, model, msgs)
            history.append({"role": "assistant", "content": reply})
            st.rerun()

# ======== 成长档案 ========
with tab_archive:
    history = store.load_history()
    if not history:
        st.info("还没有复盘记录。去「📋 复盘分析」做一次复盘，这里就会自动记录你的成长轨迹。")
    else:
        s = store.summarize(history)

        # 概览指标
        with st.container(border=True):
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("复盘次数", s["count"])
            m2.metric("平均得分", s["avg_overall"])
            m3.metric("最弱维度", s["weakest"], help="历次复盘中平均分最低的能力项，优先补它")
            m4.metric("最近 vs 首次", f"{s['delta']:+d}",
                      delta=s["delta"] if s["count"] >= 2 else None)

        # 综合分趋势
        with st.container(border=True):
            st.markdown("<div class='section-h'>📈 综合得分趋势</div>", unsafe_allow_html=True)
            xs = list(range(1, len(history) + 1))
            overalls = [h["overall"] for h in history]
            times = [h["time"] for h in history]
            fig = go.Figure(go.Scatter(
                x=xs, y=overalls, mode="lines+markers",
                line=dict(color="#6366f1", width=3, shape="spline"),
                marker=dict(size=9, color="#8b5cf6", line=dict(color="white", width=1.5)),
                fill="tozeroy", fillcolor="rgba(139,92,246,0.10)",
                text=times, hovertemplate="第%{x}次（%{text}）：%{y} 分<extra></extra>",
            ))
            fig.update_layout(
                height=280, margin=dict(l=30, r=20, t=10, b=30),
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                xaxis=dict(title="第几次复盘", dtick=1, gridcolor="#eef0f5"),
                yaxis=dict(range=[0, 100], gridcolor="#eef0f5"),
            )
            st.plotly_chart(fig, use_container_width=True)

        # 四维能力随时间
        with st.container(border=True):
            st.markdown("<div class='section-h'>🧭 四维能力变化</div>", unsafe_allow_html=True)
            palette = ["#6366f1", "#ec4899", "#f59e0b", "#22c55e"]
            fig2 = go.Figure()
            for dim, c in zip(store.DIMENSIONS, palette):
                fig2.add_trace(go.Scatter(
                    x=xs, y=[h["scores"].get(dim, 0) for h in history],
                    mode="lines+markers", name=dim,
                    line=dict(color=c, width=2, shape="spline"),
                    marker=dict(size=6),
                ))
            fig2.update_layout(
                height=300, margin=dict(l=30, r=20, t=10, b=30),
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                xaxis=dict(title="第几次复盘", dtick=1, gridcolor="#eef0f5"),
                yaxis=dict(range=[0, 100], gridcolor="#eef0f5"),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
            )
            st.plotly_chart(fig2, use_container_width=True)

        # 历史明细
        with st.expander(f"📜 历史明细（{s['count']} 条）"):
            for h in reversed(history):  # 最新在上
                st.markdown(f"**{h['overall']} 分** · {h['position']} · `{h['time']}`")
                st.caption(f"Q：{h['question']}　|　{h['verdict']}")

        if st.button("🗑️ 清空成长档案"):
            store.clear_history()
            st.rerun()
