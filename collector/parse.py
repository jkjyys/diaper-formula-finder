"""상품 이름과 구성 글자에서 브랜드, 단계, 매수, 용량을 읽어 내는 규칙 모음.

확실하게 읽을 수 없는 상품은 억지로 추측하지 않고 None을 돌려준다.
잘못 읽은 값이 최저가 1위로 올라오는 것이 가장 나쁜 결과이기 때문이다.
"""
import re

DIAPER_BRANDS = [
    # (표시 이름, 이름에서 찾을 글자들)
    ("하기스", ["하기스"]), ("팸퍼스", ["팸퍼스"]), ("마미포코", ["마미포코"]),
    ("보솜이", ["보솜이"]), ("나비잠", ["나비잠"]), ("킨도", ["킨도"]),
    ("페넬로페", ["페넬로페"]), ("슈퍼대디", ["슈퍼대디"]), ("쿠잉", ["쿠잉", "cooing"]),
    ("군 플러스", ["군 플러스", "군플러스", "군 기저귀", "군 엑스트라", "군 "]),
    ("네이쳐러브메레", ["네이쳐러브메레", "네이처러브메레"]),
    ("스너글스", ["스너글스"]), ("카이야", ["카이야"]), ("로맘스", ["로맘스"]),
    ("그린핑거", ["그린핑거"]), ("베피스", ["베피스"]), ("모모래빗", ["모모래빗"]),
    ("올로라", ["olola", "올로라"]), ("대디베이비", ["대디베이비"]),
    ("라스칼", ["라스칼"]), ("엘프레리", ["엘프레리"]), ("리베로", ["리베로"]),
    ("굿나이트", ["굿나이트"]), ("밤보네이처", ["밤보네이처", "밤보 네이처", "밤보"]), ("메리즈", ["메리즈"]),
    ("에코제네시스", ["에코제네시스"]), ("무니", ["무니"]), ("코멧", ["코멧"]),
]
FORMULA_BRANDS = [
    ("압타밀", ["압타밀", "aptamil"]), ("힙", ["힙 ", "힙분유", "hipp"]),
    ("앱솔루트", ["앱솔루트"]), ("아이엠마더", ["아이엠마더"]),
    ("임페리얼", ["임페리얼"]), ("위드맘", ["위드맘"]), ("아기사랑수", ["아기사랑수", "아기사랑 수"]),
    ("트루맘", ["트루맘"]), ("일동후디스", ["일동후디스", "후디스"]), ("노발락", ["노발락"]),
    ("씨밀락", ["씨밀락", "시밀락"]), ("엔파밀", ["엔파밀"]), ("네슬레 난", ["네슬레 난", "nan "]),
    ("홀레", ["홀레"]), ("카브리타", ["카브리타", "kabrita"]), ("베바", ["베바"]),
    ("유기농궁", ["유기농궁"]), ("퓨어락", ["퓨어락"]), ("네이처원", ["네이처원", "네이쳐원"]),
    ("버브스", ["버브스", "bubs"]), ("a2", ["a2 "]), ("일루마", ["일루마"]), ("에이투밀크", ["에이투밀크"]), ("루비락", ["루비락"]),
]

DIAPER_EXCLUDE = re.compile(
    r"성인|디펜드|어르신|요실금|반려|애견|강아지|고양이|애완|배변|수컷|암컷|매너벨트|가방|파우치|물놀이|수영|아쿠아|"
    r"방수요|매트|천기저귀|천 기저귀|면기저귀|패드|라이너|인형|휴지통|쓰레기통|크림|갈이대|교환대|물티슈|"
    r"정리함|트롤리|수납|커버|케이크|키링|스티커|비닐|봉투|참사랑|굿케어|금비|포이즈|실버|환자|"
    r"훈련|트레이닝|배변팬티|샘플|체험|티슈|로션|베베숲|연습|바스켓|보관|벨트형 속")
