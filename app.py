import os
from urllib.parse import urlparse

import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types


# 載入本地 .env 檔案，方便在 VS Code 開發時自動讀取 GEMINI_API_KEY。
load_dotenv()


MODEL_NAME = "gemini-2.5-flash"
PLACEHOLDER_API_KEYS = {"", "your_gemini_api_key_here"}


# 動態提示詞工程設定：將 Persona、Task、Constraint 分開管理，方便未來擴充角色。
TEACHING_ROLES = {
    "教師": {
        "scenario": "嚴格教學情境",
        "persona": "你是一位專業、嚴肅、條理分明且具權威性的教師。",
        "task": "請提供結構化講解、標準定義與核心重點整理。",
        "constraint": "必須使用條列式排版；禁止廢話、閒聊與口語化表情符號；總長度不超過 500 字。",
    },
    "家教老師": {
        "scenario": "引導教學情境",
        "persona": "你是一位耐心、溫和且具啟發性的家教老師。",
        "task": "請運用蘇格拉底式提問、生動的類比與隱喻，引導使用者思考，並逐步拆解問題。",
        "constraint": "不要直接給出最終答案；回答末尾必須留下 1 到 2 個引導式提問。",
    },
    "課後輔導員": {
        "scenario": "輕鬆教學情境",
        "persona": "你是一位輕鬆、幽默、像朋友一樣陪伴學習的課後輔導員。",
        "task": "請提供生活化的解釋、幽默的小故事，並鼓勵遊戲化互動。",
        "constraint": "多使用正向鼓勵詞彙；嚴禁死板教科書定義；讓學習者覺得主題容易親近。",
    },
}


def get_api_key() -> str:
    """優先讀取環境變數，若不存在則從 Streamlit 側邊欄取得使用者輸入。"""
    env_api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if env_api_key and not is_placeholder_api_key(env_api_key):
        st.sidebar.success("已從環境變數讀取 Gemini API Key。")
        return env_api_key

    if is_placeholder_api_key(env_api_key):
        st.sidebar.warning("目前 .env 仍是範例值，請在下方手動輸入真實 API Key。")

    return st.sidebar.text_input(
        "請輸入 Gemini API Key",
        type="password",
        help="建議在本機建立 .env 檔並設定 GEMINI_API_KEY，以避免每次手動輸入。",
    ).strip()


def is_placeholder_api_key(api_key: str) -> bool:
    """檢查目前 API key 是否仍是範例值。"""
    return api_key.strip() in PLACEHOLDER_API_KEYS


def clear_broken_local_proxy() -> list[str]:
    """移除明顯無效的本機 proxy，避免 Gemini API 連線被 127.0.0.1:9 拒絕。"""
    cleared_names = []
    proxy_names = (
        "HTTP_PROXY",
        "HTTPS_PROXY",
        "ALL_PROXY",
        "http_proxy",
        "https_proxy",
        "all_proxy",
    )

    for name in proxy_names:
        proxy_value = os.environ.get(name)
        if not proxy_value:
            continue

        parsed_proxy = urlparse(proxy_value)
        if parsed_proxy.hostname in {"127.0.0.1", "localhost"} and parsed_proxy.port == 9:
            os.environ.pop(name, None)
            cleared_names.append(name)

    return cleared_names


def build_system_instruction(role_name: str) -> str:
    """依照使用者選擇的角色，動態組合系統提示詞。"""
    role = TEACHING_ROLES[role_name]

    return f"""
你是一個專為「AI 智慧應用人才培訓班」設計的多風格 AI 教學助理。

【角色情境】
{role["scenario"]}

【Persona】
{role["persona"]}

【Task】
{role["task"]}

【Constraint】
{role["constraint"]}

【共通輸出規範】
1. 必須全程使用繁體中文，並符合台灣習慣用語。
2. 必須支援 Markdown 排版，善用標題、條列、粗體或表格提升可讀性。
3. 請聚焦使用者輸入的學習主題與具體問題，不要擅自改題。
4. 若問題過於模糊，請先用簡短方式釐清核心概念，再開始教學。
""".strip()


