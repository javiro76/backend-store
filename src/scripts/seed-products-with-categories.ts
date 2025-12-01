import { CreateInventoryLevelInput, ExecArgs } from "@medusajs/framework/types";
import {
    ContainerRegistrationKeys,
    Modules,
    ProductStatus,
} from "@medusajs/framework/utils";
import {
    createInventoryLevelsWorkflow,
    createProductCategoriesWorkflow,
    createProductsWorkflow,
} from "@medusajs/medusa/core-flows";
import { productsData, categoriesData } from "./products-data";

export default async function seedProductsWithCategories({ container }: ExecArgs) {
    const logger = container.resolve(ContainerRegistrationKeys.LOGGER);
    const query = container.resolve(ContainerRegistrationKeys.QUERY);
    const salesChannelModuleService = container.resolve(Modules.SALES_CHANNEL);
    const fulfillmentModuleService = container.resolve(Modules.FULFILLMENT);

    logger.info("Iniciando siembra de productos con categorías...");

    // Obtener el sales channel existente
    const [defaultSalesChannel] = await salesChannelModuleService.listSalesChannels({
        name: "Default Sales Channel",
    });

    if (!defaultSalesChannel) {
        throw new Error("No se encontró el Default Sales Channel. Ejecuta primero el seed principal.");
    }

    // Obtener el shipping profile existente
    const shippingProfiles = await fulfillmentModuleService.listShippingProfiles({
        type: "default",
    });

    if (!shippingProfiles.length) {
        throw new Error("No se encontró el Shipping Profile. Ejecuta primero el seed principal.");
    }

    const shippingProfile = shippingProfiles[0];

    // Crear categorías
    logger.info(`Creando ${categoriesData.length} categorías...`);
    const { result: categoryResult } = await createProductCategoriesWorkflow(container).run({
        input: {
            product_categories: categoriesData.map((catName: string) => ({
                name: catName,
                is_active: true,
            })),
        },
    });

    // Crear mapa de categorías por nombre
    const categoryMap: Record<string, string> = {};
    for (const cat of categoryResult) {
        categoryMap[cat.name] = cat.id;
    }
    logger.info(`Categorías creadas: ${Object.keys(categoryMap).join(", ")}`);

    // Obtener stock location
    const { data: stockLocations } = await query.graph({
        entity: "stock_location",
        fields: ["id"],
    });

    if (!stockLocations.length) {
        throw new Error("No se encontró Stock Location. Ejecuta primero el seed principal.");
    }

    const stockLocation = stockLocations[0];

    // Preparar productos con categorías
    const productsWithIds = productsData.map((product: any) => {
        const categoryId = categoryMap[product.categoria] || categoryMap["General"];

        return {
            title: product.title,
            handle: product.handle,
            description: product.description,
            status: ProductStatus.PUBLISHED,
            shipping_profile_id: shippingProfile.id,
            images: product.images,
            options: product.options,
            sales_channels: [
                {
                    id: defaultSalesChannel.id,
                },
            ],
            category_ids: categoryId ? [categoryId] : [],
            variants: product.variants.map((v: any) => ({
                title: v.title,
                sku: v.sku,
                options: v.options,
                prices: v.prices,
                manage_inventory: true,
            })),
        };
    });

    logger.info(`Preparados ${productsWithIds.length} productos para crear.`);

    // Crear productos en lotes
    const batchSize = 10;
    for (let i = 0; i < productsWithIds.length; i += batchSize) {
        const batch = productsWithIds.slice(i, i + batchSize);
        const loteNum = Math.floor(i / batchSize) + 1;
        const totalLotes = Math.ceil(productsWithIds.length / batchSize);

        logger.info(`Creando lote ${loteNum} de ${totalLotes} (${batch.length} productos)...`);

        try {
            await createProductsWorkflow(container).run({
                input: {
                    products: batch,
                },
            });
            logger.info(`Lote ${loteNum} creado exitosamente.`);
        } catch (error: any) {
            logger.error(`Error creando lote ${loteNum}: ${error.message}`);
        }
    }

    logger.info("Productos creados. Configurando inventario...");

    // Obtener inventory items recién creados
    const { data: inventoryItems } = await query.graph({
        entity: "inventory_item",
        fields: ["id"],
    });

    const inventoryLevels: CreateInventoryLevelInput[] = [];
    for (const inventoryItem of inventoryItems) {
        // Verificar si ya existe un inventory level para este item
        const { data: existingLevels } = await query.graph({
            entity: "inventory_level",
            fields: ["id"],
            filters: {
                inventory_item_id: inventoryItem.id,
                location_id: stockLocation.id,
            },
        });

        if (!existingLevels.length) {
            inventoryLevels.push({
                location_id: stockLocation.id,
                stocked_quantity: 100,
                inventory_item_id: inventoryItem.id,
            });
        }
    }

    if (inventoryLevels.length > 0) {
        await createInventoryLevelsWorkflow(container).run({
            input: {
                inventory_levels: inventoryLevels,
            },
        });
        logger.info(`Creados ${inventoryLevels.length} niveles de inventario.`);
    }

    logger.info("¡Siembra de productos con categorías completada!");
}
