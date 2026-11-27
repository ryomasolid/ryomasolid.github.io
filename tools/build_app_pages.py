#!/usr/bin/env python3
"""アプリの紹介ページ（apps/<slug>/index.html）と一覧（apps/index.html）・sitemap.xml を作る。

名前・説明・スクショ・アイコンは App Store の公開情報（iTunes Lookup API・日本）から取るので、
ストアの掲載を変えたらこのスクリプトを流し直すだけでよい。
  python3 tools/build_app_pages.py
Google 検索や ChatGPT からの流入（App Store Connect の「参照元ウェブ／参照元アプリ」）を増やすためのページ。
"""
import html
import json
import pathlib
import re
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://ryomasolid.github.io"

# (slug, App Store の ID, 一覧の分類, 検索向けの一言)
APPS = [
    ("hamuhamu", "6777478295", "pet", "ハムスターの体重・お世話・写真をつける飼育日記アプリ"),
    ("geckolog", "6831492029", "pet", "レオパ（ヒョウモントカゲモドキ）の給餌・脱皮・体重の記録アプリ"),
    ("medakacho", "6834002731", "pet", "メダカの水換え・産卵・稚魚を容器ごとに記録するアプリ"),
    ("toypoodiary", "6835449914", "pet", "トイプードルの写真日記とトリミング・予防の記録アプリ"),
    ("inkocho", "6835493563", "pet", "セキセイインコの体重を毎日記録して体調の変化に気づくアプリ"),
    ("kamecho", "6836622400", "pet", "ミズガメ・リクガメの世話・成長・冬眠の体重を記録するアプリ"),
    ("usamogu", "6837241505", "pet", "うさぎのうんち・食欲をチェックしてうっ滞に早く気づくアプリ"),
    ("binkoyomi", "6837268306", "pet", "クワガタ・カブトムシ幼虫のビン交換と体重・羽化の記録アプリ"),
    ("nekochikko", "6837286861", "pet", "猫のおしっこの回数と量を記録して異変に気づくアプリ"),
    ("harinuku", "6838140901", "pet", "ハリネズミのケージ温度と体重を記録して擬似冬眠を防ぐアプリ"),
    ("kanshokustop", "6751414858", "life", "おやつ・間食を我慢できた日をカレンダーで記録するアプリ"),
    ("nemukequest", "6753980649", "life", "眠くなったら1分のクエストで眠気を覚ますRPG風アプリ"),
    ("mudazero", "6836280810", "life", "お金を使わない日（ノーマネーデー）を記録する節約カレンダー"),
    ("teikicheck", "6787172404", "life", "定期券と回数券・きっぷのどれが得かを計算するアプリ"),
    ("carlog", "6811741295", "life", "給油を入れるだけで燃費・維持費・点検時期がわかる車の記録アプリ"),
    ("warrantypocket", "6811797566", "life", "家電の保証書を撮って保証期限前に通知するアプリ"),
    ("pestmap", "6786972985", "life", "ゴキブリ駆除剤などの置き場所と交換時期を管理するアプリ"),
    ("gomialarm", "6811343305", "life", "ゴミ出しの日を前の晩や朝に知らせるカレンダーアプリ"),
    ("gatsugatsu", "6829599230", "food", "全国の駅からデカ盛り・大盛りの店を探せるアプリ"),
    ("geohero", "6813561253", "play", "日本の地理クイズを解きながら冒険するRPG"),
    ("kokkishuto", "6836345978", "play", "世界の国旗と首都を4択クイズで覚えるアプリ"),
]
GROUPS = [("pet", "ペットの飼育記録"), ("life", "くらし・節約"), ("food", "グルメ"), ("play", "学び・ゲーム")]
GENRES = {"Lifestyle": "LifestyleApplication", "Games": "GameApplication", "Education": "EducationalApplication",
          "Utilities": "UtilitiesApplication", "Food & Drink": "LifestyleApplication", "Finance": "FinanceApplication",
          "Health & Fitness": "HealthApplication", "Navigation": "TravelApplication"}