FORMULA_EXCLUDE = re.compile(
    r"전지\s*분유|탈지|전지분|강아지|고양이|펫|반려|애견|애묘|포트|케이스|제조기|젖병|스푼|쉐이커|보관|컨테이너|"
    r"디스펜서|통\s*분유통|분유통|워머|액상|성인|단백질\s*(?:보충|쉐이크|파우더)|프로틴|간식|과자|빵|쿠키|라떼|"
    r"소분|저장|정수|가습|세척|가방|집게|로션|크림|마스크|앰플|정제|이유식|시리얼|서울우유|물티슈|비타민|유산균|락토핏|"
    r"장난감|인형|어린이\s*음료|킨더밀쉬\s*음료|커피|초콜릿|아이스크림|키 ?케이스|두유|우유 ")

SIZE_CODES = [
    (r"(?<![A-Z0-9])(?:5XL|XXXXXL)(?![A-Z])", 9), (r"(?<![A-Z0-9])(?:4XL|XXXXL)(?![A-Z])", 8),
    (r"(?<![A-Z0-9])(?:3XL|XXXL)(?![A-Z])", 7), (r"(?<![A-Z0-9])(?:2XL|XXL)(?![A-Z])", 6),
    (r"(?<![A-Z0-9])XL(?![A-Z])", 5), (r"(?<![A-Z0-9])NB(?![A-Z])", 1),
    (r"(?<![A-Z0-9])L(?![A-Z])", 4), (r"(?<![A-Z0-9])M(?![A-Z])", 3), (r"(?<![A-Z0-9])S(?![A-Z])", 2),
]
SIZE_WORDS = [  # 긴 말부터 확인해야 특대형이 대형으로 읽히지 않는다
    ("초특점보", 8), ("특점보", 7), ("초점보", 7), ("점보", 6), ("초특대", 7), ("특대", 5),
    ("대형", 4), ("중형", 3), ("소형", 2), ("신생아", 1),
]


def squeeze(text):
    return re.sub(r"\s+", " ", text or "").strip()


def find_brand(name, table):
    """이름에서 가장 앞에 나오는 브랜드. 힙, 군처럼 짧은 이름은 낱말 첫머리일 때만 인정한다."""
    low = name.lower() + " "
    best = None
    for label, keys in table:
        for key in keys:
            m = re.search(r"(?<![0-9a-z가-힣])" + re.escape(key), low)
            if m and (best is None or m.start() < best[0]):
                best = (m.start(), label)
    return best[1] if best else None


def diaper_stage(option, name):
    """구성 글자를 먼저 믿고, 없으면 상품 이름에서 찾는다. 1~2단계 같은 묶음 표기는 버린다."""
    for text in (option or "", name or ""):
        if re.search(r"\d\s*[~\-,/]\s*\d\s*단계", text) and text is not option:
            return None
        found = {int(x) for x in re.findall(r"(?<!\d)(\d)\s*단계", text)}
        found |= {int(x) for x in re.findall(r"STEP\s*(\d)", text, re.I)}
        if len(found) == 1:
            stage = found.pop()
            return stage if 1 <= stage <= 9 else None
        if len(found) > 1:
            return None
        for pattern, stage in SIZE_CODES:
            if re.search(pattern, text):
                return stage
        for word, stage in SIZE_WORDS:
            if word in text:
                return stage
    return None


def diaper_form(name):
    if "일자" in name:
        return "일자형"
    band, pants = "밴드" in name, "팬티" in name
    if band and pants:
        return None
    return "밴드" if band else "팬티" if pants else None


def gender(name):
    if re.search(r"공용|남녀|남여", name):
        return "공용"
    if "여아" in name:
        return "여아용"
    if "남아" in name:
        return "남아용"
    return ""


def option_count(option):
    """굿바이 구성 글자(예: 5단계 × 204매)에서 총 매수. 매 × 팩이면 곱한다."""
    m = re.search(r"([\d,]+)\s*(?:매|개입|장|입|p)(?![a-z가-힣])", option or "", re.I)
    if not m:
        return None
    count = int(m.group(1).replace(",", ""))
    tail = option[m.end():]
    m2 = re.search(r"×\s*(\d+)\s*(?:개|팩|세트|박스)", tail)
    return count * int(m2.group(1)) if m2 else count


