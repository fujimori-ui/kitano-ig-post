# インスタの直近30日の数字を読むだけ(投稿・変更はしない)
import json, os, sys, urllib.request, urllib.parse, urllib.error, datetime

TOKEN = os.environ["IG_TOKEN"]
BASE = "https://graph.instagram.com/v21.0"
DAYS = int(os.environ.get("DAYS", "30"))

def get(path, **params):
    params["access_token"] = TOKEN
    url = path if path.startswith("http") else f"{BASE}/{path}"
    if not path.startswith("http"):
        url += "?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            return json.load(r), None
    except urllib.error.HTTPError as e:
        try:
            msg = json.load(e).get("error", {}).get("message", "")
        except Exception:
            msg = ""
        return None, f"HTTP {e.code}: {msg}"
    except Exception as e:
        return None, type(e).__name__

now = datetime.datetime.now(datetime.timezone.utc)
since = now - datetime.timedelta(days=DAYS)
out = {"fetched_at": now.isoformat(), "days": DAYS, "errors": []}

me, err = get("me", fields="user_id,username,name,followers_count,follows_count,media_count")
if err:
    print("::error::アカウント情報が読めません:", err); sys.exit(1)
out["account"] = me

media = []
res, err = get("me/media", fields="id,caption,media_type,media_product_type,permalink,timestamp,like_count,comments_count", limit=50)
stop = False
while res and not stop:
    for m in res.get("data", []):
        t = datetime.datetime.strptime(m["timestamp"], "%Y-%m-%dT%H:%M:%S%z")
        if t < since:
            stop = True; break
        media.append(m)
    nxt = res.get("paging", {}).get("next")
    if stop or not nxt: break
    res, err = get(nxt)
if err: out["errors"].append("media: " + err)

METRICS = ["reach", "saved", "shares", "views", "total_interactions", "likes", "comments"]
for m in media:
    ins = {}
    r, e = get(f"{m['id']}/insights", metric=",".join(METRICS))
    if e:
        # まとめて取れないときは1つずつ
        for k in METRICS:
            r1, e1 = get(f"{m['id']}/insights", metric=k)
            if r1:
                for d in r1.get("data", []):
                    ins[d["name"]] = d["values"][0]["value"]
            else:
                m.setdefault("insight_errors", {})[k] = e1
    else:
        for d in r.get("data", []):
            ins[d["name"]] = d["values"][0]["value"]
    m["insights"] = ins
out["media"] = media

# アカウント全体の日ごとの数字
s, u = int(since.timestamp()), int(now.timestamp())
acct = {}
r, e = get("me/insights", metric="reach", period="day", since=s, until=u)
if r: acct["reach_daily"] = r.get("data", [])
else: out["errors"].append("account reach: " + e)
r, e = get("me/insights", metric="follower_count", period="day", since=s, until=u)
if r: acct["follower_daily"] = r.get("data", [])
else: out["errors"].append("account follower_count: " + e)
for k in ["views", "accounts_engaged", "total_interactions", "profile_links_taps", "follows_and_unfollows"]:
    r, e = get("me/insights", metric=k, period="day", metric_type="total_value", since=s, until=u)
    if r: acct[k] = r.get("data", [])
    else: out["errors"].append(f"account {k}: " + e)
out["account_insights"] = acct

os.makedirs("out", exist_ok=True)
json.dump(out, open("out/insights.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("投稿", len(media), "本 / エラー", len(out["errors"]))
for x in out["errors"]: print(" -", x)
