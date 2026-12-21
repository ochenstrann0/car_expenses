"""Проверка локальных ссылок, якорей и алфавита числовых ID."""
import re
from pathlib import Path
from urllib.parse import unquote

root = Path(__file__).resolve().parents[1]
count = 0
for folder in (root, root / 'docs', root / 'model', root / 'review', root / 'diagrams/src', root / 'diagrams/svg'):
    for path in (folder.glob('*') if folder == root else folder.rglob('*')):
        if path.suffix not in {'.csv', '.json', '.md', '.svg'}:
            continue
        data = path.read_text(encoding='utf-8-sig')
        mistakes = re.findall(r'(?<!\w)(?:[А-ЯЁ][A-ZА-ЯЁ]?|[A-Z][А-ЯЁ])\d{2}(?!\d)', data)
        assert not mistakes, (path, mistakes)
        if path.suffix != '.md':
            continue
        for href in re.findall(r'\]\(([^)]+)\)', data):
            if href.startswith(('http:', 'https:', 'mailto:')):
                continue
            file, _, anchor = unquote(href.strip('<>')).partition('#')
            target = (path.parent / file).resolve() if file else path
            assert target.exists(), (path, target)
            if anchor and target.suffix == '.md':
                headings = re.findall(r'^#+ (.+)$', target.read_text(encoding='utf-8-sig'), re.M)
                assert anchor in [re.sub(r'[^\w -]', '', h.lower()).replace(' ', '-') for h in headings], (path, anchor)
            count += 1
print('OK links and ID alphabet', count)
