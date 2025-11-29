"""
Script para agregar imágenes adicionales a productos existentes en Medusa.
Analiza las imágenes disponibles y las asocia a productos basándose en proximidad
en las páginas del PDF original.

Este script:
1. Lee los productos existentes de la base de datos
2. Para cada producto, busca imágenes adicionales de la misma página
3. Agrega las imágenes adicionales via la API de Medusa
"""

import os
import re
import json
import requests
from collections import defaultdict

# Configuración
CARPETA_IMAGENES = "imagenes_productos"
PRODUCTOS_JSON = "productos_medusa_v2.json"
MEDUSA_URL = "http://localhost:9000"
ADMIN_EMAIL = "admin@medusa-test.com"
ADMIN_PASSWORD = "supersecret"

def obtener_token_admin():
    """Obtiene el token de autenticación del admin de Medusa."""
    try:
        response = requests.post(
            f"{MEDUSA_URL}/auth/user/emailpass",
            json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
        )
        if response.status_code == 200:
            return response.json().get("token")
        else:
            print(f"Error de autenticación: {response.status_code}")
            print(response.text)
            return None
    except Exception as e:
        print(f"Error conectando a Medusa: {e}")
        return None


def obtener_productos_medusa(token):
    """Obtiene la lista de productos de Medusa con sus imágenes actuales."""
    headers = {"Authorization": f"Bearer {token}"}
    productos = []
    offset = 0
    limit = 100
    
    while True:
        response = requests.get(
            f"{MEDUSA_URL}/admin/products",
            headers=headers,
            params={"offset": offset, "limit": limit, "fields": "id,title,handle,images"}
        )
        
        if response.status_code != 200:
            print(f"Error obteniendo productos: {response.status_code}")
            break
        
        data = response.json()
        productos.extend(data.get("products", []))
        
        if len(data.get("products", [])) < limit:
            break
        
        offset += limit
    
    return productos


def indexar_imagenes_por_pagina(carpeta):
    """Indexa todas las imágenes por página del PDF."""
    imagenes_por_pagina = defaultdict(list)
    
    for archivo in os.listdir(carpeta):
        if archivo.endswith(('.jpeg', '.jpg', '.png')):
            # Formato: p{pagina}_img_{index}.{ext}
            match = re.match(r'p(\d+)_img_(\d+)\.(jpeg|jpg|png)', archivo)
            if match:
                pagina = int(match.group(1))
                index = int(match.group(2))
                ruta_completa = os.path.join(carpeta, archivo)
                imagenes_por_pagina[pagina].append({
                    "archivo": archivo,
                    "ruta": ruta_completa,
                    "index": index
                })
    
    # Ordenar imágenes por índice dentro de cada página
    for pagina in imagenes_por_pagina:
        imagenes_por_pagina[pagina].sort(key=lambda x: x["index"])
    
    return imagenes_por_pagina


def cargar_productos_originales():
    """Carga el JSON de productos original para obtener la página de cada producto."""
    with open(PRODUCTOS_JSON, 'r', encoding='utf-8') as f:
        return json.load(f)


def extraer_pagina_de_imagen(url_imagen):
    """Extrae el número de página de la URL de la imagen."""
    match = re.search(r'p(\d+)_', url_imagen)
    if match:
        return int(match.group(1))
    return None


def encontrar_imagenes_adicionales(imagen_actual, imagenes_pagina, max_imagenes=3):
    """
    Encuentra imágenes adicionales cercanas a la imagen principal del producto.
    
    Estrategia:
    - Las imágenes de un mismo producto suelen estar cerca en el orden del PDF
    - Buscamos imágenes adyacentes al índice de la imagen principal
    """
    if not imagenes_pagina:
        return []
    
    # Encontrar el índice de la imagen actual
    archivo_actual = os.path.basename(imagen_actual)
    indice_actual = None
    
    for i, img in enumerate(imagenes_pagina):
        if img["archivo"] == archivo_actual:
            indice_actual = i
            break
    
    if indice_actual is None:
        return []
    
    imagenes_adicionales = []
    
    # Buscar imágenes cercanas (1-3 posiciones antes y después)
    for offset in [1, -1, 2, -2, 3]:
        nuevo_indice = indice_actual + offset
        if 0 <= nuevo_indice < len(imagenes_pagina):
            img = imagenes_pagina[nuevo_indice]
            if img["archivo"] != archivo_actual:
                imagenes_adicionales.append(img["archivo"])
                if len(imagenes_adicionales) >= max_imagenes:
                    break
    
    return imagenes_adicionales


