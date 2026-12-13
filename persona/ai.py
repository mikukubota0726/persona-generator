"""ローカルAI（Ollama）で詳細なペルソナを生成するモジュール。

元プロジェクト AISystem.py では「PDF → 分割 → ベクトル化 → RAG」という流れでしたが、
基本情報は数行しかないため、プロンプトに直接埋め込む方式に変更しています。
"""

from __future__ import annotations

import socket
from typing import Iterator
from urllib.parse import urlparse

import httpx  # ollama ライブラリが内部で使う HTTP クライアント
import ollama

from .generators import BasicPersona

DEFAULT_MODEL = "dsasai/llama3-elyza-jp-8b"
DEFAULT_HOST = "http://127.0.0.1:11434"

SYSTEM_PROMPT = (
    "あなたは製品開発やマーケティングで使うペルソナを作成する専門家です。"
    "与えられた基本情報と矛盾しないように、日本に住む架空の人物を1人、具体的かつ自然に描写してください。"
    "出力は日本語のMarkdownで書いてください。"
)

USER_PROMPT_TEMPLATE = """以下の基本情報をもとに、架空のペルソナを生成してください。

## 基本情報
{basic}

## 出力してほしい項目
1. 名前（架空）と一言キャッチコピー
2. 職業・年収の目安
3. 性格
4. バックグラウンド（生い立ち・現在の暮らし）
5. 趣味・休日の過ごし方
6. 買い物のスタイル（情報収集の方法、重視するポイント）
7. 平日1日の行動シミュレーション（時刻ごと）
8. 抱えている悩み・ニーズ
{extra}"""


class OllamaUnavailable(RuntimeError):
    """Ollama に接続できない、またはモデルが無いときに投げる例外。"""


def _client(host: str | None) -> ollama.Client:
    return ollama.Client(host=host or DEFAULT_HOST)


def _port_is_open(host: str, timeout: float = 0.5) -> bool:
    """Ollama のポートに素早く接続できるかだけを確認する。

    Windows では起動していないポートへの接続が「拒否」と判定されるまで数秒かかるため、
    短いタイムアウトで先に確認して画面が固まらないようにしている。
    """
    url = urlparse(host if "://" in host else f"http://{host}")
    port = url.port or (443 if url.scheme == "https" else 11434)
    try:
        with socket.create_connection((url.hostname or "127.0.0.1", port), timeout=timeout):
            return True
    except OSError:
        return False


def list_models(host: str | None = None) -> list[str]:
    """インストール済みモデル名の一覧。Ollama が起動していなければ OllamaUnavailable。"""
    if not _port_is_open(host or DEFAULT_HOST):
        raise OllamaUnavailable(f"{host or DEFAULT_HOST} に Ollama が見つかりません")
    try:
        response = _client(host).list()
    except Exception as e:  # 接続エラーの型は環境によって異なるため広く捕捉
        raise OllamaUnavailable(str(e)) from e
    return [m.model for m in response.models]


def build_messages(persona: BasicPersona, extra_request: str = "") -> list[dict]:
    extra = f"\n## 追加の条件\n{extra_request.strip()}\n" if extra_request.strip() else ""
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": USER_PROMPT_TEMPLATE.format(
            basic=persona.to_prompt_text(), extra=extra)},
    ]


def stream_persona_detail(persona: BasicPersona, model: str = DEFAULT_MODEL,
                          temperature: float = 0.7, extra_request: str = "",
                          host: str | None = None) -> Iterator[str]:
    """生成された文章を少しずつ返すジェネレーター（Streamlit の st.write_stream で表示できる）。"""
    try:
        stream = _client(host).chat(
            model=model,
            messages=build_messages(persona, extra_request),
            options={"temperature": temperature},
            stream=True,
        )
        for chunk in stream:
            yield chunk.message.content
    except ollama.ResponseError as e:
        raise OllamaUnavailable(f"モデル「{model}」を実行できませんでした: {e.error}") from e
    except (ConnectionError, httpx.HTTPError) as e:  # Ollama が起動していない・途中で落ちた
        raise OllamaUnavailable(f"Ollama に接続できませんでした: {e}") from e
