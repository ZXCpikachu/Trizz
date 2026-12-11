import argparse
import json
import re
from collections import Counter
from pathlib import Path

import openpyxl

parser = argparse.ArgumentParser(description='Сверить набор с XLSX TRIZ Akademie')
parser.add_argument('workbook', type=Path)
args = parser.parse_args()
book = openpyxl.load_workbook(args.workbook, data_only=True, read_only=True)
sheet = book['German']
data = json.loads((Path(__file__).resolve().parents[1] / 'src/triz_dss/infrastructure/data/matrix_agreed.json').read_text(encoding='utf-8'))
assert [sheet.cell(2, n + 2).value for n in range(1, 40)] == list(range(1, 40))
assert [sheet.cell(n + 2, 1).value for n in range(1, 40)] == list(range(1, 40))
counts = Counter()
diff = []
for i in range(1, 40):
    for j in range(1, 40):
        value = sheet.cell(i + 2, j + 2).value
        known = data.get(f'{i},{j}')
        if value is None or value in ('-', '+'):
            kind = 'blank' if value == '-' else 'diagonal' if value == '+' else 'missing'
            counts[kind + ('_known' if known else '_unknown')] += 1
            if known:
                diff.append((i, j, known, value))
        else:
            nums = re.findall(r'\d+', str(value))
            if not nums or re.sub(r'[\d,\s]+', '', str(value)):
                raise ValueError((i, j, value))
            ref = sorted(set(map(int, nums)))
            if not all(1 <= n <= 40 for n in ref):
                raise ValueError((i, j, value))
            if known is None:
                counts['reference_only'] += 1
                diff.append((i, j, None, ref))
            elif set(known) == set(ref):
                counts['matching'] += 1
            else:
                counts['different'] += 1
                diff.append((i, j, known, ref))
print(counts)
print('differences', diff[:80])
