#!/usr/bin/env python3
"""現場写真から作った記事を、ホームページの「新着情報」(news・カテゴリ「ブログ」)へ投稿する。
記事に works があれば「施工事例」(works)にも、gbp があればマイビジネスにも出す。
  python blog_post.py content/blog/blog_YYYYMMDD.json [--dry]
記事 = {slug, title, eye, lead, secs:[{h, text, imgs:[画像パス]}], tips, signs:[...], soudan,
        works:{slug, title, cats:[category_works ID], area:[works_area ID], before, after}, gbp:"マイビジネス本文"}
何度動かしても二重にならない(同じ slug の記事・同じ名前の画像・同じ題名を含むマイビジネス投稿があれば飛ばす)。
slug に4桁の数字は入れない(テーマが post-ID に変えるため)。マイビジネス本文に電話番号・URLは入れない。
"""
import json, re, sys, html, os
from pathlib import Path
import requests
import wp_post as W

HERE = Path(__file__).parent
esc = html.escape
XMLRPC = "https://www.kashiba-yanereform.com/wp/xmlrpc.php"


def media(path, title, base):
    """画像を上げて (id, url) を返す。同じ名前で上げ済みならそれを使う"""
    name = (base + "-" + Path(path).stem.replace("_", "-")).lower()
    ex = W._req("GET", f"/wp/v2/media&slug={name}")
    if ex:
        return ex[0]["id"], ex[0]["source_url"]
    r = requests.post(W.WP + "/wp/v2/media", auth=W._auth(), data=(HERE / path).read_bytes(), timeout=180, headers={
        "Content-Type": "image/jpeg", "Content-Disposition": f'attachment; filename="{name}.jpg"'})
    if r.status_code >= 400:
        raise RuntimeError(f"画像アップロード失敗 {r.status_code}: {r.text[:300]}")
    j = r.json()
    W._req("POST", f"/wp/v2/media/{j['id']}", json={"alt_text": title, "title": title})
    return j["id"], j["source_url"]


def build(a, urls, works=False):
    h = [f"<p>{esc(a['lead'])}</p>"]
    for s in a["secs"]:
        h.append(f"<h3>【{esc(s['h'])}】</h3>\n<p>{esc(s['text'])}</p>")
        for p in s["imgs"]:
            h.append(f'<p><img src="{urls[p]}" alt="{esc(a["title"])} {esc(s["h"])}" style="max-width:100%;height:auto;" /></p>')
    h.append(f"<h3>なぜ大事？</h3>\n<p>{esc(a['tips'])}</p>")
    h.append("<h3>こんなサインがあれば点検を</h3>\n<ul>" + "".join(f"<li>{esc(x)}</li>" for x in a["signs"]) + "</ul>")
    h.append(f"<h3>ご相談ください</h3>\n<p>{esc(a['soudan'])}</p>")
    if not works:
        h.append(f'<p>日々の現場のようすは <a href="{W.IG_PROFILE}" target="_blank" rel="noopener">Instagram（@kashiba_yanereform）</a> でもご紹介しています。</p>')
    return "\n".join(h)


def set_before_after(pid, before_url, after_url):
    """一覧・個別ページ上部の Before/After 欄(ACF)。REST に出ないので XML-RPC で、値は画像URL"""
    import xmlrpc.client
    user, pw = W._auth()
    s = xmlrpc.client.ServerProxy(XMLRPC)
    have = {f["key"]: f["id"] for f in s.wp.getPost(0, user, pw, pid, ["custom_fields"]).get("custom_fields", [])}
    fields = []
    for k, v in (("works-img-before", before_url), ("works-img-after", after_url)):
        f = {"key": k, "value": v}
        if k in have:
            f["id"] = have[k]
        fields.append(f)
    s.wp.editPost(0, user, pw, pid, {"custom_fields": fields})


