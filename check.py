import requests, json, os, sys, time
from urllib.parse import urljoin
from bs4 import BeautifulSoup

HOME = "https://cfc.scenecinemas.com/home"
TOKEN = os.environ["TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]
FILE = "seen.json"
HEADERS = {"User-Agent": "Mozilla/5.0"}

# الافلام اللي بدك تراقبها (جزء من رابط الفيلم)
WATCH = ["avengers-doomsday", "dune-part-three"]


def get(url):
    r = requests.get(url, timeout=20, headers=HEADERS)
    r.raise_for_status()
    return r.text


def send(text):
    r = requests.post(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        data={"chat_id": CHAT_ID, "text": text},
        timeout=20,
    )
    print("ارسال:", r.status_code, r.text[:100])


# 1) دوّر على الفيلمين في الصفحة الرئيسية
soup = BeautifulSoup(get(HOME), "html.parser")
movies = {}
for a in soup.select('a[href*="/movie-details/"]'):
    href = urljoin(HOME, a["href"])
    if not any(w in href for w in WATCH):
        continue
    name = a.get("title") or a.get_text(strip=True)
    if name and (href not in movies or a.get("title")):
        movies[href] = name

print("لقيت", len(movies), "من الافلام المراقبة")
if not movies:
    print("ما لقيت الفيلمين في الصفحة الرئيسية")
    sys.exit(0)

# 2) الحالة المحفوظة
try:
    with open(FILE, "r", encoding="utf-8") as f:
        state = json.load(f)
except Exception:
    state = {}

old = state.get("movies", {}) if isinstance(state, dict) else {}
first_run = not old
new_state = dict(old)

# 3) افحص كل فيلم
for href, name in movies.items():
    try:
        page = BeautifulSoup(get(href), "html.parser")
    except Exception as e:
        print("فشل", name, e)
        continue

    times = {a["href"]: a.get_text(strip=True)
             for a in page.select('a[href*="/showtime-"]')}
    ids = set(times)
    prev = old.get(href)

    if first_run or prev is None:
        status = f"{len(ids)} موعد" if ids else "ما في مواعيد بعد"
        send(f"👀 بدأت أراقب: {name}\nالحالة: {status}\n{href}")
    else:
        prev_ids = set(prev.get("showtimes", []))
        new_ids = ids - prev_ids
        if new_ids:
            shown = [times[i] for i in sorted(new_ids)][:15]
            more = "" if len(new_ids) <= 15 else f" ... (+{len(new_ids) - 15})"
            title = "🔥 فتح الحجز" if not prev_ids else "🎟️ مواعيد جديدة"
            send(f"{title}: {name}\n{', '.join(shown)}{more}\n{href}")

    new_state[href] = {"name": name, "showtimes": sorted(ids)}
    time.sleep(1)

# 4) احفظ
with open(FILE, "w", encoding="utf-8") as f:
    json.dump({"movies": new_state}, f, ensure_ascii=False, indent=2)

print("خلص")
