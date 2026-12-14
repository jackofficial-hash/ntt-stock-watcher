import os
import urllib.parse
import xml.etree.ElementTree as ET
import requests
from google import genai

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
LINE_CHANNEL_ACCESS_TOKEN = os.environ["LINE_CHANNEL_ACCESS_TOKEN"]
LINE_USER_ID = os.environ["LINE_USER_ID"]


def fetch_ntt_news(limit: int = 8) -> str:
    query = urllib.parse.quote("NTT 9432")
    url = f"https://news.google.com/rss/search?q={query}&hl=ja&gl=JP&ceid=JP:ja"
    res = requests.get(url, timeout=20)
    res.raise_for_status()

    root = ET.fromstring(res.text)
    items = []
    for item in root.findall("./channel/item")[:limit]:
        title = (item.findtext("title") or "").strip()
        pub_date = (item.findtext("pubDate") or "").strip()
        if title:
            items.append(f"- [{pub_date}] {title}")

    return "\n".join(items) if items else "直近のニュース記事は取得できませんでした。"


def fetch_and_summarize_ntt() -> str:
    news_list = fetch_ntt_news()
    client = genai.Client(api_key=GEMINI_API_KEY)

    prompt = f"""
以下はNTT（9432）に関する最近のニュース見出し一覧です。
投資家向けに押さえておくべきポイントを、LINEで読みやすいように400〜600文字程度で整理してください。
見出しに書かれていない最新株価や未確認の数値は断定しないでください。

【取得したニュース見出し】
{news_list}
"""
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
    )
    text = (response.text or "").strip()
    if not text:
        return "NTT（9432）のまとめを生成できませんでした。"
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
