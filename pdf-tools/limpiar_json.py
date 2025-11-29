import json
import re
import os

def limpiar_json():
    """
    Limpia el JSON de productos:
    1. Elimina productos con SKU duplicado
    2. Verifica que las imágenes existan
    """
    
    with open("productos_medusa_v2.json", "r", encoding="utf-8") as f:
        productos = json.load(f)
    
    print(f"Productos originales: {len(productos)}")
    
    # Carpeta de imágenes
    carpeta_imagenes = r"C:\projects\ecommerce\my-medusa-store\static\product-images"
    
    # Eliminar duplicados por SKU
    skus_vistos = set()
    productos_unicos = []
    
    for p in productos:
        sku = p["variants"][0]["sku"] if p["variants"] else None
        if sku and sku not in skus_vistos:
            skus_vistos.add(sku)
            productos_unicos.append(p)
        elif sku:
            print(f"  SKU duplicado eliminado: {sku}")
    
    print(f"Productos después de eliminar duplicados: {len(productos_unicos)}")
    
    # Procesar cada producto
    productos_finales = []
    productos_sin_imagen = 0
    
    for p in productos_unicos:
        # Verificar imágenes
        imagenes_validas = []
        for img in p.get("images", []):
            # Extraer nombre de archivo de la URL
            nombre_archivo = img["url"].split("/")[-1]
            ruta_completa = os.path.join(carpeta_imagenes, nombre_archivo)
            
            if os.path.exists(ruta_completa):
                imagenes_validas.append(img)
        
        if not imagenes_validas:
            productos_sin_imagen += 1
        
        p["images"] = imagenes_validas
        productos_finales.append(p)
    
    print(f"Productos sin imagen: {productos_sin_imagen}")
    print(f"Productos finales: {len(productos_finales)}")
    
    # Guardar JSON limpio
    with open("productos_extraidos_limpio.json", "w", encoding="utf-8") as f:
        json.dump(productos_finales, f, indent=2, ensure_ascii=False)
    
    print("\nGuardado: productos_extraidos_limpio.json")
    
    # Mostrar resumen de categorías
    categorias = {}
    for p in productos_finales:
        cat = p.get("categoria", "General")
        categorias[cat] = categorias.get(cat, 0) + 1
    
    print("\n--- Productos por categoría ---")
    for cat, count in sorted(categorias.items()):
        print(f"  {cat}: {count}")

if __name__ == "__main__":
    limpiar_json()
