import requests, json, os, sys
from urllib.parse import urljoin
from bs4 import BeautifulSoup

URL = "https://cfc.scenecinemas.com/home"
TOKEN = os.environ["TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]
FILE = "seen.json"

html = requests.get(URL, timeout=20, headers={"User-Agent": "Mozilla/5.0"}).text
soup = BeautifulSoup(html, "html.parser")

movies = {}
for a in soup.select('a[href*="/movie-details/"]'):
    name = a.get("title") or a.get_text(strip=True)
    if name:
        movies[a["href"]] = name

print("لقيت", len(movies), "فيلم")

# اقرأ الأفلام المحفوظة سابقاً
if os.path.exists(FILE):
    with open(FILE, "r", encoding="utf-8") as f:
        seen = json.load(f)
else:
    seen = None

# اول تشغيل: احفظ بدون ارسال عشان ما يرسل كل الافلام
if seen is None or isinstance(seen, list):
    seen = {}
    first_run = False
else:
    first_run = False

new = {h: n for h, n in movies.items() if h not in seen}

if not movies:
    print("ما لقيت افلام، يمكن تغيّر الموقع")
    sys.exit(0)

for href, name in new.items():
    if not first_run:
        link = urljoin(URL, href)
        text = f"🎬 فيلم جديد: {name}\n{link}"
        r = requests.post(
            f"https://api.telegram.org/bot{TOKEN}/sendMessage",
            data={"chat_id": CHAT_ID, "text": text},
            timeout=20,
        )
        print("ارسال:", name, r.status_code)
    seen[href] = name

with open(FILE, "w", encoding="utf-8") as f:
    json.dump(seen, f, ensure_ascii=False, indent=2)

print("جديد:", len(new))
