import json, time, urllib.request, os, re
B = "https://remoon.is-a.dev/"
OWNER = "studywithremoon"
SITES = [('الموقع الرئيسي', '', 'Remoon Esam'), ('البورتفوليو (عربي)', 'portfolio/', 'Remoon'), ('البورتفوليو (English)', 'en/portfolio/', 'Portfolio'), ('السيرة الذاتية', 'cv/', 'السيرة الذاتية'), ('مذاكرة الفرقة الثانية', 'term1/', 'موقع مذاكرة'), ('رفيق', 'rafeeq/', 'رفيق'), ('Today Skill', 'ra-k7f3q9/', 'Today Skill'), ('CodeWithRemoon', 'codewithremoon/', 'CodeWithRemoon'), ('أولى فني', 'awwal-fani/', 'أولى فني'), ('شجرة الأمنيات', 'https://giftree.pages.dev/', 'الأمنيات'), ('اجتماع الشباب', 'youth-meeting/', 'اجتماع الشباب'), ('التوصيل السريع', 'd-1d1a6a/', 'التوصيل'), ('سما 3D', 'x7ba5c0db/', 'سما'), ('بطل وأنا', 'https://batal.khedma-app.workers.dev/', 'بطل'), ('سجل الاعترافات', 'https://confessions.khedma-app.workers.dev/', 'الاعترافات'), ('معرض 3D', 'https://expo-hall-5e1.pages.dev/', 'أوروم'), ('أرقام الزيارات', 'https://remoon-counter.pages.dev/', 'أرقام الزيارات'), ('ديمو مطعم', 'demo-restaurant/', 'مطعم'), ('ديمو حلاق', 'demo-barber/', 'حلاقة'), ('ديمو عيادة', 'demo-clinic/', 'عيادة'), ('ديمو عقارات', 'demo-realestate/', 'العقارية'), ('ديمو بريميوم', 'demo-premium/', 'premium'), ('ديمو إكسسوارات', 'demo-accessories/', 'إكسسوارات'), ('ديمو أسنان', 'demo-dental/', 'أسنان')]
TOKEN = os.environ.get("GITHUB_TOKEN")
def get(url, headers=None, timeout=20):
    h = {"User-Agent": "status-check"}
    h.update(headers or {})
    r = urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout)
    return r.status, r.read().decode("utf-8", "replace")
def api(path):
    h = {"Accept": "application/vnd.github+json"}
    if TOKEN: h["Authorization"] = "Bearer " + TOKEN
    return json.loads(get("https://api.github.com" + path, h)[1])
try:
    REPOS = {r["name"] for r in api("/users/%s/repos?per_page=100" % OWNER)}
except Exception:
    REPOS = set()
def last_commit(url):
    if "github.io/" not in url: return None
    path = url.split("github.io/")[1].strip("/").split("/")[0]
    try:
        if path in REPOS:
            c = api("/repos/%s/%s/commits?per_page=1" % (OWNER, path))
        else:
            c = api("/repos/%s/%s.github.io/commits?per_page=1&path=%s" % (OWNER, OWNER, path))
        d = c[0]["commit"]["committer"]["date"]
        return int(time.mktime(time.strptime(d, "%Y-%m-%dT%H:%M:%SZ"))) - time.timezone
    except Exception:
        return None
def backend(url, html):
    """Check Supabase hosts used by the page (inline or config.js)."""
    text = html
    for src in re.findall(r'<script[^>]+src="([^"#?]*config[^"#?]*\.js)', html)[:2]:
        try:
            text += get(urllib.request.urljoin(url, src))[1]
        except Exception:
            pass
    hosts = set(re.findall(r"https://[a-z0-9]{15,25}\.supabase\.co", text))
    key = re.search(r"(sb_publishable_[A-Za-z0-9_-]+|eyJ[A-Za-z0-9_.-]{30,})", text)
    bad = []
    for h in hosts:
        try:
            hd = {"apikey": key.group(1)} if key else {}
            get(h + "/rest/v1/", hd, 15)
        except urllib.error.HTTPError as e:
            if e.code >= 500: bad.append(h)
        except Exception:
            bad.append(h)
    return (len(hosts) > 0), bad
old = {}
if os.path.exists("status.json"):
    old = {s["url"]: s for s in json.load(open("status.json")).get("sites", [])}
