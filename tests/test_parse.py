"""가격 인식 규칙 검사. 실행: python3 -m unittest discover tests"""
import os
import sys
import unittest
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "collector"))
import collect
import sources
from parse import parse_diaper, parse_formula, unit_price

HERE = os.path.dirname(__file__)


class Diaper(unittest.TestCase):
    def check(self, name, option, brand, line, form, stage, qty):
        p = parse_diaper(name, option)
        self.assertEqual((p["brand"], p["line"], p["form"], p["stage"], p["qty"]), (brand, line, form, stage, qty), name)

    def test_coupang_options(self):
        self.check("하기스 보송보송 밴드형 기저귀", "2단계 × 136매", "하기스", "보송보송", "밴드", 2, 136)
        self.check("OLOLA 허니잠 팬티형 낮밤 기저귀 아동용", "특대형(XL) × 352매", "올로라", "허니잠 낮밤", "팬티", 5, 352)
        self.check("엘프레리 에어씬 팬티형 기저귀", "점보형(2XL) × 80매", "엘프레리", "에어씬", "팬티", 6, 80)
        self.check("하기스 네이처 메이드 밤부 팬티형 기저귀 특점보 남아용", "7단계 × 64매", "하기스", "네이처메이드 밤부", "팬티", 7, 64)
        self.check("네이쳐러브메레 매직 소프트 핏 밴드형 기저귀 1-2단계", "신생아용(NB) × 80매", "네이쳐러브메레", "매직 소프트 핏", "밴드", 1, 80)

    def test_same_product_gets_same_name(self):
        from parse import diaper_line
        for brand, want, names in [
            ("하기스", "네이처메이드", ["하기스 2025 네이처메이드 밴드형 기저귀 남여공용", "하기스 신형 네이처메이드 밴드형 기저귀 3~4.5kg", "하기스 NEW 네이처메이드 팬티형 기저귀 여아용"]),
            ("하기스", "네이처메이드 썸머", ["하기스 네이처메이드썸머 팬티형 기저귀 7~10kg", "하기스 2025 네이처메이드 썸머 밴드형 여름슬림기저귀 남여공용"]),
            ("팸퍼스", "베이비드라이", ["팸퍼스 베이비드라이 팬티형 기저귀", "팸퍼스 베이비 드라이 일회용 기저귀 밴드형"]),
            ("팸퍼스", "에어차차 썸머", ["팸퍼스 2026 엔젤 에어차차 썸머 팬티형 기저귀 남여공용", "팸퍼스 에어차차 썸머 여름 팬티형 기저귀 9~14kg"]),
        ]:
            for name in names:
                self.assertEqual(diaper_line(name, brand), want, name)

    def test_deal_titles(self):
        for title, stage, qty in [
            ("킨도 베베가드 나이트 밴드형 기저귀 3단계 남여공용 28입 3팩", 3, 84),
            ("나비잠 매직소프트 밴드 기저귀 중형(M) 160매 4팩", 3, 160),
            ("하기스 맥스드라이 밴드형 기저귀 1단계 신생아 136입 2팩", 1, 136),
            ("하기스 맥스드라이 밴드형 기저귀 2단계 소형 공용 58P 1팩", 2, 58),
            ("하기스 네이처메이드 밤부 밴드 2단계 소형 남녀공용 174개", 2, 174),
            ("하기스 보송보송 팬티형 5단계 46매x2팩 92매", 5, 92),
            ("팸퍼스 엔젤브리즈 기저귀 5단계 2박스", 5, None),
            ("팸퍼스 2027년형 통잠팬티 기저귀 4~6단계 8팩 (총2박스) 92,790원", None, None),
        ]:
            p = parse_diaper(title)
            self.assertEqual((p["stage"], p["qty"]), (stage, qty), title)

    def test_not_baby_diapers(self):
        for name in ["디펜드 골든프렌즈 성인용 기저귀 10입 2팩", "탐사 반려동물 여아용 기저귀 30매", "외출용 기저귀가방",
                     "아몬스 수컷용 중형견 배변위생 기저귀 10매", "물놀이 수영장 방수기저귀 6팩", "베베숲 물티슈 80매", "만석닭강정"]:
            self.assertIsNone(parse_diaper(name), name)


class Formula(unittest.TestCase):
    def test_formula(self):
        for name, option, want in [
            ("압타밀 프로푸투라 듀오어드밴스 분유 1단계", "800g × 2개", ("압타밀", "프로푸트라 듀오어드밴스", 1, 1600)),
            ("일동후디스 시그니처 산양분유 1단계", "800g × 4개", ("일동후디스", "시그니처 산양", 1, 3200)),
            ("압타밀 프로누트라 분유 프레", "800g × 1개", ("압타밀", "프로누트라", 0, 800)),
            ("아이엠마더 초유 분유 1단계 800g 6캔", None, ("아이엠마더", "초유", 1, 4800)),
            ("남양유업 임페리얼드림 XO 스틱분유 3단계 14g 20입 280g 1박스", None, ("임페리얼", "드림XO 스틱", 3, 280)),
            ("힙 콤비오틱 유기농 분유 1단계 0일-6개월 800g 1개", None, ("힙", "콤비오틱 유기농", 1, 800)),
        ]:
            p = parse_formula(name, option)
            self.assertEqual((p["brand"], p["line"], p["stage"], p["qty"]), want, name)

    def test_not_formula(self):
        for name in ["서울우유 서울 전지 분유 1kg 3개", "압타민c 정제 100%정품", "휴대용 분유 케이스", "강아지 분유 300g"]:
            self.assertIsNone(parse_formula(name), name)


