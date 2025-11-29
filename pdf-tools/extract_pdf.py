import fitz  # PyMuPDF
import os
import re
import json

def extraer_productos_vinculados(ruta_pdf, carpeta_salida="imagenes_productos"):
    if not os.path.exists(carpeta_salida):
        os.makedirs(carpeta_salida)

    doc = fitz.open(ruta_pdf)
    productos = []

    for num_pagina, pagina in enumerate(doc):
        # 1. Obtener todas las imágenes de la página con sus coordenadas
        lista_imagenes = pagina.get_images(full=True)
        imagenes_info = []
        
        for img_index, img in enumerate(lista_imagenes):
            xref = img[0]
            rects = pagina.get_image_rects(xref)
            if not rects: continue
            
            rect = rects[0]
            
            # Guardar imagen si no existe (para ahorrar tiempo en re-ejecuciones)
            base_image = doc.extract_image(xref)
            ext = base_image["ext"]
            nombre_img = f"p{num_pagina+1}_prod_{img_index}.{ext}"
            ruta_img = os.path.join(carpeta_salida, nombre_img)
            
            if not os.path.exists(ruta_img):
                with open(ruta_img, "wb") as f:
                    f.write(base_image["image"])
                
            imagenes_info.append({
                "ruta": ruta_img,
                "rect": rect,
                "y_bottom": rect.y1,
                "x_center": (rect.x0 + rect.x1) / 2
            })

        # 2. Obtener bloques de texto y ordenarlos
        bloques = pagina.get_text("blocks")
        # Ordenar por posición vertical (y0) para procesar de arriba a abajo
        bloques.sort(key=lambda b: b[1])
        
        for i, b in enumerate(bloques):
            x0, y0, x1, y1, texto, block_no, block_type = b
            if block_type != 0: continue # Solo texto
            
            texto = texto.strip()
            if not texto: continue
            
            # CAMBIO CLAVE: Solo procesar bloques que tengan PRECIO
            # Esto evita duplicados porque solo el bloque de detalles completo tiene precio
            tiene_precio = "$" in texto
            
            if tiene_precio:
                # MEJORA: Buscar el título en los bloques anteriores (hasta 3 bloques atrás)
                # Buscar hacia atrás hasta encontrar un bloque que NO sea de detalles
                titulo = "Producto sin título"
                
                # Buscar en los últimos 3 bloques anteriores
                for j in range(1, min(4, i + 1)):
                    b_prev = bloques[i-j]
                    texto_prev = b_prev[4].strip()
                    y_prev = b_prev[3]  # y1 del bloque anterior
                    
                    # Si el bloque anterior NO tiene precio ni SKU, es candidato a título
                    if not ("SKU:" in texto_prev or "$" in texto_prev):
                        # Verificar que esté cerca verticalmente (dentro de 150px)
                        if y0 - y_prev < 150:
                            titulo = texto_prev.replace('\n', ' ')
                            break
                
                # Parsear datos
                datos = parsear_info_producto(texto)
                datos["title"] = titulo
                datos["pagina"] = num_pagina + 1
                
                # Vincular imágenes (Buscamos imágenes ENCIMA de este bloque de detalle)
                # Usamos una ventana de búsqueda más amplia hacia arriba para incluir la imagen
                imagenes_asociadas = []
                umbral_distancia = 300 # Aumentado para asegurar que coja la imagen
                
                for img in imagenes_info:
                    # Distancia desde el final de la imagen hasta el inicio del bloque de detalle
                    distancia = y0 - img["y_bottom"]
                    
                    # Condiciones:
                    # 1. Imagen está arriba (distancia > -50)
                    # 2. Imagen está cerca (distancia < umbral)
                    # 3. Solapamiento horizontal
                    solapamiento_x = max(0, min(x1, img["rect"].x1) - max(x0, img["rect"].x0))
                    
                    # Relajar condición de solapamiento si la imagen está muy cerca verticalmente
                    if -50 < distancia < umbral_distancia:
                         imagenes_asociadas.append(img["ruta"])

                datos["imagenes"] = imagenes_asociadas
                
                # Solo agregar si tiene precio o SKU válido
                if datos.get("price") or datos.get("sku"):
                    productos.append(datos)

    return productos

def parsear_info_producto(texto):
    lines = [l.strip() for l in texto.split('\n') if l.strip()]
    data = {"raw_text": texto}
    
    # SKU
    sku_match = re.search(r'SKU:\s*([^\(]+)', texto)
    if sku_match:
        data["sku"] = sku_match.group(1).strip()
    else:
        ref_match = re.search(r'REF:?\s*(\w+)', texto)
        if ref_match:
            data["sku"] = ref_match.group(1).strip()

    # Precios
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

if __name__ == "__main__":
    ruta = "C:\\projects\\ecommerce\\catalogos\\Catalogo_Mayorista_Sublime_accesorios (1).pdf"
    print(f"Procesando: {ruta}")
    try:
        resultado = extraer_productos_vinculados(ruta)
        
        archivo_salida = "productos_extraidos.json"
        with open(archivo_salida, "w", encoding="utf-8") as f:
            json.dump(resultado, f, indent=2, ensure_ascii=False)
            
        print(f"Se extrajeron {len(resultado)} productos únicos. Guardado en {archivo_salida}")
        
    except Exception as e:
        print(f"Error: {e}")