def title_count(title):
    """핫딜 제목의 매수. (총 매수, 확인이 필요한지)를 돌려준다.

    28입 3팩은 84매지만 160매 4팩은 총 160매라는 뜻으로 쓰인다. 한 팩은 보통 70매를
    넘지 않으므로 70매 이상이면 총 매수로 보고, 헷갈리는 표기는 확인 필요로 표시한다.
    """
    t = squeeze(title)
    m = re.search(r"총\s*([\d,]+)\s*(?:매|개|장|입|p)", t, re.I)
    if m:
        return int(m.group(1).replace(",", "")), False
    counts = re.findall(r"(?<![\d.])([\d,]+)\s*(?:매입|매|개입|입|장|p)(?![a-z가-힣])", t, re.I)
    if len(set(counts)) == 2:
        # 46매x2팩 92매처럼 한 팩 매수와 총 매수를 함께 적은 경우
        a, b = sorted(int(x.replace(",", "")) for x in set(counts))
        if any(a * int(n) == b for n in re.findall(r"(\d+)\s*팩", t)):
            return b, False
    if not counts:
        # 하기스 밴드 2단계 174개처럼 매 대신 개로 적은 경우
        pieces = re.findall(r"(?<!\d)(\d{2,4})\s*개(?!월|입)", t)
        if len(pieces) == 1 and int(pieces[0]) >= 20 and not re.search(r"팩|박스|세트", t):
            return int(pieces[0]), True
    if len(set(counts)) != 1:
        return None, False
    count = int(counts[0].replace(",", ""))
    packs = [int(x) for x in re.findall(r"(\d+)\s*(?:팩|개(?!입|월)|세트)", t)]
    boxes = [int(x) for x in re.findall(r"(\d+)\s*박스", t)]
    mult = (packs[-1] if packs else 1)
    if boxes and boxes[-1] > 1:
        return None, False  # 박스당 매수가 제목마다 달라 믿을 수 없다
    if mult <= 1:
        return count, False
    if count >= 70:
        return count, True
    return count * mult, count > 40


_LINE_NOISE = re.compile(
    r"[\d.]*\s*[~\-]?\s*[\d.]+\s*kg\s*~?(?:이하|이상)?|\+.*$|[\d,]+\s*원.*$|\d+\s*매\s*x\s*\d+\s*팩|\d+박스딜|골라담기|총\s*\d+\s*박스|"
    r"\b(?:19|20)\d\d(?:년형?)?|\d\d년형?|\bNEW\b|(?<![가-힣])뉴(?=\s)|남여\s*공용|남녀\s*공용|아동\s*공용|공용|남아용?|여아용?|"
    r"유아용|아동용|어린이용?|키즈|아기용|신형|(?<![가-힣])신(?=\s)|OUTLET|일회용|여름용?(?![가-힣])|슬림(?=\s*$)|대용량|테이프형|(?<=\s)베이비(?=\s)|아기(?!상어)|유아|신생아용?|기저귀|밴드형?|팬티형?|일자형?|초특점보형?|특점보형?|점보형?|초특대형?|특대형?|"
    r"대형|중형|소형|\d\s*[~\-]\s*\d\s*단계|\d\s*단계|STEP\s*\d|\((?:[2-5]?X*L|NB|S|M)\)|"
    r"(?<![A-Za-z])(?:[2-5]XL|X{2,5}L|XL|NB|[SML])(?![A-Za-z])|"
    r"[\d,]+\s*(?:매입|매|개입|입|장|팩|박스|개|세트|p)(?![a-z가-힣])|총\s|무료배송|[()\[\]+,]|여름슬림", re.I)