class Prices(unittest.TestCase):
    def test_unit_price(self):
        self.assertEqual(unit_price({"kind": "diaper", "qty": 136, "price": 27600}), 202.9)
        self.assertEqual(unit_price({"kind": "formula", "qty": 3200, "price": 153600}), 4800.0)
        self.assertIsNone(unit_price({"kind": "diaper", "qty": 1000, "price": 9900}))
        self.assertIsNone(unit_price({"kind": "diaper", "qty": None, "price": 9900}))

    def test_history_keeps_changes_only(self):
        now = datetime(2026, 12, 25, tzinfo=collect.KST)
        item = {"kind": "diaper", "key": "k", "unit": 200.0, "stage": 1, "form": "밴드"}
        h = collect.update_history({}, [item], now, "2026-12-25")
        h = collect.update_history(h, [item], now + timedelta(days=1), "2026-12-26")
        h = collect.update_history(h, [{**item, "unit": 190.0}], now + timedelta(days=2), "2026-12-27")
        self.assertEqual(h["k"], [["2026-12-25", 200.0], ["2026-12-27", 190.0]])


class Details(unittest.TestCase):
    def test_soldout_leader_is_replaced_by_checked_item(self):
        now = datetime(2026, 12, 25, tzinfo=collect.KST)
        items = [{"id": f"g{n}", "key": f"k{n}", "kind": "diaper", "stage": 1, "form": "밴드", "qty": 100,
                  "price": 20000 + n * 100, "unit": 200.0 + n} for n in range(8)]
        fresh = {"stock": True, "modified": "2026-12-24"}
        pages = {"g0": {**fresh, "price": 20000, "stock": False}, "g1": {**fresh, "price": 20100, "modified": "2026-11-01"}}
        original = sources.goodbuy_detail
        sources.goodbuy_detail = lambda i: pages.get(i) or {**fresh, "price": 20000 + int(i[1:]) * 100}
        try:
            left = collect.add_details(items, [], now, "2026-12-25")
        finally:
            sources.goodbuy_detail = original
        self.assertEqual([i["id"] for i in left], ["g2", "g3", "g4", "g5", "g6", "g7"])
        self.assertTrue(all("detail" in i for i in left[:4]))
        self.assertNotIn("detail", left[4])


    def test_unlisted_items_are_rechecked_not_lost(self):
        now = datetime(2026, 12, 25, 12, tzinfo=collect.KST)
        old = lambda n, days: {"id": f"g{n}", "key": f"k{n}", "kind": "diaper", "stage": 1, "form": "밴드", "qty": 100,
                               "price": 20000, "unit": 200.0, "checked": (now - timedelta(days=days)).isoformat()}
        def page(item_id):
            if item_id == "g2":
                raise sources.NotFound("404")
            if item_id in ("g4", "g5"):
                raise sources.SourceError("timeout")
            return {"price": 21000, "stock": item_id != "g1", "modified": "2026-12-24"}
        original, sources.goodbuy_detail = sources.goodbuy_detail, page
        try:
            left = collect.carry_over([old(9, 0)], [old(9, 1), old(1, 1), old(2, 1), old(3, 1), old(4, 1), old(5, 8)], now, "2026-12-25")
        finally:
            sources.goodbuy_detail = original
        # 9 이번에도 있음, 1 품절, 2 삭제됨, 3 판매 중(새 가격), 4 확인 실패지만 최근, 5 확인 실패에 오래됨
        self.assertEqual([(i["id"], i["price"]) for i in left], [("g9", 20000), ("g3", 21000), ("g4", 20000)])

    def test_mail_only_for_long_failures(self):
        now = datetime(2026, 12, 25, 12, tzinfo=collect.KST)
        row = lambda ok, hours: [{"ok": ok, "label": "x", "ok_at": (now - timedelta(hours=hours)).isoformat()}]
        self.assertEqual([collect.overdue(row(*a), now) for a in [(True, 0), (False, 9), (False, 30)]], [0, 0, 2])


class Pages(unittest.TestCase):
    """실제 페이지에서 잘라 둔 조각으로 화면 구조 인식을 검사한다."""
    def read(self, name):
        with open(os.path.join(HERE, "fixtures", name), encoding="utf-8") as f:
            return f.read()

    def test_goodbuy(self):
        cards = sources.parse_goodbuy_cards(self.read("goodbuy_list.html"))
        self.assertEqual([c["soldout"] for c in cards], [False, True])
        self.assertEqual((cards[0]["price"], cards[0]["list"], cards[0]["option"]), (70290, 103800, "5단계 × 144매"))

    def test_goodbuy_detail(self):
        d = sources.parse_goodbuy_detail(self.read("goodbuy_detail.html"))
        self.assertEqual((d["price"], d["low"], d["avg"], d["modified"], d["stock"]), (35660, 35660, 36240, "2026-12-24", True))
        self.assertTrue(d["buy"].startswith("https://www.coupang.com/"))


if __name__ == "__main__":
    unittest.main()
