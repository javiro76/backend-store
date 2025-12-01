/**
 * Script para eliminar imágenes duplicadas de productos.
 * 
 * Detecta duplicados basándose en el número de índice del archivo:
 * - p12_img_157.jpeg y p12_prod_157.jpeg son el mismo archivo
 * - Se mantiene solo el primero (por rank) y se eliminan los duplicados
 * 
 * Ejecutar con: npx medusa exec src/scripts/remove-duplicate-images.ts
 */

import { ExecArgs } from "@medusajs/framework/types";
import {
    ContainerRegistrationKeys,
    Modules,
} from "@medusajs/framework/utils";

// Extrae el identificador único de una imagen (página + índice)
function extractImageId(url: string): string | null {
    // Ejemplo: http://localhost:9000/static/product-images/p12_img_157.jpeg
    // Devuelve: "p12_157"
    const match = url.match(/p(\d+)_(?:img|prod)_(\d+)\.jpeg/);
    if (match) {
        return `p${match[1]}_${match[2]}`;
    }
    return null;
}

export default async function removeDuplicateImages({ container }: ExecArgs) {
    const logger = container.resolve(ContainerRegistrationKeys.LOGGER);
    const productModuleService = container.resolve(Modules.PRODUCT);

    logger.info("=".repeat(60));
    logger.info("Eliminando imágenes duplicadas de productos");
    logger.info("=".repeat(60));

    // 1. Obtener todos los productos con sus imágenes
    logger.info("\n1. Obteniendo productos con imágenes...");
    const products = await productModuleService.listProducts(
        {},
        {
            relations: ["images"],
            take: 1000,
        }
    );
    logger.info(`   ✓ ${products.length} productos encontrados`);

    let totalRemoved = 0;
    let productsUpdated = 0;

    // 2. Para cada producto, identificar y eliminar duplicados
    logger.info("\n2. Procesando productos...");

    for (const product of products) {
        const images = product.images || [];

        if (images.length <= 1) continue;

        // Ordenar por rank para mantener la primera aparición
        const sortedImages = [...images].sort((a, b) => (a.rank || 0) - (b.rank || 0));

        const seenIds = new Set<string>();
        const uniqueImages: { url: string; rank: number }[] = [];
        const duplicateCount = { before: images.length, after: 0 };

        for (let i = 0; i < sortedImages.length; i++) {
            const img = sortedImages[i];
            const imageId = extractImageId(img.url);

            if (imageId && seenIds.has(imageId)) {
                // Es un duplicado, no lo agregamos
                continue;
            }

            if (imageId) {
                seenIds.add(imageId);
            }

            uniqueImages.push({
                url: img.url,
                rank: uniqueImages.length, // Reasignar ranks secuenciales
            });
        }

        duplicateCount.after = uniqueImages.length;
        const removed = duplicateCount.before - duplicateCount.after;

        if (removed > 0) {
            // Actualizar el producto con solo las imágenes únicas
            await productModuleService.updateProducts(product.id, {
                images: uniqueImages,
            });

            totalRemoved += removed;
            productsUpdated++;
            logger.info(`   ✓ ${product.handle}: ${duplicateCount.before} → ${duplicateCount.after} imágenes (-${removed} duplicados)`);
        }
    }

    logger.info("\n" + "=".repeat(60));
    logger.info("RESUMEN:");
    logger.info(`   ✓ ${productsUpdated} productos actualizados`);
    logger.info(`   ✓ ${totalRemoved} imágenes duplicadas eliminadas`);
    logger.info("=".repeat(60));

    return {
        productsUpdated,
        totalRemoved,
    };
}
