# ⚡ TechGear - Sistema de Gestión de Pedidos y Catálogo

TechGear es una aplicación web full-stack desarrollada para la gestión de un catálogo de productos y la realización de pedidos en línea. El sistema está enfocado en la comercialización de calzado deportivo y productos tecnológicos, permitiendo a los usuarios explorar productos, agregarlos a un carrito y gestionar sus pedidos de manera sencilla.

La aplicación cuenta con una arquitectura desacoplada que integra un frontend desarrollado con Django y un backend construido con FastAPI, conectado a una base de datos MongoDB para almacenar la información de usuarios, productos y pedidos.

---

## 🌐 Enlaces de acceso

| Componente | Enlace |
|---|---|
| 🌐 Aplicación web (Frontend - Vercel) | [Visitar TechGear](https://t2-techgear-api-omega.vercel.app/) |
| ⚙️ API REST (Backend - Render) | [Consultar API](https://t2-techgear-api.onrender.com/) |
| 📚 Documentación de la API | [Swagger UI](https://t2-techgear-api.onrender.com/docs) |

---

## 🚀 Arquitectura del proyecto

El proyecto está dividido en dos componentes principales que trabajan conjuntamente:

### 1. Backend - API REST

Desarrollado con **FastAPI**, encargado de gestionar la lógica del negocio y la comunicación con la base de datos.

Sus responsabilidades principales son:

- Registrar y consultar usuarios.
- Gestionar el catálogo de productos.
- Crear y administrar pedidos.
- Validar la información recibida mediante Pydantic.
- Gestionar la autenticación y autorización mediante JWT.
- Conectarse con MongoDB para almacenar y consultar información.

### 2. Frontend - Aplicación web

Desarrollado con **Django**, encargado de presentar la información al usuario y permitir la interacción con el sistema.

Sus responsabilidades principales son:

- Mostrar el catálogo de productos.
- Gestionar el registro y el inicio de sesión.
- Permitir agregar y quitar productos del carrito.
- Actualizar las cantidades de los productos.
- Mostrar el resumen del pedido.
- Permitir la gestión de productos desde el panel administrativo.
- Comunicarse con el backend mediante solicitudes HTTP.

---

## ✨ Funcionalidades principales

### 👤 Gestión de usuarios
- Registro de nuevos usuarios.
- Inicio y cierre de sesión.
- Validación de credenciales.
- Autenticación mediante tokens JWT.
- Manejo de sesiones para mantener la información del usuario.

### 🛍️ Catálogo de productos
- Visualización de los productos disponibles.
- Consulta de información y características de cada producto.
- Visualización de precios y disponibilidad.
- Organización de los productos para facilitar su consulta.

### 🛒 Carrito de compras y pedidos
- Agregar productos al carrito.
- Aumentar o disminuir las cantidades.
- Eliminar productos del carrito.
- Seleccionar tallas cuando el producto lo requiere.
- Calcular automáticamente el subtotal y el total del pedido.
- Validar que las cantidades solicitadas no superen el inventario disponible.
- Registrar los pedidos para su posterior gestión.

### 🔐 Administración del sistema

El sistema maneja dos tipos de usuarios:

**Administrador:**
- Acceso al panel de administración.
- Crear nuevos productos.
- Editar la información de los productos.
- Eliminar productos del catálogo.
- Consultar y gestionar los pedidos.
- Aprobar o rechazar pedidos, según las opciones implementadas en el sistema.

**Cliente:**
- Consultar el catálogo.
- Seleccionar productos.
- Administrar su carrito.
- Realizar pedidos.
- Consultar la información relacionada con sus compras.

---

## 🛠️ Tecnologías utilizadas

| Tecnología | Uso |
|---|---|
| Python | Lenguaje principal de programación |
| FastAPI | Desarrollo del backend y API REST |
| Django | Desarrollo del frontend |
| MongoDB | Base de datos NoSQL |
| Pydantic | Validación de datos |
| JWT | Autenticación y autorización |
| HTML5 | Estructura de las páginas |
| CSS3 | Estilos de la aplicación |
| Bootstrap 5 | Diseño adaptable y componentes visuales |
| JavaScript | Interactividad del frontend |
| Git y GitHub | Control de versiones y trabajo colaborativo |
| Vercel | Despliegue del frontend |
| Render | Despliegue del backend |

---

## 📁 Estructura del proyecto

```text
t2_techgear_api/
│
├── techgear_api/                 # Backend - FastAPI
│   ├── main.py                   # Rutas y endpoints de la API
│   ├── models.py                 # Modelos y esquemas Pydantic
│   └── requirements.txt          # Dependencias del backend
│
└── techgear_web/                 # Frontend - Django
    ├── store/                    # Aplicación principal
    │   ├── views.py              # Vistas y lógica del frontend
    │   ├── urls.py               # Rutas de la aplicación
    │   └── ...
    │
    ├── templates/
    │   └── store/                # Plantillas HTML
    │       ├── cart.html         # Carrito de compras
    │       ├── dashboard.html    # Panel administrativo
    │       ├── login.html        # Inicio de sesión
    │       └── register.html     # Registro de usuarios
    │
    ├── manage.py                 # Administración de Django
    └── requirements.txt          # Dependencias del frontend
```

---

## ⚙️ Instalación y ejecución local

Para ejecutar el proyecto en un entorno local, sigue estos pasos:

### 1. Clonar el repositorio

```bash
git clone URL_DEL_REPOSITORIO
cd t2_techgear_api
```

### 2. Configurar el backend

```bash
cd techgear_api
python -m venv venv
```

Activar el entorno virtual:

**Windows:**
```bash
venv\Scripts\activate
```

Instalar las dependencias:

```bash
pip install -r requirements.txt
```

Ejecutar FastAPI:

```bash
uvicorn main:app --reload
```

El backend estará disponible en:

```text
http://127.0.0.1:8000
```

Documentación de la API:

```text
http://127.0.0.1:8000/docs
```

### 3. Configurar el frontend

Abrir otra terminal y ubicarse en la carpeta del frontend:

```bash
cd techgear_web
```

Crear y activar un entorno virtual si todavía no existe:

```bash
python -m venv venv
venv\Scripts\activate
```

Instalar las dependencias:

```bash
pip install -r requirements.txt
```

Ejecutar el servidor Django:

```bash
python manage.py runserver
```

El frontend estará disponible en:

```text
http://127.0.0.1:8000
```

> Nota: El proyecto requiere configurar las variables de entorno correspondientes para la conexión con MongoDB, la autenticación y la comunicación entre Django y FastAPI. También se debe verificar que ambos servicios utilicen puertos diferentes al ejecutarse simultáneamente.

---

## 🔄 Flujo general del sistema

1. El usuario ingresa a la aplicación web.
2. Puede registrarse o iniciar sesión.
3. Accede al catálogo y consulta los productos disponibles.
4. Selecciona los productos que desea comprar.
5. Agrega los productos al carrito y ajusta las cantidades.
6. El sistema valida la disponibilidad del inventario.
7. Se genera el pedido con la información correspondiente.
8. El administrador puede consultar y gestionar los pedidos desde su panel.

---

## 📱 Diseño y experiencia de usuario

La interfaz está construida utilizando plantillas HTML y componentes de Bootstrap, buscando ofrecer una navegación sencilla y adaptable a diferentes dispositivos.

Se tienen en cuenta aspectos como:

- Organización de la información.
- Facilidad de navegación.
- Diseño adaptable a diferentes tamaños de pantalla.
- Validación de formularios.
- Presentación clara del catálogo y del carrito.

---

## 👩‍💻 Desarrollo del proyecto

Este proyecto fue desarrollado como parte de un proceso de formación en desarrollo de software, aplicando conocimientos de programación backend, frontend, bases de datos, consumo de API REST, autenticación y control de versiones.

**Objetivo:** Construir una aplicación web funcional que permita administrar un catálogo de productos y gestionar pedidos mediante la integración de diferentes tecnologías.

---

---

## 🔗 Enlaces del proyecto

🌐 **Frontend - Aplicación web en Vercel:**

https://t2-techgear-api-omega.vercel.app/

⚙️ **Backend - API REST en Render:**

https://t2-techgear-api.onrender.com/

📚 **Documentación de la API - Swagger:**

https://t2-techgear-api.onrender.com/docs

---

**TechGear ⚡ | Sistema de gestión de catálogo y pedidos.**

**TechGear - Gestión de productos y pedidos.** ⚡