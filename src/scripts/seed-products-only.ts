import { CreateInventoryLevelInput, ExecArgs } from "@medusajs/framework/types";
import {
    ContainerRegistrationKeys,
    Modules,
    ProductStatus,
} from "@medusajs/framework/utils";
import {
    createInventoryLevelsWorkflow,
    createProductsWorkflow,
} from "@medusajs/medusa/core-flows";
import { productsData } from "./products-data";

export default async function seedProductsOnly({ container }: ExecArgs) {
    const logger = container.resolve(ContainerRegistrationKeys.LOGGER);
    const query = container.resolve(ContainerRegistrationKeys.QUERY);
    const salesChannelModuleService = container.resolve(Modules.SALES_CHANNEL);
    const fulfillmentModuleService = container.resolve(Modules.FULFILLMENT);

    logger.info("Iniciando siembra de productos desde PDF...");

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

    // Obtener categoría existente o usar la primera disponible
    const { data: categories } = await query.graph({
        entity: "product_category",
        fields: ["id", "name"],
    });

    if (!categories.length) {
        throw new Error("No se encontraron categorías. Ejecuta primero el seed principal.");
    }

    const defaultCategory = categories[0];
    logger.info(`Usando categoría: ${defaultCategory.name}`);

    // Preparar productos importados
    const productsWithIds = productsData.map((product) => ({
        title: product.title,
        handle: product.handle,
        description: product.description || "Accesorio de joyería",
        status: ProductStatus.PUBLISHED,
        shipping_profile_id: shippingProfile.id,
        images: product.images,
        options: product.options,
        sales_channels: [
            {
                id: defaultSalesChannel.id,
            },
        ],
        category_ids: [defaultCategory.id],
        variants: product.variants.map((v: any) => ({
            title: v.title,
            sku: v.sku,
            options: v.options,
            prices: v.prices,
            manage_inventory: true,
        })),
    }));

    logger.info(`Preparados ${productsWithIds.length} productos para crear.`);

    // Crear productos en lotes para evitar timeouts
    const batchSize = 10;
    for (let i = 0; i < productsWithIds.length; i += batchSize) {
        const batch = productsWithIds.slice(i, i + batchSize);
        logger.info(`Creando lote ${Math.floor(i / batchSize) + 1} de ${Math.ceil(productsWithIds.length / batchSize)} (${batch.length} productos)...`);

        try {
            await createProductsWorkflow(container).run({
                input: {
                    products: batch,
                },
            });
            logger.info(`Lote ${Math.floor(i / batchSize) + 1} creado exitosamente.`);
        } catch (error: any) {
            logger.error(`Error creando lote ${Math.floor(i / batchSize) + 1}: ${error.message}`);
            // Continuar con el siguiente lote
        }
    }

    logger.info("Productos creados. Configurando inventario...");

    // Obtener stock location
    const { data: stockLocations } = await query.graph({
        entity: "stock_location",
        fields: ["id"],
    });

    if (!stockLocations.length) {
        throw new Error("No se encontró Stock Location. Ejecuta primero el seed principal.");
    }

    const stockLocation = stockLocations[0];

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

    logger.info("¡Siembra de productos completada!");
}
