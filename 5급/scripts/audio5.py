"""Build HSK 3.0 level-5 set-01 listening and speaking audio."""
import argparse, asyncio, json, re
from collections import Counter
from pathlib import Path
import numpy as np
from audio import decode, encode, normal, recognize, recognizer, synthesize, trim, RATE

DIGITS = '零一二三四五六七八九'

def chinese(n):
    if n < 10:
        return DIGITS[n]
    t, o = divmod(n, 10)
    if n < 20:
        return '十' + (DIGITS[o] if o else '')
    return DIGITS[t] + '十' + (DIGITS[o] if o else '')

def lines(text, n):
    """Split 女：/男： turns; do not split on ordinary spaces inside a turn."""
    parts = re.findall(r'(女|男)：([^女男]+)', text)
    out = []
    if not parts:
        voice = 'm' if n % 2 else 'f'
        return [(voice, text, 1.05)]
    for i, (who, sent) in enumerate(parts):
        gap = 2.0 if i + 1 == len(parts) else 1.05
        out.append(({'女': 'f', '男': 'm'}[who], sent.strip(), gap))
    return out

CN_ORD = {1: '第一', 2: '第二', 3: '第三', 4: '第四', 5: '第五',
          6: '第六', 7: '第七', 8: '第八', 9: '第九', 10: '第十'}

def listening(data):
    q = {x['number']: x for x in data['listening']}
    intro = [('f', '中文水平考试。HSK三点零五级。', .5), ('f', f"全真模拟试卷{CN_ORD[data['set']]}。", 1.8)]
    w = '大家好！欢迎参加HSK五级考试。'
    intro += [('f', w, 1.6), ('f', w, 1.6), ('f', w, 1.8),
              ('f', 'HSK五级听力考试分两部分，共三十五题。', 1.1),
              ('f', '请大家注意，听力考试现在开始。', 1.5)]
    p1 = [('f', '第一部分。第一到十九题。听对话，选择正确答案。每题听一次。现在开始第一题。', 1.8)]
    for n in range(1, 11):
        p1.append(('f', chinese(n) + '。', 1.0))
        p1 += lines(q[n]['transcript'], n)
        p1.append(('f', q[n]['question'], 15.0))
    for s, e in ((11, 12), (13, 14), (15, 16), (17, 19)):
        p1.append(('f', f'第{chinese(s)}到{chinese(e)}题。是根据下面这个对话。', 1.5))
        p1 += lines(q[s]['transcript'], s)
        for n in range(s, e + 1):
            p1 += [('f', chinese(n) + '。', 1.0), ('f', q[n]['question'], 15.0)]
    p2 = [('f', '第二部分。第二十到三十五题。听短文，选择正确答案。每题听一次。现在开始第二十题。', 1.8)]
    for s, e in ((20, 21), (22, 23), (24, 26), (27, 29), (30, 32), (33, 35)):
        p2.append(('f', f'第{chinese(s)}到{chinese(e)}题是根据下面一段话。', 1.5))
        p2.append(('m' if s % 2 else 'f', q[s]['transcript'], 1.6))
        for n in range(s, e + 1):
            p2 += [('f', chinese(n) + '。', 1.0), ('f', q[n]['question'], 15.0)]
    p2.append(('f', '听力考试现在结束。', 1.5))
    return intro, p1, p2

def speaking(data):
    """Classroom mock: no 准考证 / name / nationality ID questions."""
    o = data['oral']
    w = '你好，欢迎参加HSK五级口语考试。'
    ev = [
        ('f', w, 1.3), ('f', w, 1.3), ('f', w, 1.6),
        ('f', 'HSK五级口语考试分三部分，共五题。', 1.0),
        ('f', '请注意，口语考试现在开始。', 1.2),
        ('f', '好。现在开始第七十三到七十四题。每题你会听到一段话，请在听后复述这段话。现在开始第七十三题。', 1.6),
        ('f', '七十三。', 1.0), ('m', o['73']['transcript'], 90),
        ('f', '现在开始第七十四题。', 1.0), ('f', '七十四。', 1.0), ('f', o['74']['transcript'], 90),
        ('f', '好。现在开始准备第七十五题。第七十五题你会看到三张图片，请根据这组图片说一段话。可以在试卷上写提纲。准备时间为三分钟。', 180),
        ('f', '准备时间结束。现在开始回答第七十五题。', 120),
        ('f', '好，第七十五题结束。', 1.5),
        ('f', '现在开始准备第七十六题。可以在试卷上写提纲。准备时间为三点五分钟。', 210),
        ('f', '准备时间结束。现在开始回答第七十六题。', 150),
        ('f', '好，第七十六题结束。', 1.5),
        ('f', '现在开始准备第七十七题。可以在试卷上写提纲。准备时间为三点五分钟。', 210),
        ('f', '准备时间结束。现在开始回答第七十七题。', 150),
        ('f', '好。考试现在结束。谢谢你。', 20),
    ]
    return ev

def build(model, set_no):
    data = json.loads((Path(__file__).with_name('content5') / f'제{set_no:02d}회.json').read_text(encoding='utf8'))
    intro, p1, p2 = listening(data)
    p3 = speaking(data)
    full = [*intro, *p1, *p2, ('f', '听力考试结束。下面进行口语考试。', 2), *p3]
    clips = {k: trim(v) for k, v in asyncio.run(synthesize(full, Path('tmp/tts5'))).items()}
    asr = recognizer(model)
    out = Path('output/audio')
    out.mkdir(parents=True, exist_ok=True)
    tallies, cache = {}, {}
    labels = [('전체', full), ('第一部分', p1), ('第二部分', p2), ('口语', p3)]
    with (out / f'제{set_no:02d}회_SenseVoice.tsv').open('w', encoding='utf8') as f:
        print('文件\t开始\t结束\t声音\t原文\t识别\t结果', file=f)
        for label, events in labels:
            path = out / f'HSK3.0_5급_제{set_no:02d}회_{label}.mp3'
            timeline, size = encode(events, clips, path, 1.05 if label == '전체' else .35)
            samples, _ = decode(path)
            matches = Counter()
            assert abs(len(samples) - size) < RATE * .06
            for ev, (_, end, _, _) in zip(events, timeline):
                if ev[2] >= 10:
                    a = end + int(.12 * RATE)
                    b = end + int((ev[2] - .12) * RATE)
                    assert np.max(np.abs(samples[a:b].astype('int32'))) <= 16
            for a, b, v, t in timeline:
                if (v, t) not in cache:
                    cache[v, t] = recognize(asr, samples[max(0, a - 1600):b + 2000])
                heard = cache[v, t]
                ok = normal(heard) == normal(t)
                matches[ok] += 1
                print(f'{label}\t{a/RATE:.2f}\t{b/RATE:.2f}\t{v}\t{t}\t{heard}\t' + ('一致' if ok else '复核'), file=f)
            tallies[label] = [len(samples) / RATE, path.stat().st_size, matches[True], len(timeline)]
            print(label, tallies[label], flush=True)
    Path(f'tmp/audio5-stats-{set_no:02d}.json').write_text(json.dumps(tallies, ensure_ascii=False), encoding='utf8')

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--level', type=int, choices=[5], required=True)
    ap.add_argument('--set', type=int, choices=range(1, 11), required=True)
    ap.add_argument('--model', type=Path, required=True)
    a = ap.parse_args()
    build(a.model, a.set)

if __name__ == '__main__':
    main()
