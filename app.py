"""
电商智能商品描述生成助手

功能：输入商品信息 → LLM生成标题/详情/卖点/关键词 → 展示 & 下载
支持单商品和批量Excel两种模式。
使用通义千问API（OpenAI兼容模式），通过LangChain的ChatOpenAI调用。
"""
import os
import time
from io import BytesIO

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

load_dotenv()

# ── 页面配置 ──────────────────────────────────────────────
st.set_page_config(page_title="商品描述生成器", page_icon="🛒", layout="wide")
st.title("电商智能商品描述生成助手")

# ── 常量 ──────────────────────────────────────────────────
PLATFORMS = ["Amazon", "淘宝", "Shopify"]
LANGUAGES = ["中文", "英文"]
STYLES = ["专业", "活泼", "促销"]
MAX_HISTORY = 10
MAX_BATCH_ROWS = 50

SYSTEM_PROMPT = """你是一个专业的跨境电商文案撰写专家。根据用户提供的商品信息和目标平台，生成高质量的商品描述。

请严格按以下JSON格式返回（不要包含markdown代码块标记）：
{
    "title": "SEO优化的商品标题，不超过80字符",
    "description": "5段商品详情描述，每段2-3句话，用\\n\\n分隔",
    "selling_points": ["带emoji的卖点1", "带emoji的卖点2", ...共5-8条],
    "keywords": ["关键词1", "关键词2", ...共10个]
}

文案要求：
- 语言风格符合用户的风格设定
- title必须包含核心关键词，适合目标平台SEO规则
- description段落清晰，突出产品价值而非罗列参数
- selling_points每条以emoji开头，简洁有力
- keywords为逗号分隔的高转化搜索词"""


def build_llm():
    """从环境变量构建LLM实例。

    优先使用 DASHSCOPE_API_KEY（通义千问），
    若不存在则回退到 OPENAI_API_KEY（通用OpenAI兼容接口）。
    """
    dashscope_key = os.getenv("DASHSCOPE_API_KEY")
    if dashscope_key:
        return ChatOpenAI(
            model="qwen-plus",
            openai_api_key=dashscope_key,
            openai_api_base="https://dashscope.aliyuncs.com/compatible-mode/v1",
            temperature=0.8,
            max_tokens=2048,
        )

    # 通用 OpenAI 兼容回退
    return ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-3.5-turbo"),
        openai_api_key=os.getenv("OPENAI_API_KEY", "sk-placeholder"),
        openai_api_base=os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1"),
        temperature=0.8,
        max_tokens=2048,
    )


def build_user_prompt(name, selling_points, platform, language, style):
    """构建发给LLM的用户提示词。"""
    return f"""请为以下商品生成描述：

商品名称：{name}
核心卖点：{selling_points}
目标平台：{platform}
输出语言：{language}
文案风格：{style}"""


def parse_llm_output(raw: str) -> dict:
    """将LLM返回的字符串解析为dict。

    LLM可能返回带```json标记的内容，这里做清理后再解析。
    """
    import json

    text = raw.strip()
    if text.startswith("```"):
        # 去掉 ```json 和结尾的 ```
        lines = text.split("\n")
        text = "\n".join(lines[1:]) if len(lines) > 1 else text
        if text.endswith("```"):
            text = text[:-3]
    return json.loads(text)


def generate_single(name, selling_points, platform, language, style):
    """单次生成，返回解析后的dict。失败抛异常由上层处理。"""
    llm = build_llm()
    user_prompt = build_user_prompt(name, selling_points, platform, language, style)
    response = llm.invoke([SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=user_prompt)])
    return parse_llm_output(response.content)


def render_result_card(result: dict):
    """在页面上以结构化卡片展示生成结果。"""
    st.subheader(f"📌 {result['title']}")

    st.markdown("### 商品详情描述")
    for i, para in enumerate(result["description"].split("\n\n"), 1):
        st.markdown(f"**段落{i}**：{para.strip()}")

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("### 卖点列表")
        for sp in result["selling_points"]:
            st.markdown(f"- {sp}")
    with col2:
        st.markdown("### 关键词标签")
        kwds = result["keywords"]
        tags_html = " ".join(
            f'<span style="background:#f0f2f6;padding:4px 10px;margin:4px;'
            f'border-radius:12px;display:inline-block;font-size:14px;">{k}</span>'
            for k in kwds
        )
        st.markdown(tags_html, unsafe_allow_html=True)


# ── 侧边栏：模式切换 ──────────────────────────────────────
mode = st.sidebar.radio("选择模式", ["单商品生成", "批量生成（Excel）", "历史记录"])

# ── 初始化 session_state ──────────────────────────────────
if "history" not in st.session_state:
    st.session_state.history = []  # 每条: {input_meta, result, timestamp}

