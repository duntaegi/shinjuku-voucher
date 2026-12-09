# -*- coding: utf-8 -*-
"""가게 이름의 한국어 검색용 글자를 만든다.
 1) 일본어 읽기(pykakasi) -> 한글 (야키니쿠, 이자카야 ...)
 2) 유명 체인 한국어 이름 사전 (세븐일레븐, 돈키호테 ...)
 3) 구글 번역(gtx) 결과 — 영어 이름의 한글 표기 등 (tools/ko_cache.json 에 저장)
앱은 이 글자를 자모 단위로 풀어서 비교하므로 '세'만 쳐도 '세븐...'이 나온다.
"""
import json, os, re, time, unicodedata, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, 'ko_cache.json')

KANA = {}
for line in """あ아 い이 う우 え에 お오 か카 き키 く쿠 け케 こ코 が가 ぎ기 ぐ구 げ게 ご고
さ사 し시 す스 せ세 そ소 ざ자 じ지 ず즈 ぜ제 ぞ조 た타 ち치 つ츠 て테 と토 だ다 ぢ지 づ즈 で데 ど도
な나 に니 ぬ누 ね네 の노 は하 ひ히 ふ후 へ헤 ほ호 ば바 び비 ぶ부 べ베 ぼ보 ぱ파 ぴ피 ぷ푸 ぺ페 ぽ포
ま마 み미 む무 め메 も모 や야 ゆ유 よ요 ら라 り리 る루 れ레 ろ로 わ와 を오 ゐ이 ゑ에 ゔ부
きゃ캬 きゅ큐 きょ쿄 ぎゃ갸 ぎゅ규 ぎょ교 しゃ샤 しゅ슈 しょ쇼 しぇ셰 じゃ자 じゅ주 じょ조 じぇ제
ちゃ챠 ちゅ츄 ちょ쵸 ちぇ체 にゃ냐 にゅ뉴 にょ뇨 ひゃ햐 ひゅ휴 ひょ효 びゃ뱌 びゅ뷰 びょ뵤
ぴゃ퍄 ぴゅ퓨 ぴょ표 みゃ먀 みゅ뮤 みょ묘 りゃ랴 りゅ류 りょ료 ふぁ파 ふぃ피 ふぇ페 ふぉ포
てぃ티 でぃ디 とぅ투 どぅ두 うぃ위 うぇ웨 うぉ워 つぁ차 くぁ콰 ゔぁ바 ゔぃ비 ゔぇ베 ゔぉ보""".split():
    KANA[line[:-1]] = line[-1]

def kata2hira(s):
    return ''.join(chr(ord(c) - 0x60) if 'ァ' <= c <= 'ヶ' else c for c in s)

def hira2hangul(s):
    out = []  # 글자 리스트(한글 음절은 한 글자)
    i = 0
    s = kata2hira(unicodedata.normalize('NFKC', s))
    while i < len(s):
        two, one = s[i:i + 2], s[i]
        if one in 'うお' and out and '가' <= out[-1] <= '힣' and (ord(out[-1]) - 0xac00) % 588 // 28 in ((8, 12) if one == 'お' else (8, 12, 13, 17)) and (ord(out[-1]) - 0xac00) % 28 == 0:
            i += 1; continue  # 장음 (おう, おお, ょう) 은 한국어에서 적지 않는다
        if two in KANA:
            out.append(KANA[two]); i += 2; continue
        if one in KANA:
            out.append(KANA[one]); i += 1; continue
        if one == 'っ' or one == 'ッ':
            if out and '가' <= out[-1] <= '힣' and (ord(out[-1]) - 0xac00) % 28 == 0:
                out[-1] = chr(ord(out[-1]) + 19)  # 받침 ㅅ
            i += 1; continue
        if one == 'ん':
            if out and '가' <= out[-1] <= '힣' and (ord(out[-1]) - 0xac00) % 28 == 0:
                out[-1] = chr(ord(out[-1]) + 4)  # 받침 ㄴ
            else:
                out.append('은')
            i += 1; continue
        if one in 'ー〜～-ー・　 ':
            if one in 'ー':
                pass
            elif one in '・　 ' and out and out[-1] != ' ':
                out.append(' ')
            i += 1; continue
        out.append(one.lower()); i += 1
    return ''.join(out)

_kks = None
def reading(name):
    global _kks
    if _kks is None:
        import pykakasi
        _kks = pykakasi.kakasi()
    n = unicodedata.normalize('NFKC', name)
    n = re.sub(r'[（(][^）)]*[）)]', ' ', n)  # (株) 같은 괄호 표기는 읽지 않음
    n = n.replace('店', ' ')  # 'OO점' 의 점은 읽지 않음
    parts = []
    for t in _kks.convert(n):
        parts.append(t['hira'] if re.search(r'[぀-ヿ一-鿿]', t['orig']) else t['orig'])
    return hira2hangul(''.join(parts))

