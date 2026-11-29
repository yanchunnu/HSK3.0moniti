import fitz, json
from pathlib import Path
def main():
    root=Path(__file__).resolve().parents[1]; data=json.loads((Path(__file__).with_name('content5')/'제01회.json').read_text(encoding='utf8'))
    assert len(data['listening'])==35
    assert sorted(map(int,data['answers']))==list(range(1,71))
    for name in ('HSK3.0_5급_제01회_문제지.pdf','HSK3.0_5급_제01회_정답및해설.pdf'):
        d=fitz.open(root/'output'/name); text=''.join(p.get_text() for p in d)
        assert all(x not in text for x in ('1급','2급','3급','4급','一级','二级','三级','四级','level=4'))
        assert all(len(p.get_text().strip())>=20 for p in d)
        print(name,len(d),(root/'output'/name).stat().st_size)
if __name__=='__main__':main()
