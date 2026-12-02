import json, time, urllib.request, os
B = "https://studywithremoon.github.io/"
SITES = [
 ("البورتفوليو (عربي)", B+"pf-q7m2x9k4/"),
 ("البورتفوليو (English)", B+"pf-q7m2x9k4/en/"),
 ("Remoon Portfolio", B+"remoon-portfolio/"),
 ("السيرة الذاتية", B+"cv/"),
 ("مذاكرة الفرقة الثانية", B+"term1/"),
 ("رفيق", B+"rafeeq/"),
 ("Today Skill", B+"ra-k7f3q9/"),
 ("CodeWithRemoon", B+"codewithremoon/"),
 ("أولى فني", B+"awwal-fani/"),
 ("شجرة الهدايا", "https://giftree.pages.dev/"),
 ("اجتماع الشباب", B+"youth-meeting/"),
 ("التوصيل السريع", B+"d-1d1a6a/"),
 ("سما 3D", B+"x7ba5c0db/"),
 ("ديمو مطعم", B+"demo-restaurant/"),
 ("ديمو حلاق", B+"demo-barber/"),
 ("ديمو عيادة", B+"demo-clinic/"),
 ("ديمو عقارات", B+"demo-realestate/"),
 ("ديمو بريميوم", B+"demo-premium/"),
 ("ديمو إكسسوارات", B+"demo-accessories/"),
 ("ديمو أسنان", B+"demo-dental/"),
 ("ديمو أسنان 2", B+"demo-dental-alt/"),
]
old = {}
if os.path.exists("status.json"):
    old = {s["url"]: s for s in json.load(open("status.json")).get("sites", [])}
now = int(time.time())
out = []
for name, url in SITES:
    ok, ms, code = False, None, 0
    for attempt in range(2):
        t = time.time()
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "status-check"}), timeout=20)
            body = r.read()
            code = r.status
            ms = int((time.time() - t) * 1000)
            ok = code == 200 and len(body) > 500
        except Exception as e:
            code = getattr(e, "code", 0)
            ms = None
        if ok:
            break
        time.sleep(3)
    hist = old.get(url, {}).get("history", [])
    hist.append([now, 1 if ok else 0])
    hist = hist[-2000:]
    up = round(100.0 * sum(h[1] for h in hist) / len(hist), 2)
    out.append({"name": name, "url": url, "ok": ok, "code": code, "ms": ms, "uptime": up, "history": hist})
json.dump({"updated": now, "sites": out}, open("status.json", "w"), ensure_ascii=False)
print(sum(1 for s in out if not s["ok"]), "down")