BRANDS = {
    'セブン-イレブン': '세븐일레븐', 'セブンイレブン': '세븐일레븐', 'ローソン': '로손', 'ファミリーマート': '패밀리마트',
    'ミニストップ': '미니스톱', 'ドン・キホーテ': '돈키호테', 'ドンキホーテ': '돈키호테', 'マツモトキヨシ': '마츠모토키요시 마쓰모토키요시',
    'ダイソー': '다이소', 'スギ薬局': '스기약국', 'サンドラッグ': '산드럭', 'ヨドバシカメラ': '요도바시카메라',
    'ビックカメラ': '빅카메라', 'ユニクロ': '유니클로', 'ドトール': '도토루', 'スターバックス': '스타벅스', 'タリーズ': '탈리스',
    'ベローチェ': '벨로체 베로체', '松屋': '마쓰야', 'すき家': '스키야', '吉野家': '요시노야', 'マクドナルド': '맥도날드',
    'モスバーガー': '모스버거', 'ケンタッキー': '켄터키 케이에프씨', 'ガスト': '가스트', 'サイゼリヤ': '사이제리야',
    '伊勢丹': '이세탄', '丸井': '마루이', 'マルイ': '마루이', 'ルミネ': '루미네', 'イオン': '이온', 'ライフ': '라이프',
    'マルエツ': '마루에쓰', 'まいばすけっと': '마이바스켓', 'コープ': '코프', 'JINS': '진스', '紀伊國屋': '기노쿠니야',
    '紀伊国屋': '기노쿠니야', '三越': '미쓰코시', '高島屋': '다카시마야', '小田急': '오다큐', '京王': '게이오 케이오',
    'ミスタードーナツ': '미스터도넛', 'ドトールコーヒー': '도토루커피', 'ココカラファイン': '코코카라파인',
    'ウエルシア': '웰시아', 'クリエイト': '크리에이트', 'ツルハ': '츠루하', 'ヤマダ': '야마다', 'ニトリ': '니토리',
    '無印良品': '무인양품 무지', 'ユニクロ': '유니클로', 'GU': '지유', 'ABC-MART': '에이비씨마트',
    'ロッテリア': '롯데리아', 'ココイチ': '코코이치', 'カレーハウスCoCo壱番屋': '코코이치방야',
    '串カツ田中': '쿠시카쓰다나카', 'かに道楽': '카니도라쿠 게도라쿠', 'ヒグチ': '히구치',
}

def brand_ko(name):
    n = unicodedata.normalize('NFKC', name)
    return ' '.join(v for k, v in BRANDS.items() if unicodedata.normalize('NFKC', k) in n)

def load_cache():
    try:
        return json.load(open(CACHE, encoding='utf-8'))
    except Exception:
        return {}

def gtx(names, cache):
    todo = [n for n in names if n not in cache]
    for i in range(0, len(todo), 30):
        chunk = todo[i:i + 30]
        txt = '\n'.join(unicodedata.normalize('NFKC', c).replace('\n', ' ') for c in chunk)
        url = 'https://translate.googleapis.com/translate_a/single?client=gtx&sl=ja&tl=ko&dt=t'
        data = urllib.parse.urlencode({'q': txt}).encode()
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, data=data, headers={'User-Agent': 'Mozilla/5.0'}), timeout=40)
            js = json.loads(r.read().decode('utf-8'))
            out = ''.join(seg[0] for seg in js[0] if seg and seg[0]).split('\n')
            if len(out) == len(chunk):
                for c, o in zip(chunk, out):
                    cache[c] = o.strip()
            else:
                print('번역 줄 수가 달라 건너뜀:', len(out), len(chunk))
        except Exception as e:
            print('번역 실패:', e)
        time.sleep(1.2)
    return cache

def ko_key(names):
    """이름 목록 -> 같은 순서의 한국어 검색 문자열 목록"""
    cache = load_cache()
    gtx(names, cache)
    json.dump(cache, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    out = []
    for n in names:
        parts = []
        for p in (brand_ko(n), reading(n), cache.get(n, '')):
            if p and p not in parts:
                parts.append(p)
        out.append(' '.join(parts))
    return out

if __name__ == '__main__':
    for s in ['セブン-イレブン 新宿三丁目店', '和牛焼肉 土古里 新宿NOWAビル店', 'ラフィネ サブナード店', 'ミスターミニット', '居酒屋けんちゃん', 'ドン・キホーテ新宿東南口店', 'ＳＨＩＲＡＩ サブナード店']:
        print(s, '=>', brand_ko(s), '|', reading(s))
