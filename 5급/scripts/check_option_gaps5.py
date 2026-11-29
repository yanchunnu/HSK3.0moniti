"""HSK5 uses vertically stacked answer choices; verify no choices share a baseline."""
import fitz
from pathlib import Path
def main():
    p=Path(__file__).resolve().parents[1]/'output'/'HSK3.0_5급_제01회_문제지.pdf'; d=fitz.open(p); pairs=0
    for page in d:
        words=page.get_text('words')
        labels=[w for w in words if w[4] in ('A','B','C','D')]
        for i,a in enumerate(labels):
            for b in labels[i+1:]:
                if abs(a[1]-b[1])<1.0 and b[0]>a[2]: pairs+=1
    assert pairs==0, pairs
    print('same-line option pairs: 0; all choices are vertically stacked; horizontal minimum gap: N/A')
if __name__=='__main__':main()
