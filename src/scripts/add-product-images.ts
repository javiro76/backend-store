/**
 * Script para agregar imágenes adicionales a productos existentes.
 * 
 * Estrategia:
 * 1. Para cada producto, obtener la imagen actual
 * 2. Basándose en la página del PDF, buscar otras imágenes de esa página
 * 3. Agregar las imágenes cercanas como imágenes adicionales del producto
 * 
 * Ejecutar con: npx medusa exec src/scripts/add-product-images.ts
 */

import { ExecArgs } from "@medusajs/framework/types";
import {
    ContainerRegistrationKeys,
    Modules,
} from "@medusajs/framework/utils";
import * as fs from "fs";
import * as path from "path";

// Configuración
const IMAGES_FOLDER = "static/product-images";
const MAX_IMAGES_PER_PRODUCT = 4; // Máximo de imágenes por producto (incluyendo la principal)

interface ImageInfo {
    filename: string;
    page: number;
    index: number;
    fullPath: string;
    url: string;
}

export default async function addProductImages({ container }: ExecArgs) {
    const logger = container.resolve(ContainerRegistrationKeys.LOGGER);
    const productModuleService = container.resolve(Modules.PRODUCT);

    logger.info("=".repeat(60));
    logger.info("Agregando imágenes adicionales a productos existentes");
    logger.info("=".repeat(60));

    // 1. Indexar todas las imágenes disponibles por página
    logger.info("\n1. Indexando imágenes disponibles...");
    const imagesByPage = indexImagesByPage(IMAGES_FOLDER);
    const totalImages = Object.values(imagesByPage).reduce((acc, imgs) => acc + imgs.length, 0);
    logger.info(`   ✓ ${totalImages} imágenes en ${Object.keys(imagesByPage).length} páginas`);

    // 2. Obtener todos los productos
    logger.info("\n2. Obteniendo productos de la base de datos...");
    const products = await productModuleService.listProducts(
        {},
        {
            relations: ["images"],
            take: 1000,
        }
    );
    logger.info(`   ✓ ${products.length} productos encontrados`);

    // 3. Procesar cada producto
    logger.info("\n3. Procesando productos para agregar imágenes adicionales...");

    let productsUpdated = 0;
    let imagesAdded = 0;
    let productsSkipped = 0;

    for (const product of products) {
        // Obtener la imagen actual
        const currentImages = product.images || [];

        if (currentImages.length === 0) {
            productsSkipped++;
            continue;
        }

        // Si ya tiene múltiples imágenes, saltar
        if (currentImages.length >= MAX_IMAGES_PER_PRODUCT) {
            continue;
        }

        // Extraer la página de la imagen principal
        const mainImageUrl = currentImages[0]?.url || "";
        const pageMatch = mainImageUrl.match(/p(\d+)_/);

        if (!pageMatch) {
            continue;
        }

        const page = parseInt(pageMatch[1]);
        const pageImages = imagesByPage[page] || [];

        if (pageImages.length <= 1) {
            continue;
        }

        // Encontrar imágenes adicionales
        const mainFilename = path.basename(mainImageUrl);
        const additionalImages = findAdditionalImages(
            mainFilename,
            pageImages,
            MAX_IMAGES_PER_PRODUCT - currentImages.length
        );

        if (additionalImages.length === 0) {
            continue;
        }

        // Agregar las imágenes al producto
        try {
            const allImageUrls = [
                ...currentImages.map(img => img.url),
                ...additionalImages.map(img => img.url)
            ];

            await productModuleService.updateProducts(product.id, {
                images: allImageUrls.map((url, idx) => ({ url, rank: idx })),
            });

            productsUpdated++;
            imagesAdded += additionalImages.length;

            logger.info(`   ✓ ${product.title}: +${additionalImages.length} imágenes`);
        } catch (error) {
            logger.error(`   ✗ Error actualizando ${product.title}: ${error}`);
        }
    }

    // 4. Resumen
    logger.info("\n" + "=".repeat(60));
    logger.info("RESUMEN");
    logger.info("=".repeat(60));
    logger.info(`Productos actualizados: ${productsUpdated}`);
    logger.info(`Imágenes agregadas: ${imagesAdded}`);
    logger.info(`Productos sin imagen: ${productsSkipped}`);
    logger.info(`Productos sin cambios: ${products.length - productsUpdated - productsSkipped}`);
}

/**
 * Indexa todas las imágenes por página del PDF
 */
function indexImagesByPage(folder: string): Record<number, ImageInfo[]> {
    const imagesByPage: Record<number, ImageInfo[]> = {};

    if (!fs.existsSync(folder)) {
        return imagesByPage;
    }

    const files = fs.readdirSync(folder);

    for (const file of files) {
        // Formato: p{pagina}_img_{index}.{ext} o p{pagina}_prod_{index}.{ext}
        const match = file.match(/p(\d+)_(img|prod)_(\d+)\.(jpeg|jpg|png)/i);

        if (match) {
            const page = parseInt(match[1]);
            const index = parseInt(match[3]);

            if (!imagesByPage[page]) {
                imagesByPage[page] = [];
            }

            imagesByPage[page].push({
                filename: file,
                page,
                index,
                fullPath: path.join(folder, file),
                url: `http://localhost:9000/static/product-images/${file}`,
            });
        }
    }

    // Ordenar imágenes por índice dentro de cada página
    for (const page of Object.keys(imagesByPage)) {
        imagesByPage[parseInt(page)].sort((a, b) => a.index - b.index);
    }

    return imagesByPage;
}

/**
 * Encuentra imágenes adicionales cercanas a la imagen principal
 */
function findAdditionalImages(
    mainFilename: string,
    pageImages: ImageInfo[],
    maxAdditional: number
): ImageInfo[] {
    // Encontrar el índice de la imagen principal
    const mainIndex = pageImages.findIndex(img => img.filename === mainFilename);

    if (mainIndex === -1) {
        return [];
    }

    const additional: ImageInfo[] = [];

    // Buscar imágenes cercanas (adelante y atrás)
    const offsets = [1, -1, 2, -2, 3, -3];

    for (const offset of offsets) {
        const newIndex = mainIndex + offset;

        if (newIndex >= 0 && newIndex < pageImages.length) {
            const img = pageImages[newIndex];

            // Evitar la imagen principal
            if (img.filename !== mainFilename) {
                additional.push(img);

                if (additional.length >= maxAdditional) {
                    break;
                }
            }
        }
    }

    return additional;
}
