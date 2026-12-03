import requests, json, os, sys
from urllib.parse import urljoin
from bs4 import BeautifulSoup

URL = "https://egy.voxcinemas.com/movies/whatson"
TOKEN = os.environ["TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]
FILE = "seen.json"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

# جلب الصفحة مع 3 محاولات
html = None
for i in range(3):
    try:
        html = requests.get(URL, timeout=(10, 40), headers=HEADERS).text
        break
    except Exception as e:
        print("محاولة", i + 1, "فشلت:", e)

if html is None:
    print("الموقع ما رد")
    sys.exit(0)

soup = BeautifulSoup(html, "html.parser")

movies = {}
for a in soup.select('h3 a[href*="/movies/"]'):
    name = a.get_text(strip=True)
    href = a.get("href", "")
    if name and "/movies/whatson" not in href and "/movies/comingsoon" not in href:
        movies[urljoin(URL, href)] = name

print("لقيت", len(movies), "فيلم")

if not movies:
    print("ما لقيت افلام، يمكن الموقع حاجب السيرفر او تغيّر")
    sys.exit(0)

# اقرأ الأفلام المحفوظة
seen = {}
if os.path.exists(FILE):
    with open(FILE, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
            if isinstance(data, dict):
                seen = data
        except Exception:
            pass

# لو الملف فاضي = اول تشغيل: احفظ بدون ارسال
first_run = len(seen) == 0

new = {link: name for link, name in movies.items() if link not in seen}

for link, name in new.items():
    if not first_run:
        r = requests.post(
            f"https://api.telegram.org/bot{TOKEN}/sendMessage",
            data={"chat_id": CHAT_ID, "text": f"🎬 فيلم جديد في VOX: {name}\n{link}"},
            timeout=20,
        )
        print("ارسال:", name, r.status_code)
    seen[link] = name

with open(FILE, "w", encoding="utf-8") as f:
    json.dump(seen, f, ensure_ascii=False, indent=2)

print("جديد:", len(new))
