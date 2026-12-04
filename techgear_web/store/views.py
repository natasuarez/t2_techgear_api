import os
from decimal import Decimal, InvalidOperation

import requests
from django.contrib import messages
from django.core.cache import cache
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods, require_POST


# ==========================================
# CONFIGURACION
# ==========================================

API_URL = os.getenv(
    "API_URL",
    "https://t2-techgear-api.onrender.com"
).rstrip("/")

# (conexión, lectura) en segundos
TIMEOUT = (5, 20)

# Para el listado público: falla rápido y sirve la copia en caché
TIMEOUT_LISTADO = (3.05, 10)

CACHE_PRODUCTS_KEY = "techgear_products"
CACHE_PRODUCTS_STALE_KEY = "techgear_products_stale"
CACHE_PRODUCTS_TTL = 60                 # copia "fresca"
CACHE_PRODUCTS_STALE_TTL = 60 * 60 * 24  # copia de respaldo si la API no responde

# Sesión HTTP reutilizable: mantiene la conexión abierta (keep-alive)
# y evita repetir el handshake TLS en cada petición.
_http = requests.Session()


# ==========================================
# FUNCIONES AUXILIARES
# ==========================================

def api_request(method, endpoint, request=None, **kwargs):
    """Centraliza las peticiones a FastAPI."""
    headers = kwargs.pop("headers", {})
    timeout = kwargs.pop("timeout", TIMEOUT)

    if request:
        headers.update(obtener_headers(request))

    try:
        return _http.request(
            method,
            f"{API_URL}{endpoint}",
            headers=headers,
            timeout=timeout,
            **kwargs
        )
    except requests.exceptions.RequestException:
        return None


def obtener_headers(request):
    token = request.session.get("access_token")
    if not token:
        return {}
    return {"Authorization": f"Bearer {token}"}


def es_admin(request):
    return (
        bool(request.session.get("access_token"))
        and request.session.get("rol") == "admin"
    )


def verificar_admin(request):
    if not request.session.get("access_token"):
        messages.error(request, "Debes iniciar sesión.")
        return False

    if not es_admin(request):
        messages.error(request, "No tienes permisos de administrador.")
        return False

    return True


def obtener_productos(request=None, forzar=False):
    """
    Obtiene productos usando dos niveles de caché:
    - copia fresca (60 s) para no consultar la API en cada visita
    - copia de respaldo (24 h) por si la API no responde (p. ej. arranque en frío)
    """
    if not forzar:
        productos = cache.get(CACHE_PRODUCTS_KEY)
        if productos is not None:
            return productos

    respaldo = cache.get(CACHE_PRODUCTS_STALE_KEY, [])

    response = api_request(
        "GET",
        "/products/",
        request,
        timeout=TIMEOUT_LISTADO
    )

    if response is None or response.status_code != 200:
        return respaldo

    try:
        productos = response.json()
        if not isinstance(productos, list):
            return respaldo

        for producto in productos:
            if producto.get("id") is not None:
                producto["id"] = str(producto["id"])
            elif producto.get("_id") is not None:
                producto["id"] = str(producto["_id"])

        cache.set(CACHE_PRODUCTS_KEY, productos, CACHE_PRODUCTS_TTL)
        cache.set(CACHE_PRODUCTS_STALE_KEY, productos, CACHE_PRODUCTS_STALE_TTL)
        return productos

    except (ValueError, TypeError, AttributeError):
        return respaldo


def limpiar_cache_productos():
    # Solo se borra la copia fresca; el respaldo se conserva por si la API cae.
    cache.delete(CACHE_PRODUCTS_KEY)


