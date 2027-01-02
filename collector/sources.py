"""가격 출처: 굿바이(goodbuy.im). 쿠팡 판매가를 매일 기록하는 가격 추적 서비스로,
robots.txt에서 일반 접근을 허용한다.

지름알림(jirum-alarm.com)은 2027년 1월 2일부터 이 수집기의 접근을 막아(403) 뺐다.
"""
import html
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (compatible; diaper-price-board/1.0)"
DELAY = 1.0  # 상대 서버에 부담을 주지 않도록 요청 사이에 쉰다
GOODBUY = "https://goodbuy.im"


class SourceError(Exception):
    pass


class NotFound(SourceError):
    """상품 페이지가 없어졌다(404, 410)."""


def fetch(url, tries=3):
    last = None
    for attempt in range(tries):
        try:
            time.sleep(DELAY if attempt == 0 else 5 * attempt)
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "ko-KR,ko"})
            with urllib.request.urlopen(req, timeout=30) as res:
                return res.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as err:
            last = err
            if err.code in (404, 410):
                raise NotFound(f"{url} -> {err}") from err
            if err.code in (401, 403):
                break  # 막힌 페이지는 다시 두드리지 않는다
        except (urllib.error.URLError, TimeoutError, OSError) as err:
            last = err
    raise SourceError(f"{url} -> {last}")


def strip_tags(text):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<!--.*?-->|<[^>]+>", "", text))).strip()


def to_won(text):
    digits = re.sub(r"[^\d]", "", text or "")
    return int(digits) if digits else None


def parse_goodbuy_cards(page):
    cards = []
    body = re.sub(r"<script.*?</script>", "", page, flags=re.S)
    for m in re.finditer(r'<a class="card" href="/product/(\d+)">(.*?)</a>', body, re.S):
        block = m.group(2)
        name = re.search(r'<div class="name">(.*?)(?:<span class="opt">(.*?)</span>)?</div>', block, re.S)
        price = re.search(r'<span class="price">([^<]*)</span>', block)
        listed = re.search(r'<span class="list-price">([^<]*)</span>', block)
        if not name or not price:
            continue
        cards.append({
            "id": "g" + m.group(1), "name": strip_tags(name.group(1)),
            "option": re.sub(r"^-\s*", "", strip_tags(name.group(2) or "")),
            "price": to_won(price.group(1)), "list": to_won(listed.group(1)) if listed else None,
            "soldout": "soldout" in block, "mall": "쿠팡",
            "url": f"{GOODBUY}/product/{m.group(1)}",
        })
    return cards


def goodbuy_pages(path, max_pages):
    """빈 페이지가 나올 때까지 넘긴다. 첫 페이지부터 비면 화면 구조가 바뀐 것이다."""
    out = []
    for page in range(max_pages):
        cards = parse_goodbuy_cards(fetch(f"{GOODBUY}{path}&page={page}"))
        if not cards:
            break
        out += cards
    return out


def parse_goodbuy_detail(page):
    """상품 상세: 쿠팡 바로가기, 역대 최저가, 평균가, 마지막 확인 시각."""
    out = {}
    for raw in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', page, re.S):
        try:
            data = json.loads(raw)
        except ValueError:
            continue
        if data.get("@type") == "Product":
            offer = (data.get("offers", {}).get("offers") or [{}])[0]
            out["price"] = offer.get("price")
            out["buy"] = offer.get("url")
            out["stock"] = "InStock" in str(offer.get("availability"))
            m = re.search(r"역대 최저가 ₩([\d,]+)", data.get("description", ""))
            out["low"] = to_won(m.group(1)) if m else None
            m = re.search(r"평균가 ₩([\d,]+)", data.get("description", ""))
            out["avg"] = to_won(m.group(1)) if m else None
        elif data.get("@type") == "WebPage":
            out["modified"] = (data.get("dateModified") or "")[:10]
            m = re.search(r"(\d+)일간 \d+회 관측", data.get("description", ""))
            out["days"] = int(m.group(1)) if m else None
    if not re.match(r"https://(www|link)\.coupang\.com/", out.get("buy") or ""):
        out["buy"] = None
    return out


def goodbuy_detail(item_id):
    return parse_goodbuy_detail(fetch(f"{GOODBUY}/product/{item_id[1:]}"))
