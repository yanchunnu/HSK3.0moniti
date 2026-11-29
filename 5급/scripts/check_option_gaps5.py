"""Measure same-line option gaps in the level-5 question paper."""
import fitz
from pathlib import Path

PDF = Path(__file__).resolve().parents[1] / 'output' / 'HSK3.0_5급_제01회_문제지.pdf'
MIN = 20

def main():
    doc = fitz.open(PDF)
    pairs, stacked = [], 0
    for page in doc:
        words = page.get_text('words')
        labels = [w for w in words if w[4] in list('ABCD') and len(w[4]) == 1]
        for i, a in enumerate(labels):
            for b in labels[i + 1:]:
                # same line: top edges within 1.2 pt
                if abs(a[1] - b[1]) < 1.2 and b[0] > a[2]:
                    gap = b[0] - a[2]
                    pairs.append((page.number + 1, a[4], b[4], gap))
        stacked += max(0, len(labels) - 1)
    horiz = [p[3] for p in pairs]
    if horiz:
        tiny = [p for p in pairs if p[3] < MIN]
        print(f'same-line option pairs: {len(horiz)}; min gap {min(horiz):.2f}pt; max {max(horiz):.2f}pt')
        if tiny:
            print('BELOW 20pt:', tiny)
            raise SystemExit(1)
    else:
        print('same-line option pairs: 0 (all measured choice labels were vertically stacked)')
    print('pages', len(doc), 'stacked-neighbour labels', stacked)

if __name__ == '__main__':
    main()
