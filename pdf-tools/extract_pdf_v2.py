import fitz  # PyMuPDF
import os
import re
import json

def extraer_productos_mejorado(ruta_pdf, carpeta_salida="imagenes_productos"):
    """
    Versión mejorada del extractor de productos.
    Mejoras:
    1. Vinculación precisa de imágenes por proximidad vertical
    2. Extracción de categorías (si hay secciones en el PDF)
    3. Evita títulos duplicados
    4. Una sola imagen principal por producto
    """
    if not os.path.exists(carpeta_salida):
        os.makedirs(carpeta_salida)

    doc = fitz.open(ruta_pdf)
    productos = []
    categoria_actual = "General"  # Categoría por defecto

    for num_pagina, pagina in enumerate(doc):
        print(f"Procesando página {num_pagina + 1}...")
        
        # 1. Extraer imágenes con sus coordenadas
        lista_imagenes = pagina.get_images(full=True)
        imagenes_pagina = []
        
        for img_index, img in enumerate(lista_imagenes):
            xref = img[0]
            rects = pagina.get_image_rects(xref)
            if not rects:
                continue
            
            rect = rects[0]
            
            # Filtrar imágenes muy pequeñas (logos, iconos)
            ancho = rect.x1 - rect.x0
            alto = rect.y1 - rect.y0
            if ancho < 50 or alto < 50:
                continue
            
            # Guardar imagen
            base_image = doc.extract_image(xref)
            ext = base_image["ext"]
            nombre_img = f"p{num_pagina+1}_img_{img_index}.{ext}"
            ruta_img = os.path.join(carpeta_salida, nombre_img)
            
            if not os.path.exists(ruta_img):
                with open(ruta_img, "wb") as f:
                    f.write(base_image["image"])
            
            imagenes_pagina.append({
                "ruta": ruta_img,
                "rect": rect,
                "x_center": (rect.x0 + rect.x1) / 2,
                "y_center": (rect.y0 + rect.y1) / 2,
                "y_bottom": rect.y1,
                "usado": False  # Para evitar usar la misma imagen en múltiples productos
            })

        # 2. Extraer bloques de texto
        bloques = pagina.get_text("dict")["blocks"]
        
        # Buscar productos (bloques con SKU y precio)
        productos_pagina = []
        
        for bloque in bloques:
            if bloque["type"] != 0:  # Solo texto
                continue
            
            # Reconstruir texto del bloque
            texto_bloque = ""
            for linea in bloque.get("lines", []):
                for span in linea.get("spans", []):
                    texto_bloque += span["text"] + " "
                texto_bloque += "\n"
            
            texto_bloque = texto_bloque.strip()
            if not texto_bloque:
                continue
            
            # Detectar si es un encabezado de categoría (texto grande sin precio)
            es_categoria = False
            for linea in bloque.get("lines", []):
                for span in linea.get("spans", []):
                    # Texto grande (> 14pt) sin precio podría ser categoría
                    if span.get("size", 12) > 16 and "$" not in span["text"]:
                        texto_cat = span["text"].strip()
                        if len(texto_cat) > 3 and texto_cat.isupper():
                            categoria_actual = texto_cat
                            es_categoria = True
            
            if es_categoria:
                continue
            
            # Detectar producto: debe tener SKU y precio
            tiene_sku = "SKU:" in texto_bloque or "REF:" in texto_bloque
            tiene_precio = "$" in texto_bloque
            
            if tiene_sku and tiene_precio:
                # Coordenadas del bloque de texto
                bbox = bloque["bbox"]
                x0, y0, x1, y1 = bbox
                
                productos_pagina.append({
                    "texto": texto_bloque,
                    "bbox": bbox,
                    "x_center": (x0 + x1) / 2,
                    "y_top": y0,
                    "y_center": (y0 + y1) / 2
                })
        
        # 3. Buscar título para cada producto (bloque de texto ARRIBA del SKU/precio)
        for prod in productos_pagina:
            titulo = "Producto sin título"
            
            # Buscar bloques de texto ARRIBA de este producto
            for bloque in bloques:
                if bloque["type"] != 0:
                    continue
                
                bbox = bloque["bbox"]
                bx0, by0, bx1, by1 = bbox
                
                # El título debe estar ARRIBA del producto
                if by1 > prod["y_top"]:
                    continue
                
                # Distancia vertical
                distancia_v = prod["y_top"] - by1
                
                # Solapamiento horizontal
                solapamiento = min(bx1, prod["bbox"][2]) - max(bx0, prod["bbox"][0])
                
                # Si está cerca verticalmente (< 80px) y hay solapamiento horizontal
                if distancia_v < 80 and solapamiento > 0:
                    texto_titulo = ""
                    for linea in bloque.get("lines", []):
                        for span in linea.get("spans", []):
                            texto_titulo += span["text"] + " "
                    
                    texto_titulo = texto_titulo.strip()
                    
                    # Filtrar si es un SKU o precio
                    if texto_titulo and not ("SKU:" in texto_titulo or "$" in texto_titulo):
                        titulo = texto_titulo
                        break
            
            prod["titulo"] = titulo
        
        # 4. Vincular UNA imagen principal a cada producto
        for prod in productos_pagina:
            mejor_imagen = None
            mejor_distancia = float('inf')
            
            for img in imagenes_pagina:
                if img["usado"]:
                    continue
                
                # La imagen debe estar ARRIBA o al mismo nivel que el texto
                if img["y_bottom"] > prod["y_top"] + 50:
                    continue
                
                # Distancia vertical desde el centro de la imagen al top del texto
                distancia_v = abs(prod["y_top"] - img["y_center"])
                
                # Distancia horizontal entre centros
                distancia_h = abs(prod["x_center"] - img["x_center"])
                
                # Priorizar cercanía vertical, luego horizontal
                distancia_total = distancia_v + (distancia_h * 0.5)
                
                if distancia_total < mejor_distancia and distancia_v < 200:
                    mejor_distancia = distancia_total
                    mejor_imagen = img
            
            if mejor_imagen:
                mejor_imagen["usado"] = True
                prod["imagen"] = mejor_imagen["ruta"]
            else:
                prod["imagen"] = None
        
        # 5. Parsear datos y agregar a la lista
        for prod in productos_pagina:
            datos = parsear_info_producto(prod["texto"])
            datos["title"] = prod["titulo"]
            datos["pagina"] = num_pagina + 1
            datos["categoria"] = categoria_actual
            
            # Solo una imagen principal
            if prod["imagen"]:
                datos["imagenes"] = [prod["imagen"]]
            else:
                datos["imagenes"] = []
            
            # Solo agregar si tiene SKU válido
            if datos.get("sku"):
                productos.append(datos)

    return productos


