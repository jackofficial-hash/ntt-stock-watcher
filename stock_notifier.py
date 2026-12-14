import os
import urllib.parse
import xml.etree.ElementTree as ET
import requests
from google import genai

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
LINE_CHANNEL_ACCESS_TOKEN = os.environ["LINE_CHANNEL_ACCESS_TOKEN"]
LINE_USER_ID = os.environ["LINE_USER_ID"]


def fetch_market_news(limit_per_query: int = 6) -> str:
    queries = [
        "日本株 市場 ニュース",
        "米国株 株価 金利 経済",
        "日銀 金融政策 為替 決算",
    ]
    headers = {"User-Agent": "Mozilla/5.0"}
    lines = []
    seen_titles = set()

    for q in queries:
        encoded = urllib.parse.quote(q)
        url = f"https://news.google.com/rss/search?q={encoded}&hl=ja&gl=JP&ceid=JP:ja"
        res = requests.get(url, headers=headers, timeout=20)
        res.raise_for_status()

        root = ET.fromstring(res.text)
        for item in root.findall("./channel/item")[:limit_per_query]:
            title = (item.findtext("title") or "").strip()
            pub_date = (item.findtext("pubDate") or "").strip()
            if title and title not in seen_titles:
                seen_titles.add(title)
                lines.append(f"- [{q}] ({pub_date}) {title}")

    return "\n".join(lines) if lines else "直近のニュース記事は取得できませんでした。"


def generate_market_lecture() -> str:
    news_list = fetch_market_news(limit_per_query=6)
    client = genai.Client(api_key=GEMINI_API_KEY)

    prompt = f"""
あなたは株式投資の初心者に寄り添う投資講師です。
以下の直近ニュース見出し一覧をもとに、単なるニュース要約ではなく「なぜ今この動きが重要なのか」「どういう仕組み（メカニズム）で株価や市場に影響していくのか」を噛み砕いて解説する、日次の「市場解説講義」を作成してください。

【ルール】
・文字数は1,200〜2,000文字程度を目安に、しっかり読み応えがありつつも初心者向けに分かりやすく丁寧に書くこと。
・見出しに含まれていない最新の株価数値や未確認の決算・政策の詳細は断定・捏造せず、「確認したいポイント」として整理すること。
・専門用語（金利、利回り、為替、業績、センチメントなど）が出たら、文脈の中で簡単な言葉に言い換えること。
・LINEで読みやすいよう、見出し（■）と箇条書き・改行を活用すること。

【講義の構成】
■ 今日のマーケット講義：注目トピック
（今日のニュース全体から、市場の空気や投資家が押さえるべきポイントを整理）

■ ニュースから学ぶ「株価が動く仕組み」（3〜4本）
（重要なトピックごとに、①何が起きているか、②なぜ株価に影響するのか＝因果関係・メカニズム、③どんな業種や目線に関わりそうか、を解説）

■ 初心者が陥りやすい視点のズレ・注意点
（「良いニュース＝すぐ上がる」などの単純化を避け、市場がどこを見て値動きを決めやすいかを解説）

■ 今日の振り返り・チェックポイント
（今日意識してニュースやチャートを見るときの視点を1〜2点）

・ニュース見出しに具体的な企業名・指数・為替レートなどの固有名詞が含まれている場合は、積極的に引用して解説に組み込むこと。
・「初心者が陥りやすい視点のズレ」では、毎回同じ一般論を繰り返さず、今日のニュース特有の「逆のシナリオ（もし期待外れだったらどう動くか）」を具体的に解説すること。

【取得したニュース見出し】
{news_list}
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
    )
    text = (response.text or "").strip()
    if not text:
        return "本日の市場解説を生成できませんでした。"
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
    lecture = generate_market_lecture()
    send_line_message(lecture)
    print("LINE通知を送信しました。")
