"""ペルソナ生成ツール（for Streamlit）

Start:
    streamlit run app.py
"""

from __future__ import annotations

import json
import os

import streamlit as st

from persona.ai import DEFAULT_HOST, DEFAULT_MODEL, OllamaUnavailable, list_models, stream_persona_detail
from persona.generators import BasicPersona, age_ranges, format_age_range, generate_basic_persona
from persona.pdf_export import build_pdf

st.set_page_config(page_title="ペルソナ生成ツール", page_icon="👤", layout="wide")

RANDOM = "ランダム"

# ---------------------------------------------------------------------------
# セッション状態の初期化（Streamlit はボタンを押すたびにスクリプト全体を再実行するため、
# 生成結果は st.session_state に保存しておく）
# ---------------------------------------------------------------------------
st.session_state.setdefault("persona", None)   # BasicPersona
st.session_state.setdefault("detail", "")      # AI が生成した文章


@st.cache_data(ttl=30, show_spinner=False)
def check_ollama(host: str) -> tuple[bool, list[str], str]:
    """Ollama に接続できるかを確認する（30秒間キャッシュ）。"""
    try:
        return True, list_models(host or None), ""
    except OllamaUnavailable as e:
        return False, [], str(e)


# ---------------------------------------------------------------------------
# サイドバー: AI の設定
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("⚙️ AI の設定")
    host = st.text_input("Ollama の URL", value=os.environ.get("OLLAMA_HOST", DEFAULT_HOST))
    ok, models, error = check_ollama(host)

    if ok:
        st.success("Ollama に接続しました")
        if models:
            # Ollama はモデル名に ":latest" などのタグを付けて返すので前方一致で探す
            default_index = next(
                (i for i, name in enumerate(models) if name.startswith(DEFAULT_MODEL)), 0)
            model = st.selectbox("使用するモデル", models, index=default_index)
        else:
            st.warning("モデルがありません。下のコマンドで取得してください。")
            st.code(f"ollama pull {DEFAULT_MODEL}", language="bash")
            model = None
    else:
        st.error("Ollama に接続できません")
        st.caption("基本情報の生成と PDF 出力は、AI なしでも利用できます。")
        model = None

    temperature = st.slider("創造性（temperature）", 0.0, 1.5, 0.7, 0.1,
                            help="高いほど自由な発想に、低いほど堅実な内容になります。")
    if st.button("接続を再確認"):
        check_ollama.clear()
        st.rerun()

ai_ready = ok and model is not None

# ---------------------------------------------------------------------------
# メイン画面: 条件の入力
# ---------------------------------------------------------------------------
st.title("👤 ペルソナ生成ツール")
st.write(
    "統計データにもとづいて人物の基本情報をランダムに作り、"
    "ローカル AI（Ollama）がそこから詳細な人物像を描き出します。"
)

with st.form("conditions"):
    c1, c2, c3 = st.columns(3)
    gender_label = c1.radio("性別", [RANDOM, "男性", "女性"], horizontal=True)
    age_choice = c2.selectbox(
        "年齢層", [RANDOM, *age_ranges()],
        format_func=lambda r: r if r == RANDOM else format_age_range(r))
    media_count = c3.slider("抽選するメディア数", 1, 5, 3)
    extra_request = st.text_area(
        "AI への追加の条件（任意）",
        placeholder="例: 新しいスマートウォッチのターゲットとして描いてください",
        height=80,
    )
    use_ai = st.checkbox("AI で詳細な人物像も生成する", value=ai_ready, disabled=not ai_ready)
    submitted = st.form_submit_button("ペルソナを生成", type="primary", use_container_width=True)

if submitted:
    gender = {"男性": "male", "女性": "female"}.get(gender_label)
    st.session_state.persona = generate_basic_persona(
        gender=gender,
        age_range=None if age_choice == RANDOM else age_choice,
        media_count=media_count,
    )
    st.session_state.detail = ""

persona: BasicPersona | None = st.session_state.persona
if persona is None:
    st.info("条件を選んで「ペルソナを生成」を押してください。")
    st.stop()

# ---------------------------------------------------------------------------
# 結果表示
# ---------------------------------------------------------------------------
left, right = st.columns([1, 2], gap="large")

with left:
    st.subheader("📋 基本情報")
    st.markdown(
        "| 項目 | 内容 |\n|---|---|\n"
        f"| 性別 | {persona.gender_label} |\n"
        f"| 年齢層 | {persona.age_label} |\n"
        f"| 身長 | {persona.height_cm} cm |\n"
        f"| 体重 | {persona.weight_kg} kg |\n"
        f"| BMI | {persona.bmi} |\n"
        f"| 家族構成 | {persona.family} |\n"
        f"| よく利用するメディア | {'、'.join(persona.media) or 'なし'} |"
    )

with right:
    st.subheader("🧠 AI が生成した人物像")

    def run_ai() -> None:
        try:
            st.session_state.detail = st.write_stream(stream_persona_detail(
                persona, model=model, temperature=temperature,
                extra_request=extra_request, host=host or None,
            ))
        except OllamaUnavailable as e:
            st.error(f"AI の生成に失敗しました: {e}")

    regenerate = st.session_state.pop("regenerate", False)
    if ((submitted and use_ai) or regenerate) and ai_ready:
        run_ai()
    elif st.session_state.detail:
        st.markdown(st.session_state.detail)
    elif ai_ready:
        if st.button("この基本情報で AI 生成する"):
            run_ai()
    else:
        st.info(
            "ローカル AI（Ollama）が見つからないため、詳細な人物像は生成できません。\n\n"
            "1. https://ollama.com からインストール\n"
            f"2. ターミナルで `ollama pull {DEFAULT_MODEL}` を実行\n"
            "3. サイドバーの「接続を再確認」を押す"
        )

    if st.session_state.detail and ai_ready:
        if st.button("🔄 AI の文章だけ作り直す"):
            st.session_state.detail = ""
            st.session_state.regenerate = True
            st.rerun()

# ---------------------------------------------------------------------------
# ダウンロード
# ---------------------------------------------------------------------------
st.divider()
d1, d2, d3 = st.columns(3)
d1.download_button(
    "📄 PDF でダウンロード",
    data=build_pdf(persona, st.session_state.detail),
    file_name="persona.pdf",
    mime="application/pdf",
    use_container_width=True,
)
d2.download_button(
    "📝 Markdown でダウンロード",
    data=f"# ペルソナ\n\n## 基本情報\n{persona.to_prompt_text()}\n\n{st.session_state.detail}",
    file_name="persona.md",
    mime="text/markdown",
    use_container_width=True,
)
d3.download_button(
    "🗂 JSON でダウンロード",
    data=json.dumps({**persona.as_dict(), "detail": st.session_state.detail},
                    ensure_ascii=False, indent=2),
    file_name="persona.json",
    mime="application/json",
    use_container_width=True,
)
