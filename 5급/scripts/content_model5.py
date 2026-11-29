import json
from pathlib import Path
def load(number=1):
    if number != 1: raise ValueError('only set 1 is available')
    return json.loads((Path(__file__).with_name('content5')/'제01회.json').read_text(encoding='utf8'))