def obtener_datos_producto(request):
    """Valida los datos de un producto. Lanza ValueError/InvalidOperation si son inválidos."""
    nombre = request.POST.get("nombre", "").strip()
    descripcion = request.POST.get("descripcion", "").strip()

    precio = Decimal(request.POST.get("precio", "0"))
    stock = int(request.POST.get("stock", "0"))

    if not nombre:
        raise ValueError("El nombre es obligatorio.")

    if not precio.is_finite() or precio <= 0:
        raise ValueError("El precio debe ser un número mayor que cero.")

    if stock < 0:
        raise ValueError("El stock no puede ser negativo.")

    return {
        "nombre": nombre,
        "descripcion": descripcion,
        "precio": float(precio),
        "stock": stock
    }


def construir_carrito(cart):
    """
    Devuelve (items, total) con el subtotal de cada línea calculado,
    que es lo que la plantilla espera en `item.subtotal`.
    """
    items = {}
    total = Decimal("0")

    for product_id, item in cart.items():
        try:
            precio = Decimal(str(item.get("precio", 0)))
            cantidad = int(item.get("cantidad", 0))
        except (InvalidOperation, ValueError, TypeError):
            continue

        subtotal = precio * cantidad
        items[product_id] = {**item, "subtotal": subtotal}
        total += subtotal

    return items, total


# ==========================================
# LOGIN
# ==========================================

def login_view(request):
    if request.session.get("access_token"):
        return redirect(
            "admin_dashboard" if es_admin(request) else "view_cart"
        )

    if request.method == "POST":
        correo = request.POST.get("correo", "").strip()
        password = request.POST.get("password", "")

        if not correo or not password:
            messages.error(request, "Completa todos los campos.")
            return render(request, "store/login.html")

        response = api_request(
            "POST",
            "/login",
            json={
                "correo": correo,
                "password": password
            }
        )

        if response is None:
            messages.error(request, "No se pudo conectar con FastAPI.")
        elif response.status_code == 200:
            try:
                token_data = response.json()
                token = token_data.get("access_token")
                if not token:
                    raise ValueError("Token no recibido.")

                request.session.cycle_key()
                request.session["access_token"] = token
                request.session["rol"] = token_data.get("rol", "cliente")
                request.session["nombre"] = token_data.get("nombre", "")

                if es_admin(request):
                    messages.success(request, "¡Bienvenido al panel de administración!")
                    return redirect("admin_dashboard")

                messages.success(request, "¡Bienvenido a TechGear!")
                return redirect("view_cart")

            except (ValueError, TypeError, AttributeError):
                messages.error(request, "Respuesta inválida del servidor.")
        else:
            messages.error(request, "Correo o contraseña incorrectos.")

    return render(request, "store/login.html")


# ==========================================
# REGISTRO
# ==========================================

def register_view(request):
    if request.session.get("access_token"):
        return redirect("view_cart")

    if request.method == "POST":
        user_data = {
            "nombre": request.POST.get("nombre", "").strip(),
            "correo": request.POST.get("correo", "").strip(),
            "password": request.POST.get("password", ""),
            "rol": "cliente"
        }

        if not all(user_data.values()):
            messages.error(request, "Completa todos los campos.")
            return render(request, "store/register.html")

        response = api_request(
            "POST",
            "/users/",
            json=user_data
        )

        if response is None:
            messages.error(request, "No se pudo conectar con FastAPI.")
        elif response.status_code in (200, 201):
            messages.success(
                request,
                "¡Registro exitoso! Ahora puedes iniciar sesión."
            )
            return redirect("login")
        else:
            messages.error(request, "No se pudo completar el registro.")

    return render(request, "store/register.html")


# ==========================================
# PANEL ADMINISTRADOR
# ==========================================

def admin_dashboard_view(request):
    if not verificar_admin(request):
        return redirect("login")

    products = obtener_productos(request)
    return render(
        request,
        "store/dashboard.html",
        {"products": products}
    )


# ==========================================
# CREAR PRODUCTO
# ==========================================

