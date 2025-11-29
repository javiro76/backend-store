import json

# Cargar el JSON
with open('productos_extraidos.json', encoding='utf-8') as f:
    data = json.load(f)

# Contar productos sin título
sin_titulo = [p for p in data if p['title'] == 'Producto sin título']
print(f'Productos sin título: {len(sin_titulo)}')

# Buscar duplicados por SKU
duplicados = {}
for p in data:
    sku = p.get('sku', 'SIN_SKU')
    if sku not in duplicados:
        duplicados[sku] = []
    duplicados[sku].append(p)

# Filtrar solo los que tienen más de una entrada
dups = {k: v for k, v in duplicados.items() if len(v) > 1}
print(f'\nSKUs duplicados: {len(dups)}')

# Mostrar los primeros 10 duplicados
print('\nPrimeros 10 SKUs duplicados:')
for i, (sku, productos) in enumerate(list(dups.items())[:10]):
    print(f'\n{i+1}. SKU: {sku} ({len(productos)} veces)')
    for j, p in enumerate(productos):
        print(f'   - Entrada {j+1}: title="{p["title"][:50]}", price={p.get("price", "N/A")}, página={p["pagina"]}')