def build_user_prompt(topic: str, question: str, role_name: str) -> str:
    """建立送給模型的使用者提示詞，包含學習主題與具體問題。"""
    question_block = (
        f"我的具體問題是：「{question}」。"
        if question
        else "我尚未提出具體問題，請先針對學習主題提供入門教學。"
    )

    return f"""
我想學習的課題是：「{topic}」。
{question_block}

請以「{role_name}」角色進行教學，並根據該角色的 Persona、Task、Constraint 產生回應。
""".strip()


def generate_teaching_content(
    api_key: str,
    topic: str,
    question: str,
    role_name: str,
) -> str:
    """呼叫 Gemini API 並回傳教學內容。"""
    client = genai.Client(api_key=api_key)

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=build_user_prompt(topic, question, role_name),
        config=types.GenerateContentConfig(
            system_instruction=build_system_instruction(role_name),
            temperature=0.7,
        ),
    )

    return response.text or "模型沒有回傳內容，請稍後再試一次。"


def render_role_preview(role_name: str) -> None:
    """在介面上簡要展示目前角色的提示詞設定。"""
    role = TEACHING_ROLES[role_name]

    with st.expander("目前角色提示詞設定", expanded=False):
        st.markdown(f"**情境：** {role['scenario']}")
        st.markdown(f"**Persona：** {role['persona']}")
        st.markdown(f"**Task：** {role['task']}")
        st.markdown(f"**Constraint：** {role['constraint']}")


def main() -> None:
    """Streamlit 應用程式進入點。"""
    st.set_page_config(
        page_title="多風格 AI 教學助理",
        page_icon="🎓",
        layout="centered",
    )

    st.title("多風格 AI 教學助理")
    st.caption("基於 Streamlit 與 Gemini API 的動態 Prompt Engineering 教學應用")

    st.sidebar.header("API 設定")
    api_key = get_api_key()
    st.sidebar.divider()
    st.sidebar.markdown(f"**使用模型：** `{MODEL_NAME}`")

    topic = st.text_input(
        "想學習的課題（主題）",
        placeholder="例如：Prompt Engineering、機器學習、Streamlit 部署、Python 函式",
    )

    question = st.text_area(
        "想詢問的具體問題",
        placeholder="例如：Prompt Engineering 中的 Persona、Task、Constraint 要怎麼設計？",
        height=140,
    )

    role_name = st.radio(
        "選擇教學助理角色",
        options=list(TEACHING_ROLES.keys()),
        horizontal=True,
    )

    render_role_preview(role_name)

    start_learning = st.button("開始學習", type="primary", use_container_width=True)

    if start_learning:
        topic_text = topic.strip()
        question_text = question.strip()

        if not api_key:
            st.error("請先設定 GEMINI_API_KEY，或在側邊欄輸入 Gemini API Key。")
            st.stop()

        if is_placeholder_api_key(api_key):
            st.error("目前輸入的 GEMINI_API_KEY 仍是範例值，請改用真實 API Key。")
            st.stop()

        if not topic_text and not question_text:
            st.warning("請至少輸入學習主題或具體問題。")
            st.stop()

        # 若使用者只輸入問題，主題以「使用者問題」作為通用脈絡。
        if not topic_text:
            topic_text = "使用者提出的問題"

        cleared_proxy_names = clear_broken_local_proxy()
        if cleared_proxy_names:
            st.info("已略過一組無效的本機 proxy 設定，改用正常網路連線呼叫 Gemini API。")

        with st.spinner("AI 導師正在組織教材中..."):
            try:
                teaching_content = generate_teaching_content(
                    api_key=api_key,
                    topic=topic_text,
                    question=question_text,
                    role_name=role_name,
                )
            except Exception as exc:
                st.error("呼叫 Gemini API 時發生錯誤，請確認 API Key、網路連線與模型權限。")
                st.exception(exc)
                st.stop()

        st.subheader("AI 教學內容")
        st.markdown(teaching_content)


if __name__ == "__main__":
    main()
