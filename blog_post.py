#!/usr/bin/env python3
"""現場写真から作ったブログ記事を、ホームページの「新着情報」(news・カテゴリ「ブログ」)へ投稿する。
  python blog_post.py content/blog/blog_YYYYMMDD.json [--dry]
記事 = {slug, title, eye(アイキャッチ画像), lead, secs:[{h, text, imgs:[画像パス]}], tips, signs:[...], soudan}
同じ slug の記事がすでにあれば何もしない(二重投稿防止)。slug に4桁の数字は入れない(テーマが post-ID に変えるため)。
"""
import json, re, sys, html
from pathlib import Path
import requests
import wp_post as W

HERE = Path(__file__).parent
esc = html.escape


def upload(path, title, name):
    r = requests.post(W.WP + "/wp/v2/media", auth=W._auth(), data=(HERE / path).read_bytes(), timeout=180, headers={
        "Content-Type": "image/jpeg", "Content-Disposition": f'attachment; filename="{name}.jpg"'})
    if r.status_code >= 400:
        raise RuntimeError(f"画像アップロード失敗 {r.status_code}: {r.text[:300]}")
    j = r.json()
    W._req("POST", f"/wp/v2/media/{j['id']}", json={"alt_text": title, "title": title})
    return j["id"], j["source_url"]


def build(a, urls):
    h = [f"<p>{esc(a['lead'])}</p>"]
    for s in a["secs"]:
        h.append(f"<h3>【{esc(s['h'])}】</h3>\n<p>{esc(s['text'])}</p>")
        for p in s["imgs"]:
            h.append(f'<p><img src="{urls[p]}" alt="{esc(a["title"])} {esc(s["h"])}" style="max-width:100%;height:auto;" /></p>')
    h.append(f"<h3>なぜ大事？</h3>\n<p>{esc(a['tips'])}</p>")
    h.append("<h3>こんなサインがあれば点検を</h3>\n<ul>" + "".join(f"<li>{esc(x)}</li>" for x in a["signs"]) + "</ul>")
    h.append(f"<h3>ご相談ください</h3>\n<p>{esc(a['soudan'])}</p>")
    h.append(f'<p>日々の現場のようすは <a href="{W.IG_PROFILE}" target="_blank" rel="noopener">Instagram（@kashiba_yanereform）</a> でもご紹介しています。</p>')
    return "\n".join(h)


def main():
    dry = "--dry" in sys.argv
    arts = json.loads((HERE / sys.argv[1]).read_text(encoding="utf-8"))
    cat = W.category_id()
    for a in arts:
        assert not re.search(r"\d{4}", a["slug"]), "slug に4桁の数字は入れない"
        ex = W._req("GET", f"/wp/v2/news&slug={a['slug']}&status=publish,draft")
        if ex:
            print(f"SKIP(すでにあり) {a['slug']} → {ex[0]['link']}", flush=True); continue
        paths = [a["eye"]] + [p for s in a["secs"] for p in s["imgs"]]
        if dry:
            print(f"DRY {a['slug']} / {a['title']} / 画像{len(set(paths))}枚\n{build(a, {p: p for p in paths})}\n", flush=True); continue
        urls, eye_id = {}, None
        for p in dict.fromkeys(paths):
            mid, url = upload(p, a["title"], a["slug"] + "-" + Path(p).stem.replace("_", "-"))
            urls[p] = url
            if p == a["eye"]:
                eye_id = mid
        p = W._req("POST", "/wp/v2/news", json={"title": a["title"], "content": build(a, urls), "status": "publish",
                                                 "slug": a["slug"], "featured_media": eye_id, "category_news": [cat]})
        print(f"OK id={p['id']} {p['link']}", flush=True)


if __name__ == "__main__":
    main()
