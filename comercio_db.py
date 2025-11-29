# Importación de las librerías necesarias
import sqlite3
from sqlite3 import Connection
import sys

# Manejo de colores en la terminal
try:
    from colorama import init as colorama_init, Fore, Style
    colorama_init(autoreset=True)
    COLOR = True
except Exception:
    COLOR = False

# Configuración de la base de datos
DB_FILE = "inventario.db"

# Definición de funciones generales
def get_connection() -> Connection:
    return sqlite3.connect(DB_FILE)

def init_db():
    #Crear conexión y tablas a la base de datos si no existen
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        usuario TEXT NOT NULL UNIQUE,
        contrasena TEXT NOT NULL
    );
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS productos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL,
        descripcion TEXT,
        cantidad INTEGER NOT NULL,
        precio REAL NOT NULL,
        categoria TEXT
    );
    """)
    # Se inyectan por defecto los usuarios admin y empleado para evitar hacer código adicional para registro y logueo
    cur.execute("INSERT OR IGNORE INTO usuarios (usuario, contrasena) VALUES (?, ?)", ("admin","1234"))
    cur.execute("INSERT OR IGNORE INTO usuarios (usuario, contrasena) VALUES (?, ?)", ("empleado","abcd"))
    conn.commit()
    conn.close()

# Funciones para manejo de entrada/salida
def println(msg: str, kind: str = "info"):
    if COLOR:
        if kind == "error":
            print(Fore.RED + msg)
        elif kind == "ok":
            print(Fore.GREEN + msg)
        elif kind == "warn":
            print(Fore.YELLOW + msg)
        else:
            print(msg)
    else:
        print(msg)

# Funciones para validación de entradas
def leer_entero(prompt: str):
    val = input(prompt).strip()
    if not val.isdigit():
        println("Debe ingresar un número entero.", "error")
        return None
    return int(val)

def leer_real(prompt: str):
    val = input(prompt).strip()
    try:
        x = float(val)
        return x
    except ValueError:
        println("Debe ingresar un número válido (puede tener decimales).", "error")
        return None

# CRUD
def agregar_producto():
    nombre = input("Nombre del producto: ").strip().title()
    descripcion = input("Descripción (opcional): ").strip()
    cantidad = leer_entero("Cantidad disponible: ")
    if cantidad is None: return
    precio = leer_real("Precio: ")
    if precio is None: return
    categoria = input("Categoría: ").strip().title()
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO productos (nombre, descripcion, cantidad, precio, categoria)
        VALUES (?, ?, ?, ?, ?)
    """, (nombre, descripcion, cantidad, precio, categoria))
    conn.commit(); conn.close()
    println(f"Producto '{nombre}' agregado correctamente.", "ok")

def ver_productos():
    conn = get_connection(); cur = conn.cursor()
    cur.execute("SELECT id, nombre, descripcion, cantidad, precio, categoria FROM productos ORDER BY id")
    rows = cur.fetchall(); conn.close()
    if not rows:
        println("No hay productos cargados.")
        return
    print("-" * 70)
    for r in rows:
        print(f"ID:{r[0]:<3} | {r[1]:<20} | Cant:{r[3]:<5} | ${r[4]:<8.2f} | Cat:{r[5]:<12} | {r[2]}")
    print("-" * 70)

def buscar_por_id():
    idv = leer_entero("Ingrese ID del producto: ")
    if idv is None: return
    conn = get_connection(); cur = conn.cursor()
    cur.execute("SELECT id, nombre, descripcion, cantidad, precio, categoria FROM productos WHERE id = ?", (idv,))
    r = cur.fetchone(); conn.close()
    if r:
        print(f"ID:{r[0]} | {r[1]} | {r[2]} | Cant:{r[3]} | ${r[4]:.2f} | Cat:{r[5]}")
    else:
        println("No existe producto con ese ID.", "warn")

def buscar_nombre_categoria():
    termino = input("Ingrese nombre o categoría (parcial): ").strip()
    if not termino:
        println("Nada ingresado.", "warn"); return
    like = f"%{termino}%"
    conn = get_connection(); cur = conn.cursor()
    cur.execute("""
        SELECT id, nombre, descripcion, cantidad, precio, categoria
        FROM productos
        WHERE nombre LIKE ? OR categoria LIKE ?
        ORDER BY id
    """, (like, like))
    rows = cur.fetchall(); conn.close()
    if rows:
        for r in rows:
            print(f"ID:{r[0]} | {r[1]} | Cant:{r[3]} | ${r[4]:.2f} | Cat:{r[5]}")
    else:
        println("No se encontraron coincidencias.", "warn")

