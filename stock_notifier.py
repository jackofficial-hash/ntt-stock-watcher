Python
import os
import requests
from google import genai
from google.genai import types

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
LINE_CHANNEL_ACCESS_TOKEN = os.environ["LINE_CHANNEL_ACCESS_TOKEN"]
LINE_USER_ID = os.environ["LINE_USER_ID"]


def fetch_and_summarize_ntt() -> str:
    client = genai.Client(api_key=GEMINI_API_KEY)

    prompt = """
    日本電信電話（NTT、証券コード: 9432）の直近1週間の株価動向、決算・IR情報、
    主要ニュースを検索して整理してください。
    LINEで読みやすいように、以下の構成で簡潔に日本語でまとめてください（全角400〜600文字程度を目安）。

    【NTT (9432) 週間まとめ】
    ・直近の株価・値動きの傾向
    ・注目ニュース／IR・業績トピック
    ・来週に向けたチェックポイント

    ※数値や日付は確認できた範囲で正確に記載し、投資助言ではなく事実整理としてまとめてください。
    """

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            tools=[{"google_search": {}}],
        ),
    )

    text = (response.text or "").strip()
    if not text:
        return "【NTT (9432) 週間まとめ】\n今週の要約データを取得できませんでした。"
    # LINEのテキストメッセージ上限（5000文字）内に安全に収める
    return text[:4500]


def send_line_message(message: str) -> None:
    url = "https://api.line.me/v2/bot/message/push"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {LINE_CHANNEL_ACCESS_TOKEN}",
    }
    payload = {
        "to": LINE_USER_ID,
        "messages": [
            {
                "type": "text",
                "text": message,
            }
        ],
    }

    res = requests.post(url, headers=headers, json=payload, timeout=30)
    res.raise_for_status()


if __name__ == "__main__":
    summary = fetch_and_summarize_ntt()
    send_line_message(summary)
    print("LINE通知を送信しました。")