@require_POST
def create_product_view(request):
    if not verificar_admin(request):
        return redirect("login")

    try:
        product_data = obtener_datos_producto(request)

        response = api_request(
            "POST",
            "/products/",
            request,
            json=product_data
        )

        if response is None:
            messages.error(request, "Error de conexión con FastAPI.")
        elif response.status_code in (200, 201):
            limpiar_cache_productos()
            messages.success(request, "¡Producto creado exitosamente!")
        else:
            messages.error(request, "No se pudo crear el producto.")

    except (ValueError, InvalidOperation):
        messages.error(request, "Verifica los datos del producto.")

    return redirect("admin_dashboard")


# ==========================================
# ACTUALIZAR PRODUCTO
# ==========================================

@require_http_methods(["GET", "POST"])
def update_product_view(request, product_id):
    if not verificar_admin(request):
        return redirect("login")

    if request.method == "POST":
        try:
            product_data = obtener_datos_producto(request)

            response = api_request(
                "PUT",
                f"/products/{product_id}",
                request,
                json=product_data
            )

            if response is None:
                messages.error(request, "Error de conexión con FastAPI.")
            elif response.status_code == 200:
                limpiar_cache_productos()
                messages.success(request, "Producto actualizado correctamente.")
            else:
                messages.error(request, "No se pudo actualizar el producto.")

        except (ValueError, InvalidOperation):
            messages.error(request, "Verifica los datos del producto.")

        return redirect("admin_dashboard")

    response = api_request(
        "GET",
        f"/products/{product_id}",
        request
    )

    product = {}
    if response is not None and response.status_code == 200:
        try:
            product = response.json()
        except ValueError:
            messages.error(request, "Respuesta inválida del servidor.")
    else:
        messages.error(request, "No se pudo consultar el producto.")

    return render(
        request,
        "store/product_form.html",
        {
            "product": product,
            "edit_mode": True
        }
    )


# ==========================================
# ELIMINAR PRODUCTO
# ==========================================

@require_POST
def delete_product_view(request, product_id):
    if not verificar_admin(request):
        return redirect("login")

    response = api_request(
        "DELETE",
        f"/products/{product_id}",
        request
    )

    if response is None:
        messages.error(request, "Error de conexión con FastAPI.")
    elif response.status_code in (200, 204):
        limpiar_cache_productos()
        messages.success(request, "Producto eliminado correctamente.")
    else:
        messages.error(request, "No se pudo eliminar el producto.")

    return redirect("admin_dashboard")


# ==========================================
# CERRAR SESION
# ==========================================

def logout_view(request):
    request.session.flush()
    messages.success(request, "Has cerrado sesión correctamente.")
    return redirect("login")


# ==========================================
# AGREGAR AL CARRITO
# ==========================================

@require_POST
def add_to_cart(request, product_id):
    if not request.session.get("access_token"):
        messages.error(request, "Inicia sesión para agregar productos al carrito.")
        return redirect("login")

    if es_admin(request):
        messages.error(request, "El administrador no puede realizar pedidos.")
        return redirect("admin_dashboard")

    # 1. Consultar el producto actual en FastAPI para leer stock real y datos completos
    response = api_request("GET", f"/products/{product_id}", request)

    if response is None or response.status_code != 200:
        messages.error(request, "No se pudo consultar el producto en la API.")
        return redirect("view_cart")

    try:
        product = response.json()
        stock_actual = int(product.get("stock", 0))

        if stock_actual <= 0:
            messages.error(request, "Este producto está agotado.")
            return redirect("view_cart")

        cart = request.session.get("cart", {})
        product_id_str = str(product_id)
        cantidad_actual = int(cart.get(product_id_str, {}).get("cantidad", 0))

        if cantidad_actual >= stock_actual:
            messages.error(request, "No hay suficiente stock disponible.")
            return redirect("view_cart")

        # 2. Calcular nuevo stock y actualizarlo en FastAPI (PUT /products/{product_id})
        nuevo_stock = stock_actual - 1
        precio_num = float(Decimal(str(product.get("precio", 0))))

        update_payload = {
            "nombre": product.get("nombre", ""),
            "descripcion": product.get("descripcion", ""),
            "precio": precio_num,
            "stock": nuevo_stock,
        }
        if product.get("imagen"):
            update_payload["imagen"] = product.get("imagen")

        update_resp = api_request(
            "PUT",
            f"/products/{product_id}",
            request,
            json=update_payload,
        )

        if update_resp is None or update_resp.status_code != 200:
            messages.error(request, "No se pudo descontar el stock en el servidor.")
            return redirect("view_cart")

        # 3. Guardar o incrementar en el carrito de sesión
        if product_id_str in cart:
            cart[product_id_str]["cantidad"] = cantidad_actual + 1
            cart[product_id_str]["stock"] = nuevo_stock
        else:
            cart[product_id_str] = {
                "nombre": product.get("nombre", ""),
                "precio": precio_num,
                "cantidad": 1,
                "talla": "39",
                "stock": nuevo_stock,
                "imagen": product.get("imagen", ""),
            }

        request.session["cart"] = cart
        request.session.modified = True

        # 4. Limpiar caché para que el catálogo muestre el stock ya descontado
        limpiar_cache_productos()
        messages.success(request, "¡Producto agregado al carrito y stock actualizado!")

    except (ValueError, TypeError, AttributeError, InvalidOperation):
        messages.error(request, "No se pudo procesar el producto.")

    return redirect("view_cart")