def actualizar_producto_por_id():
    idv = leer_entero("ID del producto a actualizar: ")
    if idv is None: return
    conn = get_connection(); cur = conn.cursor()
    cur.execute("SELECT nombre, descripcion, cantidad, precio, categoria FROM productos WHERE id = ?", (idv,))
    r = cur.fetchone()
    if not r:
        println("Producto no encontrado.", "error"); conn.close(); return
    nombre, descripcion, cantidad, precio, categoria = r
    print("Presione Enter para mantener el valor actual.")
    nuevo_nombre = input(f"Nombre [{nombre}]: ").strip() or nombre
    nueva_descrip = input(f"Descripción [{descripcion}]: ").strip() or descripcion
    cant_input = input(f"Cantidad [{cantidad}]: ").strip()
    if cant_input == "":
        nueva_cant = cantidad
    elif cant_input.isdigit():
        nueva_cant = int(cant_input)
    else:
        println("Cantidad inválida.", "error"); conn.close(); return
    precio_input = input(f"Precio [{precio}]: ").strip()
    if precio_input == "":
        nuevo_precio = precio
    else:
        try:
            nuevo_precio = float(precio_input)
        except ValueError:
            println("Precio inválido.", "error"); conn.close(); return
    nueva_cat = input(f"Categoría [{categoria}]: ").strip() or categoria
    cur.execute("""
        UPDATE productos
        SET nombre = ?, descripcion = ?, cantidad = ?, precio = ?, categoria = ?
        WHERE id = ?
    """, (nuevo_nombre, nueva_descrip, nueva_cant, nuevo_precio, nueva_cat, idv))
    conn.commit(); conn.close()
    println("Producto actualizado.", "ok")

def eliminar_producto_por_id():
    idv = leer_entero("ID del producto a eliminar (o 0 para cancelar): ")
    if idv is None or idv == 0: return
    conn = get_connection(); cur = conn.cursor()
    cur.execute("SELECT nombre FROM productos WHERE id = ?", (idv,))
    r = cur.fetchone()
    if not r:
        println("Producto no encontrado.", "warn"); conn.close(); return
    confirmar = input(f"Confirma eliminar '{r[0]}'? (s/n): ").strip().lower()
    if confirmar == "s":
        cur.execute("DELETE FROM productos WHERE id = ?", (idv,))
        conn.commit(); println("Producto eliminado.", "ok")
    else:
        println("Operación cancelada.", "warn")
    conn.close()

def vaciar_tabla_productos():
    confirmar = input("Confirma vaciar todos los productos? (s/n): ").strip().lower()
    if confirmar == "s":
        conn = get_connection(); cur = conn.cursor()
        cur.execute("DELETE FROM productos")
        conn.commit(); conn.close()
        println("Todos los productos eliminados.", "ok")
    else:
        println("Cancelado.", "warn")

def reporte_stock_bajo():
    limite = leer_entero("Mostrar productos con cantidad <= ")
    if limite is None: return
    conn = get_connection(); cur = conn.cursor()
    cur.execute("SELECT id, nombre, cantidad FROM productos WHERE cantidad <= ? ORDER BY cantidad", (limite,))
    rows = cur.fetchall(); conn.close()
    if not rows:
        println("No hay productos con stock por debajo o igual a ese límite.")
    else:
        println("Productos con stock bajo:")
        for r in rows:
            print(f"ID:{r[0]} | {r[1]} | Cant:{r[2]}")

# Funciones de autenticación y menú principal
def login():
    print("="*30)
    print("   Bienvenido al Comercio   ")
    print("="*30)
    intentos = 3
    while intentos > 0:
        usuario = input("Usuario: ").strip()
        contrasena = input("Contraseña: ").strip()
        conn = get_connection(); cur = conn.cursor()
        cur.execute("SELECT id FROM usuarios WHERE usuario = ? AND contrasena = ?", (usuario, contrasena))
        if cur.fetchone():
            conn.close()
            println(f"Bienvenido, {usuario}!", "ok")
            return True
        else:
            conn.close()
            intentos -= 1
            println(f"Credenciales incorrectas. Intentos restantes: {intentos}", "error")
    println("Acceso denegado. Fin del programa.", "error")
    return False

def menu_principal():
    while True:
        print("\n========= MENÚ PRINCIPAL =========")
        print("1. Agregar producto")
        print("2. Ver lista de productos")
        print("3. Buscar producto por ID")
        print("4. Buscar por nombre/categoría")
        print("5. Actualizar producto por ID")
        print("6. Eliminar producto por ID")
        print("7. Vaciar lista de productos")
        print("8. Reporte de stock bajo")
        print("9. Cerrar sesión")
        print("==================================")
        opcion = input("Seleccione una opción: ").strip()
        if opcion == "1":
            agregar_producto()
        elif opcion == "2":
            ver_productos()
        elif opcion == "3":
            buscar_por_id()
        elif opcion == "4":
            buscar_nombre_categoria()
        elif opcion == "5":
            actualizar_producto_por_id()
        elif opcion == "6":
            eliminar_producto_por_id()
        elif opcion == "7":
            vaciar_tabla_productos()
        elif opcion == "8":
            reporte_stock_bajo()
        elif opcion == "9":
            println("Sesión cerrada. Volviendo al login...", "warn")
            break
        else:
            println("Opción inválida, intente nuevamente.", "error")

# Ejecución del programa
if __name__ == "__main__":
    init_db()
    while True:
        if login():
            menu_principal()
        salir = input("¿Desea salir del sistema? (s/n): ").strip().lower()
        if salir == "s":
            println("Programa finalizado. ¡Hasta pronto!", "ok")
            sys.exit(0)
