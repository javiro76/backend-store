/**
 * Script para extraer y actualizar el material de cada producto.
 * 
 * Lee el archivo productos_extraidos.json, extrae el material de los paréntesis
 * en raw_text, y actualiza el campo 'material' en la base de datos.
 * 
 * Ejecutar con: npx medusa exec src/scripts/update-product-materials.ts
 */

import { ExecArgs } from "@medusajs/framework/types";
import {
    ContainerRegistrationKeys,
    Modules,
} from "@medusajs/framework/utils";
import * as fs from "fs";
import * as path from "path";

interface ProductoExtraido {
    raw_text: string;
    sku: string;
    price: number;
    title: string;
    pagina: number;
    imagenes: string[];
}

// Extrae el material del texto raw (contenido entre paréntesis)
function extractMaterial(rawText: string): string | null {
    // Buscar contenido entre paréntesis después de SKU
    const match = rawText.match(/\(([^)]+)\)/);
    if (match && match[1]) {
        // Limpiar y capitalizar
        let material = match[1].trim();
        // Capitalizar primera letra
        material = material.charAt(0).toUpperCase() + material.slice(1);
        return material;
    }
    return null;
}

export default async function updateProductMaterials({ container }: ExecArgs) {
    const logger = container.resolve(ContainerRegistrationKeys.LOGGER);
    const productModuleService = container.resolve(Modules.PRODUCT);

    logger.info("=".repeat(60));
    logger.info("Actualizando materiales de productos");
    logger.info("=".repeat(60));

    // 1. Leer el archivo JSON original
    const jsonPath = path.join(process.cwd(), "pdf-tools", "productos_extraidos.json");

    if (!fs.existsSync(jsonPath)) {
        logger.error(`Archivo no encontrado: ${jsonPath}`);
        return;
    }

    const productosExtraidos: ProductoExtraido[] = JSON.parse(
        fs.readFileSync(jsonPath, "utf-8")
    );

    logger.info(`\n1. Leyendo ${productosExtraidos.length} productos del JSON...`);

    // 2. Crear mapa de SKU -> Material
    const materialPorSku = new Map<string, string>();

    for (const producto of productosExtraidos) {
        const material = extractMaterial(producto.raw_text);
        if (material && producto.sku) {
            materialPorSku.set(producto.sku, material);
        }
    }

    logger.info(`   ✓ ${materialPorSku.size} materiales extraídos`);

    // Mostrar algunos ejemplos
    logger.info("\n   Ejemplos de materiales extraídos:");
    let count = 0;
    for (const [sku, material] of materialPorSku) {
        if (count < 5) {
            logger.info(`   - ${sku}: "${material}"`);
            count++;
        } else break;
    }

    // 3. Obtener todos los productos de la base de datos
    logger.info("\n2. Obteniendo productos de la base de datos...");
    const products = await productModuleService.listProducts(
        {},
        {
            relations: ["variants"],
            take: 1000,
        }
    );
    logger.info(`   ✓ ${products.length} productos encontrados`);

    // 4. Actualizar cada producto con su material
    logger.info("\n3. Actualizando materiales...");
    let updated = 0;
    let skipped = 0;
    let notFound = 0;

    for (const product of products) {
        // Obtener SKU del producto (de la primera variante)
        const variant = product.variants?.[0];
        if (!variant?.sku) {
            skipped++;
            continue;
        }

        const material = materialPorSku.get(variant.sku);

        if (!material) {
            notFound++;
            continue;
        }

        // Verificar si ya tiene el mismo material
        if (product.material === material) {
            skipped++;
            continue;
        }

        // Actualizar el producto
        try {
            await productModuleService.updateProducts(product.id, {
                material: material,
            });
            updated++;

            if (updated <= 10) {
                logger.info(`   ✓ ${variant.sku}: "${material}"`);
            }
        } catch (error) {
            logger.error(`   ✗ Error actualizando ${variant.sku}: ${error}`);
        }
    }

    if (updated > 10) {
        logger.info(`   ... y ${updated - 10} más`);
    }

    logger.info("\n" + "=".repeat(60));
    logger.info("RESUMEN:");
    logger.info(`   ✓ ${updated} productos actualizados con material`);
    logger.info(`   ○ ${skipped} productos omitidos (ya tenían material o sin variante)`);
    logger.info(`   ✗ ${notFound} productos sin material en el JSON`);
    logger.info("=".repeat(60));

    return {
        updated,
        skipped,
        notFound,
    };
}