# ── 模式1：单商品生成 ────────────────────────────────────
if mode == "单商品生成":
    st.header("填写商品信息")

    with st.form("single_form"):
        product_name = st.text_input("商品名称", placeholder="例如：无线蓝牙降噪耳机")
        selling_points = st.text_area(
            "核心卖点（每行一个）",
            placeholder="主动降噪，40dB深度\n蓝牙5.3，超低延迟\n40小时超长续航",
            height=120,
        )
        col_a, col_b, col_c = st.columns(3)
        with col_a:
            platform = st.selectbox("目标平台", PLATFORMS)
        with col_b:
            language = st.selectbox("语言", LANGUAGES)
        with col_c:
            style = st.selectbox("风格", STYLES)

        submitted = st.form_submit_button("生成描述", type="primary")

    if submitted:
        if not product_name.strip():
            st.error("请输入商品名称")
        elif not selling_points.strip():
            st.error("请输入至少一个核心卖点")
        else:
            with st.spinner("AI正在为您撰写文案..."):
                try:
                    start = time.time()
                    result = generate_single(
                        product_name.strip(),
                        selling_points.strip(),
                        platform, language, style,
                    )
                    elapsed = time.time() - start

                    st.success(f"生成完成，耗时 {elapsed:.1f}s")
                    render_result_card(result)

                    # 保存到历史（最近10条）
                    st.session_state.history.insert(0, {
                        "name": product_name.strip(),
                        "selling_points": selling_points.strip(),
                        "platform": platform,
                        "language": language,
                        "style": style,
                        "result": result,
                        "timestamp": time.strftime("%H:%M:%S"),
                    })
                    st.session_state.history = st.session_state.history[:MAX_HISTORY]

                except Exception as e:
                    st.error(f"生成失败：{e}\n\n请检查API Key配置是否正确，或稍后重试。")

# ── 模式2：批量生成 ──────────────────────────────────────
elif mode == "批量生成（Excel）":
    st.header("上传Excel批量生成")
    st.markdown(
        "**Excel格式要求**：第一列为`商品名称`，后续列为`卖点1`、`卖点2`..."
    )

    uploaded_file = st.file_uploader("选择Excel文件（.xlsx）", type=["xlsx"])

    if uploaded_file:
        # 读取Excel，列出预览
        df = pd.read_excel(uploaded_file)
        if len(df) > MAX_BATCH_ROWS:
            st.error(f"单次最多处理{MAX_BATCH_ROWS}行，当前文件有{len(df)}行。请拆分后重试。")
        else:
            st.markdown(f"**已读取 {len(df)} 条商品数据**")
            st.dataframe(df.head(10), use_container_width=True)

            col_b1, col_b2, col_b3 = st.columns(3)
            with col_b1:
                batch_platform = st.selectbox("目标平台", PLATFORMS, key="bp")
            with col_b2:
                batch_language = st.selectbox("语言", LANGUAGES, key="bl")
            with col_b3:
                batch_style = st.selectbox("风格", STYLES, key="bs")

            if st.button("开始批量生成", type="primary"):
                results = []
                progress = st.progress(0)
                status_text = st.empty()

                for idx, row in df.iterrows():
                    name = str(row.iloc[0])
                    # 拼合所有卖点列（跳过空列）
                    pts = [str(v) for v in row.iloc[1:] if pd.notna(v) and str(v).strip()]
                    points_str = "\n".join(pts) if pts else name

                    status_text.text(f"正在生成 {idx + 1}/{len(df)}：{name}")
                    try:
                        res = generate_single(name, points_str, batch_platform, batch_language, batch_style)
                    except Exception:
                        res = {
                            "title": "生成失败",
                            "description": "API调用出错，请重试",
                            "selling_points": ["-"],
                            "keywords": ["-"],
                        }

                    results.append({
                        "商品名称": name,
                        **{f"卖点{i+1}": p for i, p in enumerate(pts)},
                        "生成标题": res["title"],
                        "生成详情": res["description"].replace("\n\n", " | "),
                        "生成卖点": "；".join(res["selling_points"]),
                        "生成关键词": "，".join(res["keywords"]),
                    })
                    progress.progress((idx + 1) / len(df))

                out_df = pd.DataFrame(results)
                # 生成可下载的Excel
                buffer = BytesIO()
                with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
                    out_df.to_excel(writer, index=False, sheet_name="生成结果")
                buffer.seek(0)

                progress.empty()
                status_text.empty()
                st.success(f"批量生成完成！共处理 {len(df)} 条")
                st.dataframe(out_df, use_container_width=True)

                st.download_button(
                    label="下载生成结果（Excel）",
                    data=buffer,
                    file_name="商品描述生成结果.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )

# ── 模式3：历史记录 ──────────────────────────────────────
elif mode == "历史记录":
    st.header("最近生成记录")

    if not st.session_state.history:
        st.info("暂无记录。请先使用「单商品生成」模式生成几条内容。")
    else:
        for i, record in enumerate(st.session_state.history):
            with st.expander(
                f"{record['timestamp']} — {record['name']} ({record['platform']}/{record['language']}/{record['style']})"
            ):
                col_h, col_btn = st.columns([5, 1])
                with col_h:
                    render_result_card(record["result"])
                with col_btn:
                    if st.button("重新生成", key=f"retry_{i}"):
                        with st.spinner("正在重新生成..."):
                            try:
                                new_result = generate_single(
                                    record["name"],
                                    record["selling_points"],
                                    record["platform"],
                                    record["language"],
                                    record["style"],
                                )
                                st.session_state.history[i]["result"] = new_result
                                st.session_state.history[i]["timestamp"] = time.strftime("%H:%M:%S")
                                st.rerun()
                            except Exception as e:
                                st.error(f"重新生成失败：{e}")