def agregar_imagen_producto(token, product_id, url_imagen):
    """Agrega una imagen a un producto existente en Medusa."""
    headers = {"Authorization": f"Bearer {token}"}
    
    # Primero obtenemos las imágenes actuales
    response = requests.get(
        f"{MEDUSA_URL}/admin/products/{product_id}",
        headers=headers
    )
    
    if response.status_code != 200:
        return False
    
    producto = response.json().get("product", {})
    imagenes_actuales = producto.get("images", [])
    
    # Verificar si la imagen ya existe
    urls_actuales = [img.get("url", "") for img in imagenes_actuales]
    if url_imagen in urls_actuales:
        return True  # Ya existe
    
    # Agregar la nueva imagen
    nuevas_imagenes = urls_actuales + [url_imagen]
    
    response = requests.post(
        f"{MEDUSA_URL}/admin/products/{product_id}",
        headers=headers,
        json={"images": nuevas_imagenes}
    )
    
    return response.status_code == 200


def main():
    print("=" * 60)
    print("Agregando imágenes adicionales a productos de Medusa")
    print("=" * 60)
    
    # 1. Autenticar
    print("\n1. Autenticando con Medusa...")
    token = obtener_token_admin()
    if not token:
        print("Error: No se pudo autenticar")
        return
    print("   ✓ Autenticación exitosa")
    
    # 2. Indexar imágenes por página
    print("\n2. Indexando imágenes disponibles...")
    imagenes_por_pagina = indexar_imagenes_por_pagina(CARPETA_IMAGENES)
    total_imagenes = sum(len(imgs) for imgs in imagenes_por_pagina.values())
    print(f"   ✓ {total_imagenes} imágenes en {len(imagenes_por_pagina)} páginas")
    
    # 3. Obtener productos de Medusa
    print("\n3. Obteniendo productos de Medusa...")
    productos_medusa = obtener_productos_medusa(token)
    print(f"   ✓ {len(productos_medusa)} productos encontrados")
    
    # 4. Procesar cada producto
    print("\n4. Procesando productos para agregar imágenes adicionales...")
    
    productos_actualizados = 0
    imagenes_agregadas = 0
    errores = 0
    
    for producto in productos_medusa:
        product_id = producto.get("id")
        titulo = producto.get("title", "")
        imagenes = producto.get("images", [])
        
        if not imagenes:
            continue
        
        # Obtener la página de la imagen principal
        imagen_principal = imagenes[0].get("url", "")
        pagina = extraer_pagina_de_imagen(imagen_principal)
        
        if pagina is None:
            continue
        
        # Buscar imágenes adicionales
        imagenes_pagina = imagenes_por_pagina.get(pagina, [])
        adicionales = encontrar_imagenes_adicionales(imagen_principal, imagenes_pagina)
        
        if adicionales:
            producto_actualizado = False
            for archivo in adicionales:
                url_nueva = f"http://localhost:9000/static/product-images/{archivo}"
                
                # Verificar que la imagen no esté ya agregada
                urls_existentes = [img.get("url", "") for img in imagenes]
                if url_nueva not in urls_existentes:
                    if agregar_imagen_producto(token, product_id, url_nueva):
                        imagenes_agregadas += 1
                        producto_actualizado = True
                    else:
                        errores += 1
            
            if producto_actualizado:
                productos_actualizados += 1
                print(f"   ✓ {titulo}: +{len(adicionales)} imágenes")
    
    # 5. Resumen
    print("\n" + "=" * 60)
    print("RESUMEN")
    print("=" * 60)
    print(f"Productos actualizados: {productos_actualizados}")
    print(f"Imágenes agregadas: {imagenes_agregadas}")
    print(f"Errores: {errores}")


if __name__ == "__main__":
    main()
