import json
import os
import shutil
import re
import unicodedata

# Configuración
INPUT_JSON = 'pdf-tools/productos_extraidos_limpio.json'
IMAGES_SRC_DIR = 'pdf-tools/imagenes_productos'
IMAGES_DEST_DIR = 'static/product-images'
OUTPUT_TS_FILE = 'src/scripts/products-data.ts'
BASE_URL = 'http://localhost:9000/static/product-images'

def slugify(text):
    """Convierte texto a slug url-friendly"""
    text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode('utf-8')
    text = re.sub(r'[^\w\s-]', '', text).lower()
    return re.sub(r'[-\s]+', '-', text).strip('-')

def clean_description(raw_text):
    """Extrae una descripción limpia del texto crudo"""
    lines = raw_text.split('\n')
    # Filtrar líneas que no sean precio, sku o ref
    desc_lines = [l.strip() for l in lines 
                 if '$' not in l 
                 and 'SKU:' not in l 
                 and 'REF:' not in l
                 and l.strip()]
    return ' '.join(desc_lines) if desc_lines else "Accesorio de joyería"

def main():
    # 1. Preparar directorios
    if not os.path.exists(IMAGES_DEST_DIR):
        os.makedirs(IMAGES_DEST_DIR)
        print(f"Creado directorio: {IMAGES_DEST_DIR}")

    # 2. Cargar datos
    with open(INPUT_JSON, 'r', encoding='utf-8') as f:
        raw_products = json.load(f)

    medusa_products = []
    
    print(f"Procesando {len(raw_products)} productos...")

    existing_handles = set()

    for p in raw_products:
        # Generar Handle único
        base_handle = slugify(p['title'])
        if not base_handle:
            base_handle = f"product-{p['sku'].lower()}"
        
        handle = base_handle
        # Si el handle ya existe, agregar SKU para hacerlo único
        if handle in existing_handles:
            handle = f"{base_handle}-{slugify(p['sku'])}"
        
        # Si aun así existe (caso raro), agregar contador
        counter = 1
        original_handle = handle
        while handle in existing_handles:
            handle = f"{original_handle}-{counter}"
            counter += 1
            
        existing_handles.add(handle)
            
        # Procesar Imágenes
        product_images = []
        for img_path in p.get('imagenes', []):
            filename = os.path.basename(img_path)
            src_file = os.path.join(os.path.dirname(INPUT_JSON), 'imagenes_productos', filename)
            dest_file = os.path.join(IMAGES_DEST_DIR, filename)
            
            # Copiar archivo si existe
            # Nota: img_path en el json es relativo a pdf-tools, ajustamos
            real_src = os.path.abspath(os.path.join('pdf-tools', img_path))
            
            if os.path.exists(real_src):
                shutil.copy2(real_src, dest_file)
                product_images.append({
                    "url": f"{BASE_URL}/{filename}"
                })
        
        # Si no hay imágenes, poner una placeholder o dejar vacío
        if not product_images:
            continue # Opcional: saltar productos sin imágenes

        # Estructura Medusa Product
        medusa_prod = {
            "title": p['title'],
            "handle": handle,
            "description": clean_description(p.get('raw_text', '')),
            "status": "published",
            "images": product_images,
            "options": [
                {
                    "title": "Default",
                    "values": ["One Size"]
                }
            ],
            "variants": [
                {
                    "title": "One Size",
                    "sku": p['sku'],
                    "options": {
                        "Default": "One Size"
                    },
                    "prices": [
                        {
                            "amount": p['price'],
                            "currency_code": "cop"
                        }
                    ],
                    # Asignar inventario por defecto
                    "manage_inventory": True,
                    "allow_backorder": False,
                    "inventory_quantity": 100
                }
            ]
            # Categorías se pueden agregar si tenemos lógica para ello
        }
        
        medusa_products.append(medusa_prod)

    # 3. Guardar como archivo TypeScript
    ts_content = f"""// Auto-generated file from PDF extraction
// Timestamp: {os.times()}

export const productsData = {json.dumps(medusa_products, indent=2, ensure_ascii=False)};
"""
    
    with open(OUTPUT_TS_FILE, 'w', encoding='utf-8') as f:
        f.write(ts_content)

    print(f"¡Éxito! Se generaron {len(medusa_products)} productos en {OUTPUT_TS_FILE}")
    print(f"Imágenes copiadas a {IMAGES_DEST_DIR}")

if __name__ == "__main__":
    main()
