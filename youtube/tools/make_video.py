#!/usr/bin/env python3
"""台本と画像から、声・字幕・動画を作る。

使い方: python3 youtube/tools/make_video.py youtube/<企画名> voice    … 声と字幕と絵の時間を作る（先に start_voice.sh）
        python3 youtube/tools/make_video.py youtube/<企画名> video    … 動画に組み立てる
読むもの: 03_台本.md / 読み方.json（表記・読み・アクセント） / images/timeline.json（合図の言葉）
作るもの: audio/narration.wav / subtitles.srt / images/timeline.json の時間 / 完成.mp4
"""
import hashlib, json, re, subprocess, sys, unicodedata, urllib.parse, urllib.request, wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ENGINE, SPEAKER, SPEED, SR = 'http://127.0.0.1:50121', 10000, 1.0, 48000   # 10000 = 男声2
GAP, SCENE_GAP, HEAD, TAIL, FPS, FADE, MAXLEN = .38, .95, .4, 2.0, 30, 8, 30
P = Path(sys.argv[1]).resolve() if len(sys.argv) == 3 else sys.exit(__doc__)
CACHE = Path('/tmp/voice_cache'); CACHE.mkdir(exist_ok=True)   # 作った声の一時置き場
FONT = Path(__file__).resolve().parents[1] / '素材/書体/NotoSansJP_700Bold.ttf'


def api(path, data=None, **q):
    body = b'' if data is None else json.dumps(data).encode()
    r = urllib.request.Request(f'{ENGINE}{path}?{urllib.parse.urlencode(q)}', body, {'Content-Type': 'application/json'}, method='POST')
    return urllib.request.urlopen(r).read()


def script():
    """[(場面, 文 or 間の秒数)]"""
    md = (P / '03_台本.md').read_text()
    for sc, body in re.findall(r'^## 場面(\d+).*?\*\*ナレーション\*\*\n(.*?)\*\*使った事実', md, re.S | re.M):
        for l in filter(None, map(str.strip, body.split('\n'))):
            m = re.match(r'【間 (\d+)秒', l)
            yield int(sc), float(m[1]) if m else re.sub(r'（[ぁ-んー]+）', '', l)


def pieces(text):
    """読みの切れ目（、「」。）ごとの (文字の始まり, 終わり)。終わりは区切り記号を含む"""
    return [(m.start(), m.end()) for m in re.finditer(r'[「『]*[^、。「」『』]+[、。」』]*', text)]


def synth(text):
    q = json.loads(api('/audio_query', text=text, speaker=SPEAKER))
    q.update(speedScale=SPEED, prePhonemeLength=.05, postPhonemeLength=.05, outputSamplingRate=SR, outputStereo=False)
    f = CACHE / (hashlib.md5((json.dumps(q, sort_keys=True) + str(SPEAKER)).encode()).hexdigest() + '.wav')
    if not f.exists():
        d = api('/synthesis', q, speaker=SPEAKER); f.write_bytes(d)
    w = wave.open(str(f))
    a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32)
    t, starts = .05, [.05]
    for p in q['accent_phrases']:
        t += sum((m['consonant_length'] or 0) + m['vowel_length'] for m in p['moras']) / SPEED
        if p['pause_mora']:
            t += p['pause_mora']['vowel_length'] / SPEED; starts.append(t)
    ps = pieces(text)
    assert len(ps) == len(starts), (text, len(ps), len(starts))
    kana = ''.join(''.join(m['text'] for m in p['moras']) + ('、' if p['pause_mora'] else '') for p in q['accent_phrases'])
    return a, starts, ps, kana


def captions(text, starts, ps, end):
    """1行 MAXLEN 文字までにまとめた字幕 [(文字, 始, 終)]"""
    out = []
    for (a, b), s in zip(ps, starts):
        if out and len(out[-1][0]) + b - a <= MAXLEN: out[-1][0] += text[a:b]
        else: out.append([text[a:b], s])
    ends = [o[1] for o in out[1:]] + [end]
    return [(t, s, e) for (t, s), e in zip(out, ends)]