def parsear_info_producto(texto):
    """Extrae SKU y precio del texto del producto."""
    data = {"raw_text": texto}
    
    # SKU
    sku_match = re.search(r'SKU:\s*([A-Za-z0-9]+)', texto)
    if sku_match:
        data["sku"] = sku_match.group(1).strip()
    else:
        ref_match = re.search(r'REF:?\s*([A-Za-z0-9]+)', texto)
        if ref_match:
            data["sku"] = ref_match.group(1).strip()

    # Precios - buscar el precio de venta (el más alto)
    precios = re.findall(r'\$\s?([\d,.]+)', texto)
    precios_limpios = []
    for p in precios:
        try:
            val = int(re.sub(r'[^\d]', '', p))
            precios_limpios.append(val)
        except:
            pass
    
    if precios_limpios:
        data["price"] = max(precios_limpios)
    
    return data


def limpiar_texto(texto):
    """Corrige problemas de encoding en el texto."""
    if not texto:
        return texto
    # Normalizar caracteres especiales
    import unicodedata
    texto = unicodedata.normalize('NFKC', texto)
    return texto


def generar_productos_medusa(productos):
    """Convierte los productos extraídos al formato de Medusa."""
    productos_medusa = []
    categorias_unicas = set()
    
    for prod in productos:
        # Limpiar textos
        prod["title"] = limpiar_texto(prod.get("title", ""))
        prod["categoria"] = limpiar_texto(prod.get("categoria", "General"))
        # Generar handle único
        handle = re.sub(r'[^a-z0-9]+', '-', prod["title"].lower()).strip('-')
        if not handle:
            handle = f"producto-{prod.get('sku', 'sin-sku')}"
        
        # Asegurar handle único
        handle_base = handle
        contador = 1
        handles_existentes = [p.get("handle") for p in productos_medusa]
        while handle in handles_existentes:
            handle = f"{handle_base}-{contador}"
            contador += 1
        
        # Preparar imágenes para Medusa
        imagenes = []
        for img_path in prod.get("imagenes", []):
            # Convertir ruta local a URL del servidor
            nombre_archivo = os.path.basename(img_path)
            url = f"http://localhost:9000/static/product-images/{nombre_archivo}"
            imagenes.append({"url": url})
        
        # Agregar categoría
        categoria = prod.get("categoria", "General")
        categorias_unicas.add(categoria)
        
        producto_medusa = {
            "title": prod["title"],
            "handle": handle,
            "description": f"Accesorio de joyería - {categoria}",
            "status": "published",
            "categoria": categoria,
            "images": imagenes,
            "options": [
                {
                    "title": "Default",
                    "values": ["One Size"]
                }
            ],
            "variants": [
                {
                    "title": "One Size",
                    "sku": prod.get("sku", ""),
                    "options": {
                        "Default": "One Size"
                    },
                    "prices": [
                        {
                            "amount": prod.get("price", 0),
                            "currency_code": "cop"
                        }
                    ],
                    "manage_inventory": True,
                    "allow_backorder": False,
                    "inventory_quantity": 100
                }
            ]
        }
        
        productos_medusa.append(producto_medusa)
    
    return productos_medusa, list(categorias_unicas)


if __name__ == "__main__":
    ruta = r"C:\projects\ecommerce\catalogos\Catalogo_Mayorista_Sublime_accesorios (1).pdf"
    print(f"Procesando: {ruta}")
    
    try:
        # Extraer productos
        productos = extraer_productos_mejorado(ruta)
        print(f"\nSe extrajeron {len(productos)} productos.")
        
        # Guardar productos crudos
        with open("productos_extraidos_v2.json", "w", encoding="utf-8") as f:
            json.dump(productos, f, indent=2, ensure_ascii=False)
        print("Guardado: productos_extraidos_v2.json")
        
        # Convertir a formato Medusa
        productos_medusa, categorias = generar_productos_medusa(productos)
        print(f"Categorías encontradas: {categorias}")
        
        with open("productos_medusa_v2.json", "w", encoding="utf-8") as f:
            json.dump(productos_medusa, f, indent=2, ensure_ascii=False)
        print("Guardado: productos_medusa_v2.json")
        
        # Mostrar resumen
        print(f"\n--- RESUMEN ---")
        print(f"Total productos: {len(productos_medusa)}")
        print(f"Categorías: {categorias}")
        print(f"Productos con imagen: {sum(1 for p in productos_medusa if p['images'])}")
        print(f"Productos sin imagen: {sum(1 for p in productos_medusa if not p['images'])}")
        
    except Exception as e:
        import traceback
        print(f"Error: {e}")
        traceback.print_exc()