def gbp_post(a, link, img_url):
    import gbp_post as G
    loc = json.loads((HERE / "state.json").read_text(encoding="utf-8"))["gbp_location"]
    g = G.GBP()
    for p in g.list_posts(loc["account"], loc["location"], 20):
        if a["title"] in p.get("summary", ""):
            return "SKIP(すでにあり) " + p.get("name", "")
    text = a["gbp"] + f"\n\n▼新着情報「{a['title']}」もご覧ください(下の「詳細」ボタンから)"
    assert not re.search(r"https?://|\d{2,4}-\d{2,4}-\d{4}", text), "マイビジネス本文に電話・URLは入れない"
    j = g.create_post(loc["account"], loc["location"], text, img_url, cta_url=link)
    return f"{j.get('state', '')} {j.get('name', '')} {j.get('searchUrl', '')}"


def main():
    dry = "--dry" in sys.argv
    arts = json.loads((HERE / sys.argv[1]).read_text(encoding="utf-8"))
    cat = W.category_id()
    for a in arts:
        w = a.get("works")
        for sl in [a["slug"]] + ([w["slug"]] if w else []):
            assert not re.search(r"\d{4}", sl), "slug に4桁の数字は入れない"
        paths = list(dict.fromkeys([a["eye"]] + [p for s in a["secs"] for p in s["imgs"]] + ([w["before"], w["after"]] if w else [])))
        for p in paths:
            assert (HERE / p).exists(), p
        if dry:
            print(f"DRY {a['slug']} / {a['title']} / 画像{len(paths)}枚 / 施工事例={'あり ' + w['title'] if w else 'なし'} / マイビジネス={'あり' if a.get('gbp') else 'なし'}", flush=True)
            continue
        ids, urls = {}, {}
        for p in paths:
            ids[p], urls[p] = media(p, a["title"], a["slug"])
        ex = W._req("GET", f"/wp/v2/news&slug={a['slug']}&status=publish,draft")
        if ex:
            link = ex[0]["link"]; print(f"ブログ SKIP(すでにあり) {link}", flush=True)
        else:
            p = W._req("POST", "/wp/v2/news", json={"title": a["title"], "content": build(a, urls), "status": "publish",
                                                     "slug": a["slug"], "featured_media": ids[a["eye"]], "category_news": [cat]})
            link = p["link"]; print(f"ブログ OK id={p['id']} {link}", flush=True)
        if w:
            ex = W._req("GET", f"/wp/v2/works&slug={w['slug']}&status=publish,draft")
            if ex:
                wid = ex[0]["id"]; print(f"施工事例 SKIP(すでにあり) {ex[0]['link']}", flush=True)
            else:
                p = W._req("POST", "/wp/v2/works", json={"title": w["title"], "content": build(a, urls, works=True), "status": "publish",
                                                          "slug": w["slug"], "featured_media": ids[w["after"]],
                                                          "category_works": w["cats"], "works_area": w["area"]})
                wid = p["id"]; print(f"施工事例 OK id={wid} {p['link']}", flush=True)
            try:
                set_before_after(wid, urls[w["before"]], urls[w["after"]])
                print("施工事例 Before/After 欄 OK", flush=True)
            except Exception as e:
                # XML-RPC は海外(GitHub)からだと 403。REST の acf 欄で入るか試す
                try:
                    r = W._req("POST", f"/wp/v2/works/{wid}", json={"acf": {"works-img-before": ids[w["before"]], "works-img-after": ids[w["after"]]}})
                    print(f"施工事例 Before/After 欄 REST結果 acf={r.get('acf')}", flush=True)
                except Exception as e2:
                    print(f"⚠ 施工事例 Before/After 欄を入れられませんでした: {str(e)[:60]} / {str(e2).encode().decode("unicode_escape", "ignore")[:700]}", flush=True)
        if a.get("gbp"):
            try:
                print("マイビジネス", gbp_post(a, link, urls[a["eye"]]), flush=True)
            except Exception as e:
                print(f"⚠ マイビジネス失敗: {str(e)[:300]}", flush=True)


if __name__ == "__main__":
    main()