CSS = """
*{box-sizing:border-box}
html,body{overflow-x:hidden}
body{margin:0;font-family:-apple-system,BlinkMacSystemFont,'Hiragino Sans','Hiragino Kaku Gothic ProN','Noto Sans JP',sans-serif;
  color:#1d1d1f;background:#f5f5f7;line-height:1.75;-webkit-text-size-adjust:100%}
a{color:#0066cc}
.wrap{max-width:760px;margin:0 auto;padding:0 20px}
header.app{background:#fff;padding:40px 0 32px;border-bottom:1px solid #e5e5ea}
.head{display:flex;gap:20px;align-items:center}
.head>div,.list a>div{min-width:0;overflow-wrap:anywhere}
.head img{width:104px;height:104px;border-radius:23px;box-shadow:0 2px 10px rgba(0,0,0,.12);flex:none}
h1{font-size:24px;line-height:1.4;margin:0}
.tag{margin:6px 0 0;color:#6e6e73;font-size:15px}
.lead{font-size:17px;margin:24px 0 0}
.cta{display:inline-block;margin-top:22px;background:#0071e3;color:#fff;text-decoration:none;font-weight:700;padding:13px 26px;border-radius:999px}
.cta:hover{background:#0062c4}
.note{color:#6e6e73;font-size:13px;margin-top:10px}
.shots{display:flex;gap:14px;overflow-x:auto;padding:28px 20px 8px;max-width:760px;margin:0 auto;scroll-snap-type:x mandatory}
.shots img{height:440px;width:auto;border-radius:18px;box-shadow:0 2px 10px rgba(0,0,0,.10);scroll-snap-align:start;background:#fff}
main{padding:8px 0 40px}
main h2{font-size:19px;margin:32px 0 6px;padding-left:10px;border-left:4px solid #0071e3}
main p{margin:10px 0}
main ul{margin:8px 0;padding-left:1.3em}
.small{color:#6e6e73;font-size:14px}
.related{background:#fff;border-radius:16px;padding:8px 20px;margin-top:36px}
.related h2{border:0;padding:0}
.list{list-style:none;padding:0;margin:0}
.list li{border-top:1px solid #e5e5ea}
.list li:first-child{border-top:0}
.list a{display:flex;gap:14px;align-items:center;padding:14px 0;text-decoration:none;color:inherit}
.list img{width:56px;height:56px;border-radius:13px;flex:none;box-shadow:0 1px 4px rgba(0,0,0,.12)}
.list b{display:block;font-size:16px;line-height:1.4}
.list span{display:block;color:#6e6e73;font-size:14px;line-height:1.5}
footer{color:#6e6e73;font-size:13px;padding:24px 0 48px;border-top:1px solid #e5e5ea}
footer a{color:#6e6e73;margin-right:16px}
.top h1{font-size:28px;margin:40px 0 4px}
.top section{background:#fff;border-radius:16px;padding:8px 20px;margin:24px 0}
.top section h2{font-size:18px;margin:16px 0 4px}
"""


def lookup(app_id):
    url = f"https://itunes.apple.com/lookup?id={app_id}&country=jp"
    with urllib.request.urlopen(url, timeout=30) as r:
        res = json.load(r)["results"]
    return res[0] if res else None


def fetch(url, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=60) as r:
        dest.write_bytes(r.read())


def resized(url, size):
    # mzstatic の画像 URL は末尾のサイズ指定を変えると好きな大きさで返る。
    return re.sub(r"/[^/]+$", f"/{size}", url)


def describe(text):
    """App Store の説明文を見出し・箇条書き・段落の HTML にする。"""
    out, items = [], []

    def flush():
        if items:
            out.append("<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>")
            items.clear()

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            flush()
            continue
        esc = html.escape(line)
        if line.startswith(("■", "◆", "●", "【")):
            flush()
            out.append(f"<h2>{html.escape(line.lstrip('■◆● ').strip())}</h2>")
        elif line.startswith(("・", "- ", "‐", "✓", "✔")):
            items.append(html.escape(line.lstrip("・-‐✓✔ ").strip()))
        elif line.startswith("※"):
            flush()
            out.append(f'<p class="small">{esc}</p>')
        else:
            flush()
            out.append(f"<p>{esc}</p>")
    flush()
    return "\n".join(out)


def page(title, desc, canonical, body, extra_head=""):
    return f"""<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="website">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{canonical}">
{extra_head}
<style>{CSS}</style>
</head>
<body>
{body}
</body>
</html>
"""


def item(slug, d, tagline, prefix=""):
    return (f'<li><a href="{prefix}{slug}/"><img src="{prefix}{slug}/icon.jpg" alt="" loading="lazy" width="56" height="56">'
            f'<div><b>{html.escape(d["trackName"])}</b><span>{html.escape(tagline)}</span></div></a></li>')