# ==========================================
# VER CARRITO (también es la página principal del catálogo)
# ==========================================

def view_cart(request):
    cart, total = construir_carrito(request.session.get("cart", {}))
    productos = obtener_productos()

    return render(
        request,
        "store/cart.html",
        {
            "cart": cart,
            "total": total,
            "productos": productos
        }
    )


# ==========================================
# AUMENTAR CANTIDAD
# ==========================================

@require_POST
def increase_cart_quantity(request, product_id):
    cart = request.session.get("cart", {})
    product_id_str = str(product_id)

    if product_id_str in cart:
        item = cart[product_id_str]
        cantidad = int(item.get("cantidad", 1))
        stock = int(item.get("stock", 10))

        if cantidad < stock:
            item["cantidad"] = cantidad + 1
            messages.success(request, "Cantidad aumentada.")
        else:
            messages.error(request, "No hay más unidades disponibles.")

        request.session["cart"] = cart
        request.session.modified = True

    return redirect("view_cart")


# ==========================================
# DISMINUIR CANTIDAD
# ==========================================

@require_POST
def decrease_cart_quantity(request, product_id):
    cart = request.session.get("cart", {})
    product_id_str = str(product_id)

    if product_id_str in cart:
        cantidad = int(cart[product_id_str].get("cantidad", 1))
        if cantidad > 1:
            cart[product_id_str]["cantidad"] = cantidad - 1
        else:
            del cart[product_id_str]

        request.session["cart"] = cart
        request.session.modified = True

    return redirect("view_cart")


# ==========================================
# ACTUALIZAR TALLA
# ==========================================

@require_POST
def update_cart_size(request, product_id):
    nueva_talla = request.POST.get("talla", "").strip()
    cart = request.session.get("cart", {})
    product_id_str = str(product_id)
    tallas_validas = {"36", "37", "38", "39", "40", "41", "42", "43", "44", "45"}

    if product_id_str in cart and nueva_talla in tallas_validas:
        cart[product_id_str]["talla"] = nueva_talla
        request.session["cart"] = cart
        request.session.modified = True
        messages.success(request, "Talla actualizada.")

    return redirect("view_cart")


# ==========================================
# ELIMINAR DEL CARRITO
# ==========================================

@require_POST
def remove_from_cart(request, product_id):
    cart = request.session.get("cart", {})
    product_id_str = str(product_id)

    if product_id_str in cart:
        del cart[product_id_str]
        request.session["cart"] = cart
        request.session.modified = True
        messages.success(request, "Producto eliminado del pedido.")

    return redirect("view_cart")


# ==========================================
# CREAR PEDIDO
# ==========================================