def voice():
    known = {(v['surface'], v['pronunciation']) for v in json.loads(urllib.request.urlopen(ENGINE + '/user_dict').read()).values()}
    for w in json.loads((P / '読み方.json').read_text()):
        if (unicodedata.normalize('NFKC', w['表記']), w['読み']) in {(unicodedata.normalize('NFKC', a), b) for a, b in known}: continue
        api('/user_dict_word', surface=w['表記'], pronunciation=w['読み'], accent_type=w['アクセント'], word_type='PROPER_NOUN', priority=10)
    items = list(script())
    with ThreadPoolExecutor(2) as pool:
        made = list(pool.map(lambda x: synth(x[1]) if isinstance(x[1], str) else None, items))
    buf, t, subs, marks, prev, log = [np.zeros(int(HEAD * SR), np.float32)], HEAD, [], [], None, []
    def pause(sec):
        nonlocal t
        n = int(sec * SR); buf.append(np.zeros(n, np.float32)); t += n / SR
    for (sc, x), m in zip(items, made):
        if prev and sc != prev: pause(SCENE_GAP - GAP)
        prev = sc
        if m is None: pause(x); continue
        a, starts, ps, kana = m
        subs += [(c, t + s, t + e) for c, s, e in captions(x, starts, ps, len(a) / SR + .15)]
        marks += [(sc, x[s:], t + st) for (s, _), st in zip(ps, starts)]
        log.append(f'{t:7.2f} {x} => {kana}'); buf.append(a); t += len(a) / SR; pause(GAP)
    pause(TAIL)
    # 絵の切り替え：合図の言葉が読まれる少し前に出す
    tl, k = json.loads((P / 'images/timeline.json').read_text()), 0
    flat = lambda s: re.sub(r'\s', '', s)
    st = []
    for x in tl:
        while k < len(marks) and not (marks[k][0] == x['scene'] and flat(marks[k][1]).lstrip('「『').startswith(flat(x['cue']).lstrip('「『')[:len(flat(marks[k][1]))])): k += 1
        assert k < len(marks), ('合図が見つからない', x)
        st.append(marks[k][2] - .12)
    st = [round(max(0, s) * FPS) / FPS for s in st]; st[0] = 0; total = round(t * FPS) / FPS
    for x, a, b in zip(tl, st, st[1:] + [total]): x['start'], x['duration'] = round(a, 3), round(b - a, 3)
    (P / 'images/timeline.json').write_text(json.dumps(tl, ensure_ascii=False, indent=1))
    def ts(s): m = round(s * 1000); return f'{m // 3600000:02}:{m // 60000 % 60:02}:{m // 1000 % 60:02},{m % 1000:03}'
    (P / 'subtitles.srt').write_text('\n'.join(f'{i}\n{ts(a)} --> {ts(b)}\n{c}\n' for i, (c, a, b) in enumerate(subs, 1)))
    (P / 'audio').mkdir(exist_ok=True)
    raw = np.clip(np.concatenate(buf), -32768, 32767).astype(np.int16)
    with wave.open(str(P / 'audio/raw.wav'), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(raw.tobytes())
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', P / 'audio/raw.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', str(SR), P / 'audio/narration.wav'], check=True)
    (P / 'audio/raw.wav').unlink(); (P / 'audio/読みの記録.txt').write_text('\n'.join(log) + '\n')
    print(f'長さ {t:.1f}秒 / 字幕 {len(subs)}枚 / 絵 {len(tl)}枚（最短{min(x["duration"] for x in tl):.1f}・最長{max(x["duration"] for x in tl):.1f}秒）')


def load_srt():
    out = []
    for b in (P / 'subtitles.srt').read_text().strip().split('\n\n'):
        _, tm, *tx = b.split('\n')
        out.append(tuple(sum(float(v) * k for v, k in zip(x.replace(',', '.').split(':'), (3600, 60, 1))) for x in tm.split(' --> ')) + (' '.join(tx),))
    return out


def video():
    tl, subs, font = json.loads((P / 'images/timeline.json').read_text()), load_srt(), ImageFont.truetype(str(FONT), 60)
    cut = [round(x['start'] * FPS) for x in tl]; total = round((tl[-1]['start'] + tl[-1]['duration']) * FPS)
    sf = [(round(a * FPS), round(b * FPS), t) for a, b, t in subs]
    def frames(lo, hi, f):
        pics, last, key = {}, None, None
        def pic(i):
            if i not in pics:
                if len(pics) > 3: pics.clear()
                pics[i] = Image.open(P / 'images' / tl[i]['file']).convert('RGB')
            return pics[i]
        i = max(k for k, c in enumerate(cut) if c <= lo)
        cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1920x1080', '-r', str(FPS), '-i', '-',
               '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
               '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-threads', '1', str(f)]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as pr:
            for n in range(lo, hi):
                while i + 1 < len(cut) and cut[i + 1] <= n: i += 1
                fade = min(1, (n - cut[i] + 1) / FADE) if i else 1
                cap = next((t for a, b, t in sf if a <= n < b), '')
                if (i, fade, cap) != key:
                    im = pic(i) if fade == 1 else Image.blend(pic(i - 1), pic(i), fade)
                    if cap:
                        im = im.copy(); ImageDraw.Draw(im).text((960, 985), cap, font=font, fill='#FFFDF6', anchor='mm')
                    last, key = im.tobytes(), (i, fade, cap)
                pr.stdin.write(last)
            pr.stdin.close(); assert pr.wait() == 0
    tmp = P / 'audio/tmp'; tmp.mkdir(exist_ok=True); n = 4
    parts = [(total * k // n, total * (k + 1) // n, tmp / f'{k}.mp4') for k in range(n)]
    with ThreadPoolExecutor(n) as pool: list(pool.map(lambda a: frames(*a), parts))
    (tmp / 'l.txt').write_text(''.join(f"file '{f.name}'\n" for *_, f in parts))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-i', tmp / 'l.txt', '-i', P / 'audio/narration.wav', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', P / '完成.mp4'], check=True)
    for *_, f in parts: f.unlink()
    (tmp / 'l.txt').unlink(); tmp.rmdir(); print('できた', P / '完成.mp4', total / FPS, '秒')


{'voice': voice, 'video': video}[sys.argv[2]]()