def main():
    data = {}
    for slug, app_id, group, tagline in APPS:
        d = lookup(app_id)
        if not d:
            print("not on store:", slug)
            continue
        data[slug] = (d, group, tagline)
        base = ROOT / "apps" / slug
        fetch(resized(d["artworkUrl512"], "256x256bb.jpg"), base / "icon.jpg")
        shots = []
        for n, url in enumerate(d.get("screenshotUrls", [])[:5], 1):
            fetch(resized(url, "460x0w.jpg"), base / f"shot{n}.jpg")
            shots.append(f"shot{n}.jpg")
        data[slug] = (d, group, tagline, shots)
        print("fetched", slug)

    urls = [f"{SITE}/apps/"]
    for slug, (d, group, tagline, shots) in data.items():
        name, app_id = d["trackName"], d["trackId"]
        store = f"https://apps.apple.com/jp/app/id{app_id}"
        canonical = f"{SITE}/apps/{slug}/"
        urls.append(canonical)
        paras = [p.strip() for p in d["description"].split("\n\n") if p.strip()]
        lead = paras[0].replace("\n", "") if paras else tagline
        rest = "\n\n".join(paras[1:])
        rating = ""
        if d.get("userRatingCount"):
            rating = f',"aggregateRating":{{"@type":"AggregateRating","ratingValue":{d["averageUserRating"]:.1f},"ratingCount":{d["userRatingCount"]}}}'
        ld = (f'<script type="application/ld+json">{{"@context":"https://schema.org","@type":"MobileApplication",'
              f'"name":{json.dumps(name, ensure_ascii=False)},"operatingSystem":"iOS",'
              f'"applicationCategory":"{GENRES.get(d.get("primaryGenreName"), "LifestyleApplication")}",'
              f'"description":{json.dumps(tagline, ensure_ascii=False)},"url":"{canonical}","installUrl":"{store}",'
              f'"image":"{canonical}icon.jpg","offers":{{"@type":"Offer","price":"0","priceCurrency":"JPY"}}{rating}}}</script>')
        head = f'<meta name="apple-itunes-app" content="app-id={app_id}">\n<meta property="og:image" content="{canonical}icon.jpg">\n{ld}'
        imgs = "".join(f'<img src="{s}" alt="{html.escape(name)} の画面 {i}" loading="lazy" width="212" height="460">'
                       for i, s in enumerate(shots, 1))
        related = [item(s, v[0], v[2], "../") for s, v in data.items() if v[1] == group and s != slug]
        links = [f'<a href="../">アプリ一覧</a>']
        for kind, label in (("support", "サポート"), ("privacy", "プライバシーポリシー")):
            if (ROOT / f"{kind}-{slug}.html").exists():
                links.append(f'<a href="../../{kind}-{slug}.html">{label}</a>')
        body = f"""<header class="app"><div class="wrap">
<div class="head"><img src="icon.jpg" alt="{html.escape(name)} のアイコン" width="104" height="104">
<div><h1>{html.escape(name)}</h1><p class="tag">{html.escape(tagline)}</p></div></div>
<p class="lead">{html.escape(lead)}</p>
<a class="cta" href="{store}">App Store で見る（無料）</a>
<p class="note">iPhone 用のアプリです。</p>
</div></header>
<div class="shots">{imgs}</div>
<main class="wrap">
{describe(rest)}
{f'<section class="related"><h2>ほかのアプリ</h2><ul class="list">{"".join(related)}</ul></section>' if related else ''}
</main>
<footer class="wrap">{"".join(links)}</footer>"""
        (ROOT / "apps" / slug / "index.html").write_text(
            page(f"{name}｜iPhone アプリ", f"{tagline}。{lead}"[:150], canonical, body, head), encoding="utf-8")

    sections = []
    for key, label in GROUPS:
        items = [item(s, v[0], v[2]) for s, v in data.items() if v[1] == key]
        if items:
            sections.append(f'<section><h2>{label}</h2><ul class="list">{"".join(items)}</ul></section>')
    body = f"""<div class="wrap top"><h1>アプリ一覧</h1>
<p class="small">個人で作っている iPhone アプリです。どれも無料で使えます。</p>
{"".join(sections)}
</div>"""
    (ROOT / "apps" / "index.html").write_text(
        page("アプリ一覧｜ryomasolid", "ペットの飼育記録・くらしの記録・クイズなど、個人で作っている iPhone アプリの一覧です。", f"{SITE}/apps/", body),
        encoding="utf-8")
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n", encoding="utf-8")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8")
    print("pages:", len(data))


if __name__ == "__main__":
    main()