def diaper_line(name, brand):
    text = re.sub(r"베이비\s+드라이", "베이비드라이", name)
    text = re.sub(r"(?<=[가-힣])썸머", " 썸머", text)
    for label, keys in DIAPER_BRANDS:
        if label == brand:
            for key in keys:
                text = re.sub(re.escape(key.strip()), " ", text, count=1, flags=re.I)
    text = squeeze(_LINE_NOISE.sub(" ", text))
    text = text.replace("네이처 메이드", "네이처메이드").replace("네이처메이드밤부", "네이처메이드 밤부")
    text = text.replace("울트라씬듀얼핏", "울트라씬 듀얼핏").replace("엔젤 브리즈", "엔젤브리즈")
    if brand is None:
        text = re.sub(r"^NEW\s+", "", text, flags=re.I).partition(" ")[2]
    text = text.replace("오 슬림", "오슬림").replace("드라이에어", "드라이 에어").replace("에코 컴포트핏", "에코컴포트핏")
    text = re.sub(r"^엔젤 에어차차", "에어차차", text)
    return text.strip(" -/·") or "일반"


def parse_diaper(name, option=None):
    name = squeeze(name)
    if DIAPER_EXCLUDE.search(name):
        return None
    brand = find_brand(name, DIAPER_BRANDS)
    if "기저귀" not in name and not (brand and re.search(r"밴드|팬티|일자", name)):
        return None
    if option is None:
        count, check = title_count(name)
    else:
        count, check = option_count(option), False
    return {
        "kind": "diaper", "brand": brand or re.sub(r"^NEW\s+", "", name, flags=re.I).split(" ")[0], "line": diaper_line(name, brand),
        "form": diaper_form(name), "stage": diaper_stage(option, name),
        "gender": gender(name), "qty": count, "check": check,
    }


# ---------------------------------------------------------------- 분유
def formula_stage(name):
    if re.search(r"\d\s*[~\-,/]\s*\d\s*단계|\d단계\s*,", name):
        return None
    found = {int(x) for x in re.findall(r"(?<!\d)(\d)\s*단계", name)}
    if len(found) == 1:
        stage = found.pop()
        return stage if 0 < stage <= 5 else None
    if found:
        return None
    if re.search(r"프레(?![가-힣])|\bpre\b", name, re.I):
        return 0
    if re.search(r"100일|0\s*[~\-]\s*6개월|초유", name):
        return 1
    if re.search(r"6\s*[~\-]\s*12개월", name):
        return 2
    if re.search(r"12\s*[~\-]\s*24개월", name):
        return 3
    return None


def formula_grams(text, is_title):
    """(한 통 무게, 통 수). 스틱처럼 무게를 알 수 없으면 (None, None)."""
    t = squeeze(text)
    m = re.search(r"(?<![\d.])([\d.,]+)\s*(kg|g)(?![a-z])", t, re.I)
    if not m:
        return None, None
    grams = float(m.group(1).replace(",", "")) * (1000 if m.group(2).lower() == "kg" else 1)
    tail = t[m.end():] if not is_title else t[:m.start()] + " " + t[m.end():]
    cans = 1
    if is_title:
        nums = [int(x) for x in re.findall(r"(?<!\d)(\d+)\s*(?:캔|통|개(?!월|입)|팩)", tail)]
        sticks = re.search(r"(\d+)\s*(?:입|포|개입|스틱)", tail)
        if grams < 100 and sticks:
            grams *= int(sticks.group(1))
        if len(nums) > 1:
            return None, None
        cans = nums[0] if nums else 1
        if re.search(r"\d\s*박스", tail) and not nums and not re.search(r"(?<!\d)1\s*박스", tail):
            return None, None
        if grams < 100:
            return None, None
    else:
        for n in re.findall(r"×\s*(\d+)\s*(?:개입|개|캔|통|포|박스|세트)", tail):
            cans *= int(n)
        if grams < 100:
            grams, cans = grams * cans, 1
    return (int(grams), cans) if 100 <= grams <= 3000 and 1 <= cans <= 24 else (None, None)


