"""기저귀와 분유 가격을 모아 site/data/prices.json 과 history.json 을 만든다.

실행: python3 collector/collect.py
한 출처가 실패해도 다른 출처는 갱신하고, 실패한 출처는 직전 가격을 유지한 채
화면에 확인 시각이 오래됐다고 표시되게 한다.
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import sources
from parse import parse_diaper, parse_formula, unit_price

KST = timezone(timedelta(hours=9))
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site", "data")

GOODBUY_DIAPER = [("/category/baby?c=525865", 12), ("/category/baby?c=525866", 26)]  # 밴드형, 팬티형
GOODBUY_FORMULA = [("/category/baby?c=221995", 3)] + [
    (f"/search?q={sources.urllib.parse.quote(q)}", pages) for q, pages in [
        ("분유", 6), ("압타밀 분유", 3), ("힙 분유", 2), ("앱솔루트 분유", 3), ("아이엠마더", 2),
        ("임페리얼 분유", 2), ("위드맘 분유", 2), ("아기사랑수", 2), ("산양분유", 2)]]
JIRUM_WORDS = ["기저귀", "하기스 기저귀", "팸퍼스 기저귀", "마미포코", "보솜이", "나비잠", "킨도 기저귀", "페넬로페",
               "분유", "압타밀", "힙 분유", "앱솔루트 분유", "아이엠마더", "임페리얼 분유", "위드맘", "산양분유"]
DEAL_DAYS = 14        # 이보다 오래된 핫딜은 목록에서 뺀다
RANK_DEAL_DAYS = 3    # 가격 순위에는 최근 핫딜만 넣는다
KEEP_DAYS = 3         # 출처가 실패했을 때 직전 가격을 유지하는 기간
DETAIL_TOP = 4        # 단계와 형태마다 상위 몇 개를 상세 확인할지
DETAIL_ROUNDS = 6     # 품절 상품을 빼고 다음 상품을 확인하는 최대 횟수
HISTORY_DAYS = 120


def load(name, default):
    try:
        with open(os.path.join(DATA, name), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save(name, value):
    os.makedirs(DATA, exist_ok=True)
    path = os.path.join(DATA, name)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(value, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(path + ".tmp", path)


def group_key(item):
    if item["kind"] == "diaper":
        return "|".join(["d", item["brand"], item["line"], item["form"] or "", str(item["stage"])])
    return "|".join(["f", item["brand"], item["line"], item["edition"], str(item["stage"])])


def build(raw, parsed, now, source):
    item = {**parsed, "id": raw["id"], "name": raw["name"], "price": raw["price"], "mall": raw["mall"],
            "url": raw["url"], "src": source, "checked": now.isoformat(timespec="minutes")}
    if raw.get("list") and raw["list"] > raw["price"]:
        item["list"] = raw["list"]
    if raw.get("posted"):
        item["posted"] = raw["posted"]
    item["unit"] = unit_price(item)
    item["key"] = group_key(item)
    return item


def collect_goodbuy(kind, now):
    pages = GOODBUY_DIAPER if kind == "diaper" else GOODBUY_FORMULA
    parse = parse_diaper if kind == "diaper" else parse_formula
    items = {}
    for path, limit in pages:
        for raw in sources.goodbuy_pages(path, limit):
            if raw["soldout"] or not raw["price"]:
                continue
            parsed = parse(raw["name"], raw["option"])
            if not parsed:
                continue
            item = build(raw, parsed, now, "굿바이")
            if item["unit"] and item["stage"] is not None and (kind == "formula" or item["form"]):
                items[item["id"]] = item
    return list(items.values())


def collect_jirum(now):
    items, limit = {}, now - timedelta(days=DEAL_DAYS)
    for word in JIRUM_WORDS:
        for raw in sources.jirum_search(word):
            posted = datetime.fromisoformat(raw["posted"].replace("Z", "+00:00"))
            if posted < limit:
                continue
            parsed = parse_diaper(raw["name"]) or parse_formula(raw["name"])
            if parsed:
                items[raw["id"]] = build(raw, parsed, now, "지름알림")
    return list(items.values())


def dedupe(items):
    """같은 제품, 같은 구성, 같은 가격이 여러 번 등록된 경우 상세를 확인한 하나만 남긴다."""
    best = {}
    for item in items:
        if not item["unit"]:
            best[item["id"]] = item
            continue
        same = (item["key"], item["qty"], item.get("cans"), item["price"], item["mall"], item.get("gender"))
        if same not in best or ("detail" in item and "detail" not in best[same]):
            best[same] = item
    return list(best.values())


def rankable(item, now):
    if not item["unit"] or item["stage"] is None or (item["kind"] == "diaper" and not item["form"]):
        return False
    if item.get("posted"):
        posted = datetime.fromisoformat(item["posted"].replace("Z", "+00:00"))
        return now - posted <= timedelta(days=RANK_DEAL_DAYS)
    return True


def pick_targets(items, done):
    """단계와 형태마다 가장 싼 제품 DETAIL_TOP개의 대표 상품 중 아직 확인하지 않은 것."""
    slots, targets = {}, []
    for item in sorted(items, key=lambda i: i["unit"]):
        seen = slots.setdefault((item["kind"], item["stage"], item.get("form") or item.get("type")), set())
        if item["key"] in seen or len(seen) >= DETAIL_TOP:
            continue
        seen.add(item["key"])
        if item["id"] not in done:
            targets.append(item)
    return targets


def apply_detail(item, found, now, today):
    """상세 페이지 내용을 붙인다. 품절이거나 일주일 넘게 갱신되지 않았으면 False."""
    if not found.get("price") or found.get("stock") is False:
        return False
    if found.get("modified") and found["modified"] < (now - timedelta(days=7)).strftime("%Y-%m-%d"):
        return False
    item["price"] = found["price"]
    item["unit"] = unit_price(item)
    if item.get("list") and item["list"] <= item["price"]:
        del item["list"]
    for name in ("buy", "low", "avg", "days"):
        if found.get(name):
            item[name] = found[name]
    item["detail"] = today
    return bool(item["unit"])


def add_details(items, previous, now, today):
    """순위 상위 상품은 상세 페이지를 열어 가격을 한 번 더 확인하고 쿠팡 주소와 역대 최저가를 붙인다.

    싼 순서로 줄을 세우면 품절되거나 오래된 가격이 맨 위로 오기 쉽다. 그런 상품을 빼면
    다음 상품이 올라오므로, 상위권이 모두 확인된 상품으로 채워질 때까지 되풀이한다.
    """
    old = {i["id"]: i for i in previous if i.get("detail")}
    done, dropped, failures = set(), 0, 0
    for _ in range(DETAIL_ROUNDS):
        targets = pick_targets(items, done)
        if not targets or failures >= 5:
            break
        for item in targets:
            done.add(item["id"])
            try:
                found = sources.goodbuy_detail(item["id"])
            except sources.SourceError as err:
                print("상세 확인 실패:", err)
                failures += 1
                if failures >= 5:
                    print("실패가 많아 상세 확인을 중단합니다")
                    break
                continue
            if not apply_detail(item, found, now, today):
                item["drop"] = True
                dropped += 1
        items = [i for i in items if not i.get("drop")]
    # 이번에 상세를 보지 않은 상품은 예전에 확인한 쿠팡 주소와 가격 기록을 이어서 쓴다
    for item in items:
        cached = old.get(item["id"])
        if cached and "detail" not in item:
            for name in ("buy", "low", "avg", "days", "detail"):
                if cached.get(name):
                    item[name] = cached[name]
            if item.get("low"):
                item["low"] = min(item["low"], item["price"])
    print(f"상세 확인 {len(done)}개, 품절이나 오래된 가격으로 제외 {dropped}개")
    return items


def update_history(history, items, now, today):
    """묶음(브랜드, 라인, 단계)별 그날의 최저 단가. 값이 바뀐 날만 적어 파일을 작게 유지한다."""
    best = {}
    for item in items:
        if rankable(item, now) and (item["key"] not in best or item["unit"] < best[item["key"]]):
            best[item["key"]] = item["unit"]
    limit = (now - timedelta(days=HISTORY_DAYS)).strftime("%Y-%m-%d")
    for key, unit in best.items():
        rows = history.setdefault(key, [])
        if rows and rows[-1][0] == today:
            rows[-1][1] = min(rows[-1][1], unit)
        elif not rows or rows[-1][1] != unit:
            rows.append([today, unit])
        # 기준일 이전 기록은 마지막 하나만 남겨야 그래프의 시작 값이 유지된다
        while len(rows) > 1 and rows[1][0] <= limit:
            rows.pop(0)
    for key in [k for k in history if k not in best and history[k][-1][0] < limit]:
        del history[key]
    return history


def main():
    now = datetime.now(KST)
    today = now.strftime("%Y-%m-%d")
    before = load("prices.json", {"items": [], "sources": []})
    old_status = {s["id"]: s for s in before["sources"]}
    jobs = [
        ("goodbuy-diaper", "굿바이 (쿠팡 기저귀)", lambda: collect_goodbuy("diaper", now)),
        ("goodbuy-formula", "굿바이 (쿠팡 분유)", lambda: collect_goodbuy("formula", now)),
        ("jirum", "지름알림 (여러 쇼핑몰 핫딜)", lambda: collect_jirum(now)),
    ]
    # 서로 다른 사이트인 지름알림만 동시에 돌린다. 같은 사이트에 겹쳐 요청하지는 않는다.
    pool = ThreadPoolExecutor(max_workers=1)
    jirum = pool.submit(jobs[2][2])
    jobs[2] = (jobs[2][0], jobs[2][1], jirum.result)
    items, status, failed = [], [], []
    for sid, label, job in jobs:
        prev = [i for i in before["items"] if i.get("job") == sid]
        error = None
        try:
            fresh = job()
            # 갑자기 절반 아래로 줄면 사이트 구조가 바뀐 것으로 보고 직전 가격을 지킨다
            if not fresh or (sid != "jirum" and len(fresh) < len(prev) * 0.5):
                error = f"수집 결과가 비정상적으로 적음 ({len(fresh)}개, 직전 {len(prev)}개)"
        except Exception as err:  # 한 출처의 문제로 전체가 멈추면 안 된다
            error = f"{type(err).__name__}: {err}"
        if error:
            print(f"[실패] {label}: {error}")
            failed.append(sid)
            limit = (now - timedelta(days=KEEP_DAYS)).isoformat()
            fresh = [i for i in prev if i["checked"] >= limit]
        elif sid != "jirum":
            fresh = add_details(fresh, prev, now, today)
        for item in fresh:
            item["job"] = sid
        items += fresh
        ok_at = old_status.get(sid, {}).get("ok_at") if error else now.isoformat(timespec="minutes")
        status.append({"id": sid, "label": label, "ok": not error, "ok_at": ok_at, "count": len(dedupe(fresh))})
        print(f"{label}: {len(fresh)}개")
    items = dedupe(items)
    for item in items:
        item["rank"] = rankable(item, now)
    if len(failed) == len(jobs):
        print("모든 출처가 실패해 기존 파일을 그대로 둡니다")
        return 1
    save("history.json", update_history(load("history.json", {}), items, now, today))
    save("prices.json", {"updated": now.isoformat(timespec="minutes"), "sources": status, "items": items})
    print(f"저장 완료: 전체 {len(items)}개, 순위 대상 {sum(i['rank'] for i in items)}개")
    return 2 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