@require_POST
def create_order(request):
    if not request.session.get("access_token"):
        messages.error(request, "Inicia sesión para realizar pedidos.")
        return redirect("login")

    if es_admin(request):
        messages.error(request, "El administrador no puede realizar pedidos.")
        return redirect("admin_dashboard")

    cart = request.session.get("cart", {})
    if not cart:
        messages.error(request, "Tu carrito está vacío.")
        return redirect("view_cart")

    _, total = construir_carrito(cart)
    items = []

    for product_id, item in cart.items():
        try:
            cantidad = int(item.get("cantidad", 1))
            precio = float(Decimal(str(item.get("precio", 0))))
        except (InvalidOperation, ValueError, TypeError):
            messages.error(request, "Error al leer los productos del carrito.")
            return redirect("view_cart")

        items.append({
            "product_id": str(product_id),
            "nombre": item.get("nombre", ""),
            "cantidad": cantidad,
            "talla": item.get("talla", "39"),
            "precio": precio,
        })

    response = api_request(
        "POST",
        "/orders/",
        request,
        json={"items": items, "total": float(total)},
    )

    if response is None:
        messages.error(request, "No se pudo conectar con FastAPI para crear el pedido.")
        return redirect("view_cart")

    if response.status_code in (200, 201):
        request.session["cart"] = {}
        request.session.modified = True
        limpiar_cache_productos()
        messages.success(request, "¡Pedido creado exitosamente!")
        return redirect("client_orders")

    detalle_error = "No se pudo crear el pedido."
    try:
        data = response.json()
        if isinstance(data, dict) and data.get("detail"):
            detalle_error = f"{detalle_error} ({data['detail']})"
    except ValueError:
        pass

    messages.error(request, detalle_error)
    return redirect("view_cart")


# ==========================================
# PEDIDOS DEL CLIENTE
# ==========================================

def client_orders_view(request):
    if not request.session.get("access_token"):
        return redirect("login")

    if es_admin(request):
        return redirect("admin_orders")

    response = api_request(
        "GET",
        "/orders/",
        request
    )

    orders = []
    if response is not None and response.status_code == 200:
        try:
            orders = response.json()
        except ValueError:
            messages.error(request, "Respuesta inválida del servidor.")
    else:
        messages.error(request, "No se pudieron consultar tus pedidos.")

    return render(
        request,
        "store/orders_client.html",
        {"orders": orders}
    )


# ==========================================
# PEDIDOS DEL ADMINISTRADOR
# ==========================================

def admin_orders_view(request):
    if not verificar_admin(request):
        return redirect("login")

    response = api_request(
        "GET",
        "/orders/",
        request
    )

    orders = []
    if response is not None and response.status_code == 200:
        try:
            orders = response.json()
        except ValueError:
            messages.error(request, "Respuesta inválida del servidor.")
    else:
        messages.error(request, "No se pudieron consultar los pedidos.")

    return render(
        request,
        "store/orders_admin.html",
        {"orders": orders}
    )


# ==========================================
# APROBAR PEDIDO
# ==========================================

@require_POST
def approve_order_view(request, order_id):
    if not verificar_admin(request):
        return redirect("login")

    response = api_request(
        "PUT",
        f"/orders/{order_id}/approve",
        request
    )

    if response is not None and response.status_code == 200:
        messages.success(request, "Pedido aprobado correctamente.")
    else:
        messages.error(request, "No se pudo aprobar el pedido.")

    return redirect("admin_orders")


# ==========================================
# RECHAZAR PEDIDO
# ==========================================

@require_POST
def reject_order_view(request, order_id):
    if not verificar_admin(request):
        return redirect("login")

    response = api_request(
        "PUT",
        f"/orders/{order_id}/reject",
        request
    )

    if response is not None and response.status_code == 200:
        messages.success(request, "Pedido rechazado correctamente.")
    else:
        messages.error(request, "No se pudo rechazar el pedido.")

    return redirect("admin_orders")