def formula_type(name):
    if re.search(r"노발락|센서티브|센시티브|콤포트|컴포트|무유당|락토프리|소이|HA\b|\bAR\b|\bAC\b|\bAD\b|\bIT\b|펩티|페프티|알레르기|이른둥이|미숙아|닥터|알레기", name, re.I):
        return "특수"
    return "산양" if re.search(r"산양|카브리타|goat|염소", name, re.I) else "일반"


def formula_edition(name):
    if re.search(r"독일|내수용", name):
        return "독일 내수용"
    if re.search(r"직구|해외|호주|영국|뉴질랜드|네덜란드|프랑스", name):
        return "해외"
    if re.search(r"국내\s*정식|정식\s*수입|한국\s*공식", name):
        return "국내 정식"
    return ""


_F_NOISE = re.compile(
    r"\d+\s*[~\-]\s*\d+\s*개월|\d+\s*일\s*[~\-]\s*\d+\s*개월|\d+\s*개월|\d\s*단계|[\d.,]+\s*k?g(?![a-z])|"
    r"\d+\s*(?:캔|통|개입|개|입|팩|박스|포)(?!월)|남양유업|매일유업|매일(?=\s)|일동후디스|유한건강생활|뉴오리진|롯데웰푸드|파스퇴르|남양|분유|캔(?=\s|$)|조제유|조제식|"
    r"아기용|[()\[\]+,~]|프레(?![가-힣])|\bpre\b|독일|내수용|직구|해외|국내\s*정식|한국\s*공식|초유단백질로 다시 태어난|엄마의 선물|HMO", re.I)


def formula_line(name, brand):
    text = name
    for label, keys in FORMULA_BRANDS:
        if label == brand:
            for key in keys:
                text = re.sub(re.escape(key.strip()), " ", text, count=1, flags=re.I)
    text = re.sub(r"프로푸[투트]라", "프로푸트라", text)
    text = re.sub(r"드림\s*XO|XO\s*드림", "드림XO", text, flags=re.I)
    text = re.sub(r"첫\s*100일", "첫 100일", text)
    text = squeeze(_F_NOISE.sub(" ", text)).strip(" -/·")
    if brand == "압타밀" and text.startswith("프로푸트라") and "킨더" not in text:
        text = "프로푸트라 듀오어드밴스"
    if brand is None:
        text = text.partition(" ")[2]
    if brand == "힙" and "콤비오틱" in text:
        text = "콤비오틱 유기농" + (" 무전분" if "무전분" in text else "")
    return text or "일반"


def parse_formula(name, option=None):
    name = squeeze(name)
    if FORMULA_EXCLUDE.search(name):
        return None
    brand = find_brand(name, FORMULA_BRANDS)
    if "분유" not in name and not (brand and re.search(r"단계|프레|\d+\s*g", name)):
        return None
    # 모르는 브랜드는 목록을 어지럽히므로 아기 분유라는 단서가 있을 때만 받는다
    if not brand and not re.search(r"\d\s*단계|조제", name):
        return None
    grams, cans = formula_grams(option if option is not None else name, option is None)
    if grams is None and option is not None:
        grams, cans = formula_grams(name, True)
    return {
        "kind": "formula", "brand": brand or name.split(" ")[0], "line": formula_line(name, brand),
        "stage": formula_stage(name), "type": formula_type(name), "edition": formula_edition(name),
        "stick": bool(re.search(r"스틱", name)), "grams": grams, "cans": cans,
        "qty": grams * cans if grams else None, "check": False,
    }


def unit_price(item):
    """기저귀는 1매당, 분유는 100g당. 터무니없는 값은 잘못 읽은 것이므로 버린다."""
    if not item.get("qty") or not item.get("price"):
        return None
    if item["kind"] == "diaper":
        value, low, high = item["price"] / item["qty"], 90, 2500
    else:
        value, low, high = item["price"] / item["qty"] * 100, 1200, 15000
    return round(value, 1) if low <= value <= high else None
