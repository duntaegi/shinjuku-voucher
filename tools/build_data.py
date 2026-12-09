# -*- coding: utf-8 -*-
"""신주쿠구 商店街ハッピー商品券 取扱店 데이터 갱신.
공식 사이트 지도가 쓰는 XML을 내려받아 ../data.js 로 만든다.
실행: python tools/build_data.py  
"""
import sys, json, datetime, html, re, urllib.request, xml.etree.ElementTree as ET, os

URL = 'https://shinjuku-happy.jp/shop_map_xml/?mapall'
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'data.js')

# 업종 -> (그룹 번호, 한국어)
# 0 식당 / 1 카페·빵 / 2 술집 / 3 장보기 / 4 쇼핑 / 5 미용·서비스
IND = {
 '和食・大衆食堂': (0, '일식·대중식당'), '中華料理・韓国料理': (0, '중식·한식'), '洋食・レストラン': (0, '양식·레스토랑'),
 'フレンチ・イタリアン': (0, '프렌치·이탈리안'), '寿司': (0, '초밥'), 'その他飲食店': (0, '기타 음식점'),
 'そば・うどん': (0, '소바·우동'), '焼肉・鉄板焼': (0, '야키니쿠·철판구이'), 'カレー・エスニック料理': (0, '카레·에스닉'),
 'ラーメン': (0, '라멘'),
 '喫茶店・カフェ': (1, '카페'), 'パン・サンドイッチ販売': (1, '빵·샌드위치'),
 '居酒屋・ダイニングバー': (2, '이자카야·다이닝바'), 'バー・スナック・パブ': (2, '바·스낵·펍'),
 'スーパーマーケット': (3, '슈퍼마켓'), 'コンビニエンスストア': (3, '편의점'), 'ドラッグストア': (3, '드럭스토어'),
 '食料品販売': (3, '식료품'), '酒店': (3, '주류 판매'), '米穀店': (3, '쌀 가게'),
 '百貨店・商業施設': (4, '백화점·상업시설'), '婦人服販売': (4, '여성복'), '紳士服販売': (4, '남성복'),
 '衣料品・寝具販売': (4, '의류·침구'), '靴・バッグ販売': (4, '신발·가방'), 'スポーツ用品店': (4, '스포츠 용품'),
 '家電販売': (4, '가전'), '日用雑貨販売': (4, '일용 잡화'), '文具店': (4, '문구점'), '書店': (4, '서점'),
 '化粧品販売': (4, '화장품'), '眼鏡・コンタクトレンズ販売': (4, '안경·콘택트렌즈'),
 'カメラ・写真用品販売': (4, '카메라·사진 용품'), 'ゲーム・おもちゃ・娯楽用品': (4, '게임·장난감'),
 '時計販売': (4, '시계'), '生花・植木販売': (4, '꽃·화분'), 'その他小売店': (4, '기타 소매점'),
 '理容業・美容業': (5, '미용실·이발소'), 'エステ・リラクゼーション': (5, '에스테·릴랙세이션'),
 '整体・ボディケア': (5, '정체·바디케어'), '鍼灸・あん摩マッサージ': (5, '침구·마사지'),
 'クリーニング店': (5, '세탁소'), '銭湯・サウナ': (5, '대중목욕탕·사우나'), 'ホテル・旅館': (5, '호텔·료칸'),
 'カルチャー教室': (5, '문화 교실'), 'その他サービス業': (5, '기타 서비스'), 'その他の業種': (5, '기타'),
}
# 공식 좌표가 명백히 틀린 곳(신주쿠구 밖) 수동 보정
FIX = {'マルス百貨店': (35.70130, 139.69960)}

def clean(t):
    """전각 영문·숫자·기호를 반각으로, 전각 공백은 보통 공백으로 (글자 사이가 벌어져 보이는 것 방지)"""
    t = html.unescape(t)
    t = ''.join(chr(ord(c) - 0xFEE0) if '！' <= c <= '～' else c for c in t)
    t = t.replace('　', ' ')
    return re.sub(r' {2,}', ' ', t).strip()

raw = urllib.request.urlopen(urllib.request.Request(URL, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read()
root = ET.fromstring(raw)
rows, unknown = [], set()
for it in root.findall('item'):
    g = lambda k: clean(it.findtext(k) or '')
    name, ind = g('name'), g('industry')
    try:
        lat, lon = [float(x) for x in g('latlong').split(',')]
    except ValueError:
        print('좌표 없음:', name); continue
    if name in FIX: lat, lon = FIX[name]
    if not (35.66 < lat < 35.75 and 139.64 < lon < 139.78):
        print('범위 밖:', name, lat, lon); continue
    if ind not in IND: unknown.add(ind)
    grp, ko = IND.get(ind, (5, ind))
    addr = g('add').replace('東京都', '', 1)
    rows.append([name, grp, ko, int(g('type') or 2), g('tel'), g('url'),
                 round(lat, 6), round(lon, 6), addr, g('block')])
if unknown: print('번역 없는 업종:', unknown)
rows.sort(key=lambda r: (r[7], r[6]))
sys.path.insert(0, HERE)
import ko_names
kos = ko_names.ko_key([r[0] for r in rows])
for r, k in zip(rows, kos):
    r.append(k)  # 10: 한국어 검색용 글자
today = datetime.date.today().isoformat()
with open(OUT, 'w', encoding='utf-8') as f:
    f.write('// 자동 생성: tools/build_data.py  (출처: shinjuku-happy.jp 取扱店検索)\n')
    f.write('const DATA_DATE=%s;\n' % json.dumps(today))
    f.write('// [상호, 그룹, 업종(한), 券(1=공통券만,2=공통+응원券), 전화, 사이트, 위도, 경도, 주소, 상점회]\n')
    f.write('const SHOPS=' + json.dumps(rows, ensure_ascii=False, separators=(',', ':')) + ';\n')
print('완료:', len(rows), '곳 ->', os.path.normpath(OUT))
