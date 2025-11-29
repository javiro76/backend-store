import json
from collections import Counter
import unicodedata
import re

def slugify(text):
    text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode('utf-8')
    text = re.sub(r'[^\w\s-]', '', text).lower()
    return re.sub(r'[-\s]+', '-', text).strip('-')

with open('pdf-tools/productos_extraidos_limpio.json', 'r', encoding='utf-8') as f:
    products = json.load(f)

titles = [p['title'] for p in products]
handles = [slugify(t) for t in titles]

print(f"Total productos: {len(products)}")
print(f"Títulos únicos: {len(set(titles))}")
print(f"Handles únicos: {len(set(handles))}")

if len(products) != len(set(handles)):
    print("\n¡ALERTA! Hay handles duplicados.")
    counts = Counter(handles)
    dups = {k: v for k, v in counts.items() if v > 1}
    print(f"Handles duplicados encontrados: {len(dups)}")
    for h, count in list(dups.items())[:5]:
        print(f" - {h}: {count} veces")
else:
    print("\nNo hay duplicados. Todo bien con los handles.")
