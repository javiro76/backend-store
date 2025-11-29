import json
import re
from datetime import datetime

def generar_products_data_ts():
    """Genera el archivo products-data.ts para Medusa desde productos_medusa_v2.json"""
    
    with open("productos_medusa_v2.json", "r", encoding="utf-8") as f:
        productos = json.load(f)
    
    # Extraer categorías únicas
    categorias = list(set(p.get("categoria", "General") for p in productos))
    categorias.sort()
    
    # Generar contenido del archivo TypeScript
    contenido = f'''// Auto-generated file from PDF extraction
// Timestamp: {datetime.now().isoformat()}
// Total products: {len(productos)}
// Categories: {categorias}

export const categoriesData = {json.dumps(categorias, ensure_ascii=False, indent=2)};

export const productsData = '''
    
    # Limpiar productos para TypeScript (quitar campo categoria que no existe en Medusa)
    productos_limpios = []
    for p in productos:
        producto = {
            "title": p["title"],
            "handle": p["handle"],
            "description": p["description"],
            "categoria": p.get("categoria", "General"),  # Mantener para mapeo
            "images": p["images"],
            "options": p["options"],
            "variants": p["variants"]
        }
        productos_limpios.append(producto)
    
    contenido += json.dumps(productos_limpios, ensure_ascii=False, indent=2)
    contenido += ";\n"
    
    # Guardar archivo
    ruta_salida = "../src/scripts/products-data.ts"
    with open(ruta_salida, "w", encoding="utf-8") as f:
        f.write(contenido)
    
    print(f"Archivo generado: {ruta_salida}")
    print(f"Total productos: {len(productos)}")
    print(f"Categorías: {categorias}")

if __name__ == "__main__":
    generar_products_data_ts()
