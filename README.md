# 🛍️ Sublime Accesorios - E-commerce Backend

Backend de e-commerce construido con **Medusa v2.11** para la tienda de accesorios y joyería Sublime Accesorios.

## 📋 Tabla de Contenidos

- [Requisitos](#-requisitos)
- [Instalación](#-instalación)
- [Configuración](#-configuración)
- [Ejecución](#-ejecución)
- [Scripts Disponibles](#-scripts-disponibles)
- [Estructura del Proyecto](#-estructura-del-proyecto)
- [API Endpoints](#-api-endpoints)
- [Herramientas PDF](#-herramientas-pdf)

## 🔧 Requisitos

- **Node.js** >= 20
- **Yarn** 4.6.0 (incluido via packageManager)
- **Docker** y **Docker Compose** (para PostgreSQL)
- **Git**

## 🚀 Instalación

### 1. Clonar el repositorio

```bash
git clone https://github.com/tu-usuario/my-medusa-store.git
cd my-medusa-store
```

### 2. Instalar dependencias

```bash
yarn install
```

### 3. Configurar variables de entorno

Copia el archivo de plantilla y configura las variables:

```bash
cp .env.template .env
```

Edita el archivo `.env` con los siguientes valores:

```env
# Base de datos PostgreSQL
DATABASE_URL=postgres://postgres:postgres123@localhost:5432/medusa-my-medusa-store

# CORS (ajusta según tu frontend)
STORE_CORS=http://localhost:8000,http://localhost:3000
ADMIN_CORS=http://localhost:5173,http://localhost:9000
AUTH_CORS=http://localhost:5173,http://localhost:9000

# Secretos (cambia en producción)
JWT_SECRET=supersecret
COOKIE_SECRET=supersecret

# Redis (opcional)
REDIS_URL=redis://localhost:6379
```

### 4. Iniciar la base de datos

```bash
docker-compose up -d
```

Esto levanta un contenedor de PostgreSQL en el puerto 5432.

### 5. Ejecutar migraciones y seed

```bash
# Construir el proyecto
yarn build

# Ejecutar migraciones de base de datos
npx medusa db:migrate

# Sembrar datos iniciales (usuario admin + productos)
yarn seed
```

## ⚙️ Configuración

### Base de Datos (docker-compose.yml)

```yaml
PostgreSQL 15 Alpine
├── Puerto: 5432
├── Base de datos: medusa-my-medusa-store
├── Usuario: postgres
└── Contraseña: postgres123
```

### Usuario Admin por defecto

```
Email: admin@medusa-test.com
Password: supersecret
```

## 🏃 Ejecución

### Desarrollo

```bash
yarn dev
```

El servidor estará disponible en:

- **API**: http://localhost:9000
- **Admin**: http://localhost:9000/app

### Producción

```bash
yarn build
yarn start
```

## 📜 Scripts Disponibles

| Comando                                         | Descripción                                          |
| ----------------------------------------------- | ---------------------------------------------------- |
| `yarn dev`                                      | Inicia el servidor en modo desarrollo con hot-reload |
| `yarn build`                                    | Compila el proyecto para producción                  |
| `yarn start`                                    | Inicia el servidor en modo producción                |
| `yarn seed`                                     | Ejecuta el seed principal con productos y categorías |
| `npx medusa db:migrate`                         | Ejecuta las migraciones de base de datos             |
| `npx medusa user -e admin@test.com -p password` | Crea un usuario admin                                |

### Scripts de Productos

```bash
# Sembrar solo productos
npx medusa exec src/scripts/seed-products-only.ts

# Sembrar productos con categorías
npx medusa exec src/scripts/seed-products-with-categories.ts

# Agregar imágenes a productos existentes
npx medusa exec src/scripts/add-product-images.ts

# Eliminar imágenes duplicadas
npx medusa exec src/scripts/remove-duplicate-images.ts

# Actualizar materiales de productos
npx medusa exec src/scripts/update-product-materials.ts
```

## 📁 Estructura del Proyecto

```
my-medusa-store/
├── src/
│   ├── admin/           # Extensiones del panel admin
│   ├── api/             # Endpoints personalizados
│   │   ├── admin/       # Rutas admin
│   │   └── store/       # Rutas storefront
│   ├── jobs/            # Trabajos en segundo plano
│   ├── modules/         # Módulos personalizados
│   ├── scripts/         # Scripts de seed y utilidades
│   ├── subscribers/     # Event subscribers
│   └── workflows/       # Workflows personalizados
├── static/
│   └── product-images/  # Imágenes de productos
├── pdf-tools/           # Herramientas de extracción de PDF
├── integration-tests/   # Tests de integración
├── docker-compose.yml   # Configuración de Docker
├── medusa-config.ts     # Configuración de Medusa
└── package.json
```

## 🌐 API Endpoints

### Store API (Puerto 9000)

| Método | Endpoint                  | Descripción            |
| ------ | ------------------------- | ---------------------- |
| GET    | `/store/products`         | Lista de productos     |
| GET    | `/store/products/:handle` | Detalle de producto    |
| GET    | `/store/collections`      | Colecciones            |
| GET    | `/store/categories`       | Categorías             |
| POST   | `/store/carts`            | Crear carrito          |
| GET    | `/store/custom`           | Endpoint personalizado |

### Admin API (Puerto 9000)

| Método | Endpoint           | Descripción                  |
| ------ | ------------------ | ---------------------------- |
| GET    | `/admin/products`  | Gestión de productos         |
| GET    | `/admin/orders`    | Gestión de pedidos           |
| GET    | `/admin/customers` | Gestión de clientes          |
| GET    | `/admin/custom`    | Endpoint admin personalizado |

## 🛠️ Herramientas PDF

La carpeta `pdf-tools/` contiene scripts Python para extraer productos desde catálogos PDF:

```
pdf-tools/
├── extract_pdf_v2.py              # Extrae productos del PDF
├── limpiar_json.py                # Limpia duplicados
├── agregar_imagenes_adicionales.py # Agrega imágenes extras
├── generar_products_data.py       # Genera archivo TypeScript
├── productos_extraidos_v2.json    # Datos extraídos
└── productos_medusa_v2.json       # Datos para Medusa
```

### Uso

```bash
cd pdf-tools
python -m venv venv
source venv/bin/activate  # Linux/Mac
# o: .\venv\Scripts\activate  # Windows

pip install pymupdf
python extract_pdf_v2.py
```

## 🖼️ Imágenes de Productos

Las imágenes se sirven desde `static/product-images/` y están disponibles en:

```
http://localhost:9000/static/product-images/{nombre_imagen}.jpeg
```

## 🧪 Testing

```bash
# Tests unitarios
yarn test:unit

# Tests de integración HTTP
yarn test:integration:http

# Tests de integración de módulos
yarn test:integration:modules
```

## 📦 Tecnologías

- **Medusa v2.11** - Framework de e-commerce
- **PostgreSQL 15** - Base de datos
- **TypeScript 5.6** - Lenguaje
- **Docker** - Contenedorización
- **Yarn 4** - Gestor de paquetes

## 🔗 Enlaces Útiles

- [Documentación de Medusa](https://docs.medusajs.com)
- [Medusa GitHub](https://github.com/medusajs/medusa)
- [Discord de Medusa](https://discord.com/invite/medusajs)

## 📄 Licencia

MIT