now = int(time.time())
out = []
for name, u, marker in SITES:
    url = u if u.startswith("http") else B + u
    ok, ms, code, html, why = False, None, 0, "", ""
    for attempt in range(2):
        t = time.time()
        try:
            code, html = get(url)
            ms = int((time.time() - t) * 1000)
            ok = code == 200 and len(html) > 500 and marker in html
            why = "" if ok else "المحتوى الأساسي مش موجود"
        except Exception as e:
            code = getattr(e, "code", 0); ms = None; why = "الموقع مش بيرد"
        if ok: break
        time.sleep(3)
    has_be, bad = (False, [])
    if ok:
        has_be, bad = backend(url, html)
        if bad:
            ok = False; why = "قاعدة البيانات واقعة"
    hist = old.get(url, {}).get("history", [])
    hist.append([now, 1 if ok else 0])
    hist = hist[-2000:]
    up = round(100.0 * sum(h[1] for h in hist) / len(hist), 2)
    out.append({"name": name, "url": url, "ok": ok, "code": code, "ms": ms, "uptime": up, "why": why, "backend": has_be, "deployed": last_commit(url), "history": hist})

def tree_check(name, url, tree_id):
    ok, ms, code, why = False, None, 0, ""
    t = time.time()
    try:
        code, html = get(url)
        ms = int((time.time() - t) * 1000)
        root = "https://giftree.pages.dev"
        assets = [get(root + a)[0] for a in ("/app.js", "/sb.js")]
        sb = get(root + "/sb.js")[1]
        k = re.search(r"eyJ[A-Za-z0-9_.-]+", sb).group(0)
        u = re.search(r"https://[a-z0-9]+\.supabase\.co", sb).group(0)
        req = urllib.request.Request(u + "/rest/v1/rpc/xt_get_tree", data=json.dumps({"p_id": tree_id}).encode(),
            headers={"apikey": k, "Authorization": "Bearer " + k, "Content-Type": "application/json", "User-Agent": "status-check"})
        rows = json.loads(urllib.request.urlopen(req, timeout=20).read())
        if code != 200 or 'id="tb"' not in html: why = "عنصر الشجرة مش موجود في الصفحة"
        elif any(a != 200 for a in assets): why = "ملفات الموقع ناقصة"
        elif not rows or rows[0].get("id") != tree_id: why = "الشجرة مش موجودة في قاعدة البيانات"
        else: ok = True
    except Exception as e:
        code = getattr(e, "code", 0); why = "الشجرة مش بتتحمل"
    hist = old.get(url, {}).get("history", [])
    hist.append([now, 1 if ok else 0]); hist = hist[-2000:]
    up = round(100.0 * sum(h[1] for h in hist) / len(hist), 2)
    out.append({"name": name, "url": url, "ok": ok, "code": code, "ms": ms, "uptime": up, "why": why, "backend": True, "deployed": None, "history": hist})
tree_check("شجرة هدايا مشتركة (عينة)", "https://giftree.pages.dev/t/4LV6MHLK", "4LV6MHLK")

def db_deep_youth():
    """Deep DB check for the youth site: call two public read-only functions, not only the REST root."""
    name, url = "قاعدة اجتماع الشباب (فحص عميق)", B + "youth-meeting/"
    ok, ms, code, why = False, None, 0, ""
    t = time.time()
    try:
        code, html = get(url)
        cfg = get(url + "config.js")[1]
        k = re.search(r"(sb_publishable_[A-Za-z0-9_-]+|eyJ[A-Za-z0-9_.-]{30,})", cfg).group(1)
        u = re.search(r"https://[a-z0-9]{15,25}\.supabase\.co", cfg).group(0)
        def rpc(fn):
            req = urllib.request.Request(u + "/rest/v1/rpc/" + fn, data=b"{}", headers={"apikey": k, "Authorization": "Bearer " + k, "Content-Type": "application/json", "User-Agent": "status-check"})
            return json.loads(urllib.request.urlopen(req, timeout=20).read())
        reg, daily = rpc("reg_status"), rpc("daily_info")
        ms = int((time.time() - t) * 1000)
        if "open" not in reg or "verse" not in daily: why = "دوال قاعدة البيانات رجعت رد غلط"
        else: ok = True
    except Exception as e:
        code = getattr(e, "code", 0); why = "دوال قاعدة البيانات مش بتشتغل"
    hist = old.get(url + "#db", {}).get("history", [])
    hist.append([now, 1 if ok else 0]); hist = hist[-2000:]
    up = round(100.0 * sum(h[1] for h in hist) / len(hist), 2)
    out.append({"name": name, "url": url + "#db", "ok": ok, "code": code, "ms": ms, "uptime": up, "why": why, "backend": True, "deployed": None, "history": hist})
db_deep_youth()
json.dump({"updated": now, "sites": out}, open("status.json", "w"), ensure_ascii=False)
print(sum(1 for s in out if not s["ok"]), "down")
