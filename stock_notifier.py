import os
import urllib.parse
import xml.etree.ElementTree as ET
import requests
from google import genai

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
LINE_CHANNEL_ACCESS_TOKEN = os.environ["LINE_CHANNEL_ACCESS_TOKEN"]
LINE_USER_ID = os.environ["LINE_USER_ID"]


def fetch_ntt_news(limit: int = 15) -> str:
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
    news_list = fetch_ntt_news(limit=15)
    client = genai.Client(api_key=GEMINI_API_KEY)

    prompt = f"""
あなたは日本株の機関投資家向けレポートを執筆するシニアアナリストです。
以下のNTT（9432）に関する直近のニュース見出し一覧をもとに、中身が濃く読み応えのある週次分析レポートを作成してください。

【執筆ルール】
・文字数は1,200〜1,800文字程度を目安に、表面的な要約ではなく背景や事業への影響まで丁寧に解説すること。
・見出しに書かれていない最新の株価数値や未確認の決算数字は捏造・断定せず、「確認すべき指標」として扱うこと。
・LINEで読みやすいよう、セクションごとに見出し（■）と箇条書き・改行を適切に入れること。

【レポート構成】
■ 1. 今週の全体トーン・主要トピック
（取得した見出し全体から見える今週のNTTをめぐる主な動きや空気感を整理）

■ 2. 注目ニュースの深掘り解説（3〜4点）
（重要なトピックをピックアップし、「何が起きているか」だけでなく「なぜ重要か・どの事業にどう影響するか」まで踏み込んで解説）

■ 3. 中長期の成長テーマ・事業構造とのつながり
（国内通信基盤、法人DX、データセンター、IOWN構想、グローバル事業などの文脈と今週の動きがどう結びつくか）

■ 4. 投資家が意識すべきリスク・懸念点
（設備投資負担、金利環境、競合動向、規制など、注意して見ておくべき変数）

■ 5. 週明けに向けたチェックポイント
（IR・適時開示や市場の反応を見るうえで注目したい具体的な視点）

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
