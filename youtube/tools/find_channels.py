#!/usr/bin/env python3
"""伸びている新しい小型YouTubeチャンネルを、公開ページから探す。

使い方: python3 youtube/tools/find_channels.py 雑学 日本史 宇宙 ...（ハッシュタグ名を並べる）

条件: 登録者1万人以下 / 公開動画30本以下 / 一番古い公開動画が3ヶ月以内 /
      直近1ヶ月に「登録者の3倍以上 または 1万再生以上」の動画が2本以上
注意: 本当の開設日は公開ページから取れないため、一番古い公開動画の日付で代用している。
      robots.txt で禁止されている検索結果ページ（/results）と /youtubei は使わない。
"""
import collections, json, re, subprocess, sys, urllib.parse
from concurrent.futures import ThreadPoolExecutor

UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36'
MAX_SUBS, MAX_VIDEOS, MAX_AGE, MIN_VIEWS, MIN_RATIO = 10000, 30, 90, 10000, 3
RECENT = 30  # 「1か月前」は最大59日前まで含むので数えない（4週間前まで）
UNIT = {'秒': 0, '分': 0, '時間': 0, '日': 1, '週間': 7, 'か月': 30, 'ヶ月': 30, '年': 365}


def page(path):
    r = subprocess.run(['curl', '-sS', '-L', '-m', '20', '--compressed', '-A', UA, '-w', '\n%{http_code}',
                        f'https://www.youtube.com{path}?hl=ja&gl=JP'], capture_output=True, text=True, errors='replace')
    body, _, code = r.stdout.rpartition('\n')
    m = re.search(r'var ytInitialData = (\{.*?\});</script>', body, re.S)
    if code != '200' or not m:
        print(f'読めなかった: {path} ({code} {r.stderr.strip()[:80]})', file=sys.stderr)
        return {}
    return json.loads(m[1])


def walk(o, key):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == key:
                yield v
            yield from walk(v, key)
    elif isinstance(o, list):
        for x in o:
            yield from walk(x, key)


def text(o):
    o = o or {}
    return o.get('simpleText') or o.get('content') or ''.join(r.get('text', '') for r in o.get('runs', []))


def num(s):
    m = re.search(r'([\d.]+)\s*(億|万|千)?', (s or '').replace(',', ''))
    return round(float(m[1]) * {'億': 1e8, '万': 1e4, '千': 1e3, None: 1}[m[2]]) if m else 0


def days(s):
    m = re.search(r'(\d+)\s*(秒|分|時間|日|週間|か月|ヶ月|年)', s or '')
    return int(m[1]) * UNIT[m[2]] if m else None


def tag_channels(tag):
    found = []
    for v in walk(page('/hashtag/' + urllib.parse.quote(tag)), 'videoRenderer'):
        owner = (v.get('ownerText') or {}).get('runs', [{}])[0]
        cid = owner.get('navigationEndpoint', {}).get('browseEndpoint', {}).get('browseId')
        age = days(text(v.get('publishedTimeText')))
        if cid and age is not None and age < RECENT and num(text(v.get('viewCountText'))) >= 3000:
            found.append((cid, owner.get('text'), tag))
    return found


def channel(item):
    cid, (name, tags) = item
    data, subs, count = page(f'/channel/{cid}/videos'), None, None
    for h in walk(data, 'pageHeaderViewModel'):
        for label in walk(h.get('metadata', {}), 'accessibilityLabel'):
            s = re.search(r'登録者数\s*([\d.,]+\s*[億万千]?)', label)
            c = re.search(r'([\d,.]+\s*[万千]?)\s*本の動画', label)
            subs, count = num(s[1]) if s else subs, num(c[1]) if c else count
    if subs is None or count is None or subs > MAX_SUBS or count > MAX_VIDEOS:
        return None
    videos = []
    for v in walk(data, 'lockupViewModel'):
        md = v.get('metadata', {}).get('lockupMetadataViewModel', {})
        rows = md.get('metadata', {}).get('contentMetadataViewModel', {}).get('metadataRows', [])
        parts = [p for r in rows for p in r.get('metadataParts', [])]
        when = next((text(p.get('text')) for p in parts if '前' in text(p.get('text'))), None)
        views = next((num(text(p.get('text'))) for p in parts if '視聴' in (p.get('accessibilityLabel') or '')), 0)
        if when:
            videos.append((views, when, text(md.get('title'))))
    hits = sorted((v for v in videos if days(v[1]) < RECENT and
                   (v[0] >= MIN_VIEWS or v[0] >= MIN_RATIO * subs)), reverse=True)
    if len(hits) < 2 or max(days(v[1]) for v in videos) >= MAX_AGE:
        return None
    oldest = max(videos, key=lambda v: days(v[1]))[1]
    return dict(name=name, url=f'https://www.youtube.com/channel/{cid}', subs=subs, count=count,
                listed=len(videos), oldest=oldest, hits=hits, tags=tags)


def main(tags):
    if not tags:
        sys.exit(__doc__)
    found = collections.OrderedDict()
    with ThreadPoolExecutor(6) as pool:
        for rows in pool.map(tag_channels, tags):
            for cid, name, tag in rows:
                found.setdefault(cid, (name, []))[1].append(tag)
        good = [c for c in pool.map(channel, found.items()) if c]
    print(f'{len(tags)}ジャンル / {len(found)}チャンネルを確認 → 条件クリア {len(good)}件\n')
    for c in sorted(good, key=lambda c: -len(c['hits'])):
        print(f"■ {c['name']}（{'・'.join(dict.fromkeys(c['tags']))}）\n  {c['url']}\n  登録者{c['subs']:,}人 / 公開{c['count']}本"
              f" / 一番古い動画 {c['oldest']} / 直近1ヶ月のヒット{len(c['hits'])}本")
        if c['listed'] < c['count']:
            print(f"  ※通常動画は{c['listed']}本だけ確認。残りはショート等で、日付は未確認")
        for v, w, t in c['hits'][:3]:
            print(f'    {v:>9,}回 {w} {t}')
        print()


if __name__ == '__main__':
    main(sys.argv[1:])
