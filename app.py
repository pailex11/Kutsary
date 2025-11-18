from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import pymysql
# Importar para hashing de contraseñas
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps # Necesario para el decorador login_required
import os
import random # Asegúrate de que 'random' esté importado
import string # Asegúrate de que 'string' esté importado

# Asegúrate de que PyMySQL se use como el driver de MySQL
pymysql.install_as_MySQLdb()


# ====================================================================
# PARTE 1: CONFIGURACIÓN Y CONEXIÓN A MARIA DB
# ====================================================================
app = Flask(__name__)

# Función para verificar si la extensión es permitida
def allowed_file(filename):
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
           
# Carga de imagenes
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'uploads')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Cadena de Conexión
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:Halo1178@localhost:3306/tienda_gestor'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
# Es crucial que esta clave sea larga y aleatoria
app.config['SECRET_KEY'] = 'esta_es_una_clave_secreta_de_prueba_para_el_proyecto_kutsari_db' 
db = SQLAlchemy(app)

# 🛑 SOLUCIÓN: Deshabilitar caché de plantillas 🛑
app.jinja_env.auto_reload = True
app.config['TEMPLATES_AUTO_RELOAD'] = True



# ====================================================================
# PARTE 2: MODELOS (DEFINIDOS PRIMERO)
# ====================================================================

# Modelo para Usuarios
class Usuario(db.Model):
    __tablename__ = 'usuarios'
    id = db.Column(db.Integer, primary_key=True)
    nombre_completo = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(128), nullable=False)
    tienda_id = db.Column(db.Integer, db.ForeignKey('tiendas.tienda_id'), nullable=True)

    def __repr__(self):
        return f'<Usuario {self.email}>'

# Modelos del Dashboard (Asegúrate que los nombres de tablas coincidan con HeidiSQL)
class Producto(db.Model):
    __tablename__ = 'producto'
    
    # Mapeo de Clave Primaria (PK)
    producto_id = db.Column('id_producto', db.Integer, primary_key=True) 
    
    # Atributos Python (limpios) -> Nombres de Columna REALES
    nombre = db.Column('nombre_producto', db.String(100), nullable=False) # Python usa 'nombre', DB usa 'nombre_producto'
    precio_venta = db.Column('precio', db.Numeric(10, 2), nullable=False) # Python usa 'precio_venta', DB usa 'precio'
    
    # Claves Foráneas: Usamos el nombre de la columna real como atributo
    id_proveedor = db.Column('id_proveedor', db.Integer, db.ForeignKey('proveedor.id_proveedor')) 
    id_categoria = db.Column('id_categoria', db.Integer, db.ForeignKey('categoria.id_categoria'))
    
    # URL de Imagen
    imagen_url = db.Column('imagen_url', db.String(255), nullable=True, default='/static/default_product.png')
    
    # La relación ahora usa el nombre correcto de la columna: 'producto_id'
    inventario = db.relationship('Inventario', backref='producto_rel', uselist=False,
                                 primaryjoin='Producto.producto_id == Inventario.producto_id')
class Inventario(db.Model):
    __tablename__ = 'inventario'
    # Clave Primaria REAL: 'id_inventario'
    inventario_id = db.Column('id_inventario', db.Integer, primary_key=True)
    
    # Clave Foránea REAL: 'id_producto' (apunta a producto.id_producto)
    producto_id = db.Column('id_producto', db.Integer, db.ForeignKey('producto.id_producto'), unique=True, nullable=False)
    
    # Nombres de columnas reales
    cantidad_stock = db.Column('cantidad_stock', db.Integer, default=0)
    ultima_actualizacion = db.Column('ultima_actualizacion', db.DateTime)

# En app.py, dentro de PARTE 2: MODELOS

class Cliente(db.Model):
    __tablename__ = 'clientes'
    cliente_id = db.Column('id', db.Integer, primary_key=True)
    nombre = db.Column('nombre', db.String(100), nullable=False)
    apellido = db.Column('apellido', db.String(100))
    email = db.Column('email', db.String(100), unique=True)
    telefono = db.Column('telefono', db.String(20))
    
    # Mapeo de las nuevas columnas
    fecha_registro = db.Column('fecha_registro', db.DateTime) 
    ultima_compra = db.Column('ultima_compra', db.DateTime, nullable=True) 
    saldo_deuda = db.Column('saldo_deuda', db.Numeric(10, 2))
    total_gastado = db.Column('total_gastado', db.Numeric(10, 2)) 
    

class Proveedor(db.Model):
    __tablename__ = 'proveedor'
    id_proveedor = db.Column('id_proveedor', db.Integer, primary_key=True)
    nombre_proveedor = db.Column('nombre_proveedor', db.String(100), nullable=False)
    telefono = db.Column('telefono', db.String(15)) 
    email = db.Column('email', db.String(100))
    estado_pedido = db.Column(db.String(20), default='En Camino')
    

class Categoria(db.Model):
    __tablename__ = 'categoria'
    id_categoria = db.Column('id_categoria', db.Integer, primary_key=True) 
    nombre_categoria = db.Column('nombre_categoria', db.String(50), nullable=False)
    descripcion = db.Column('descripcion', db.Text, nullable=True)
    
    # 🛑 SOLUCIÓN CRUCIAL: AGREGAR ESTE ATRIBUTO FALTANTE 🛑
    tienda_id = db.Column(db.Integer, db.ForeignKey('tiendas.tienda_id'), nullable=False)    
    # ... (restantes atributos) ...


class Ventas(db.Model):
    __tablename__ = 'ventas'
    venta_id = db.Column(db.Integer, primary_key=True)
    fecha_venta = db.Column(db.DateTime, nullable=False, default=datetime.now)
    total_venta = db.Column(db.Numeric(10, 2), nullable=False)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'), nullable=False)

class Detalle_Venta(db.Model):
    __tablename__ = 'detalle_venta'
    detalle_id = db.Column(db.Integer, primary_key=True)
    venta_id = db.Column(db.Integer, db.ForeignKey('ventas.venta_id'), nullable=False)
    id_producto = db.Column('id_producto', db.Integer, db.ForeignKey('producto.id_producto'), nullable=False)
    cantidad = db.Column('cantidad', db.Integer, nullable=False)
    precio_unitario = db.Column('precio_unitario', db.Numeric(10, 2), nullable=False)

class Tienda(db.Model):
    __tablename__ = 'tiendas'
    tienda_id = db.Column(db.Integer, primary_key=True)
    nombre_tienda = db.Column(db.String(100), nullable=False)
    id_comercio_publico = db.Column(db.String(10), unique=True, nullable=False)
    # Relación inversa (opcional):
    usuarios = db.relationship('Usuario', backref='tienda_asociada', lazy=True)
    
# ====================================================================
# PARTE 3: DECORADOR DE PROTECCIÓN DE RUTAS
# ====================================================================

# Decorador para proteger rutas (solo usuarios logueados)
def login_required(f):
    @wraps(f) # Asegura que Flask mantenga el nombre original de la función
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Necesitas iniciar sesión para acceder a esta página.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# EN app.py, dentro de PARTE 3: DECORADOR/UTILIDADES (o al inicio)

def get_cart_data():
    """Calcula los totales del carrito y devuelve las 4 variables."""
    carrito = session.get('carrito', {})
    subtotal = sum(item['precio'] * item['cantidad'] for item in carrito.values())
    iva = subtotal * 0.16
    total_a_pagar = subtotal + iva
    return carrito, subtotal, iva, total_a_pagar

def generate_unique_commerce_id():
    """Genera una ID de comercio aleatoria y única de 6 dígitos/letras."""
    chars = string.ascii_uppercase + string.digits
    while True:
        new_id = ''.join(random.choice(chars) for _ in range(6))
        # Verifica si ya existe en la base de datos
        if not Tienda.query.filter_by(id_comercio_publico=new_id).first():
            return new_id

# ====================================================================
# PARTE 4: RUTAS DE AUTENTICACIÓN
# ====================================================================

# Ruta para el Registro de Nuevos Usuarios
# EN app.py, reemplaza la función register() completa:

@app.route('/register', methods=['POST'])
def register():
    # El formulario de registro en login.html debe apuntar aquí
    nombre = request.form.get('name')
    email = request.form.get('email')
    password = request.form.get('password')
    confirm_password = request.form.get('confirm_password')
    
    # 🛑 1. CAPTURA DEL NOMBRE DE LA TIENDA DESDE EL FORMULARIO
    nombre_tienda = request.form.get('nombre_tienda')
    
    # --- VALIDACIONES BÁSICAS ---
    if password != confirm_password:
        flash('Las contraseñas no coinciden.', 'danger')
        return redirect(url_for('login')) 
    
    if not nombre_tienda:
        flash('El nombre de la tienda es obligatorio.', 'danger')
        return redirect(url_for('login'))

    # Verificar si el email ya existe
    existing_user = Usuario.query.filter_by(email=email).first()
    if existing_user:
        flash('Este correo electrónico ya está registrado.', 'warning')
        return redirect(url_for('login'))

    try:
        # 2. CREAR LA NUEVA TIENDA Y GENERAR ID ÚNICA
        # (Asegúrate que generate_unique_commerce_id() y Tienda estén definidos)
        unique_id = generate_unique_commerce_id()
        nueva_tienda = Tienda(
            nombre_tienda=nombre_tienda, 
            id_comercio_publico=unique_id
        )
        db.session.add(nueva_tienda)
        db.session.flush() # Necesario para obtener nueva_tienda.tienda_id
        
        # 3. CREAR EL USUARIO ASOCIADO
        hashed_password = generate_password_hash(password)
        new_user = Usuario(
            nombre_completo=nombre, 
            email=email, 
            password=hashed_password, 
            # 🛑 ASIGNAR LA CLAVE FORÁNEA (FK) DE LA TIENDA 🛑
            tienda_id=nueva_tienda.tienda_id 
        )
        db.session.add(new_user)
        db.session.commit()
        
        flash('Cuenta y Tienda creadas exitosamente. Por favor, inicia sesión.', 'success')
        return redirect(url_for('login'))
        
    except Exception as e:
        db.session.rollback()
        # Si la tabla Tienda no existe o hay un error de FK, lo atrapamos aquí.
        flash(f'Error al registrar la tienda/usuario: {e}', 'danger')
        return redirect(url_for('login'))


# EN app.py, reemplaza la función login() completa:

# Ruta para el Login y Home (Responde a / y /login)
@app.route('/login', methods=['GET', 'POST'])
@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        user = Usuario.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            # 1. Cargar la información de la tienda asociada al usuario
            tienda = Tienda.query.get(user.tienda_id)
            
            # 2. Autenticación exitosa, guardar en sesión (CON DATOS DINÁMICOS)
            session['user_id'] = user.id
            session['user_name'] = user.nombre_completo
            
            # 🛑 GUARDAR DATOS DINÁMICOS DE LA TIENDA 🛑
            session['tienda_nombre'] = tienda.nombre_tienda
            session['id_comercio'] = tienda.id_comercio_publico
            
            flash('Has iniciado sesión con éxito.', 'success')
            return redirect(url_for('inventario'))
        else:
            flash('Correo electrónico o contraseña incorrectos.', 'danger')
            return redirect(url_for('login'))
            
    # Muestra el template de login (GET)
    return render_template('login.html')

# Ruta para cerrar sesión
@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('user_name', None)
    session.pop('id_comercio', None)
    flash('Has cerrado sesión.', 'info')
    return redirect(url_for('login'))


# ====================================================================
# PARTE 5: RUTAS PROTEGIDAS DEL DASHBOARD
# ====================================================================

# Ruta para la Gestión de Clientes (¡PROTEGIDA!)
@app.route('/clientes', defaults={'filtro': 'todos'}) 
@app.route('/clientes/<filtro>') 
@login_required
def clientes(filtro):
    query = Cliente.query.order_by(Cliente.nombre.asc())
    
    if filtro == 'deuda':
        query = Cliente.query.filter(Cliente.saldo_deuda > 0).order_by(Cliente.saldo_deuda.desc())
        
    elif filtro == 'nuevos':
        query = Cliente.query.order_by(Cliente.fecha_registro.desc()).limit(10)
    
    lista_clientes = query.all()

    return render_template('clientes.html', clientes=lista_clientes, filtro_actual=filtro,id_comercio=session.get('id_comercio'))

# En app.py, dentro de tus rutas protegidas:
@app.route('/add_client', methods=['GET', 'POST'])
@login_required
def add_client():
    if request.method == 'POST':
        try:
            # Función de ayuda para obtener float o None si está vacío
            def get_float_or_none(field):
                val = request.form.get(field)
                # NOTA: Reemplazar comas por puntos si el usuario usa coma como separador decimal
                if isinstance(val, str):
                    val = val.replace(',', '.') 
                
                if val is None or val == '':
                    return 0.00 # Asumimos 0.00 como default si es numérico
                return float(val)

            # 1. Obtener datos del formulario
            nombre = request.form.get('nombre')
            apellido = request.form.get('apellido')
            email = request.form.get('email')
            telefono = request.form.get('telefono')
            
            # Campos Numéricos/Decimales
            saldo_deuda = get_float_or_none('saldo_deuda')
            total_gastado = get_float_or_none('total_gastado')
                        
            # 2. Validar campo obligatorio
            if not nombre:
                raise ValueError("El nombre del cliente es obligatorio.")

            # 3. Crear el nuevo Cliente
            nuevo_cliente = Cliente(
                nombre=nombre,
                apellido=apellido,
                email=email if email else None,
                telefono=telefono,
                saldo_deuda=saldo_deuda,
                total_gastado=total_gastado,
            )
            
            db.session.add(nuevo_cliente)
            db.session.commit()
            
            flash(f'Cliente "{nombre} {apellido}" agregado con éxito.', 'success')
            return redirect(url_for('clientes'))
            
        except ValueError as ve:
            flash(f'Error de datos: {ve}', 'warning')
            return render_template('add_client.html')
            
        except Exception as e:
            db.session.rollback()
            # Captura y muestra el error completo en el flash
            flash(f'Error al registrar cliente: {e}', 'danger')
            return render_template('add_client.html')

    # Si el método es GET, muestra el formulario
    return render_template('add_client.html')


# Función de ayuda para obtener float o None si está vacío (definida al inicio de tu app.py)
# Si no la has movido, DEFINELA AQUÍ O MUEVELA A NIVEL DE MÓDULO.

def get_float_or_none(field, form_data):
    val = form_data.get(field)
    if isinstance(val, str):
        val = val.replace(',', '.') 
    if val is None or val == '':
        return 0.00
    return float(val)

@app.route('/edit_client/<int:client_id>', methods=['GET', 'POST'])
@login_required
def edit_client(client_id):
    # 1. Buscar el cliente existente
    cliente = Cliente.query.get_or_404(client_id)
    
    if request.method == 'POST':
        try:
            # 2. Asignar nuevos valores directamente desde request.form
            
            # Asignación de cadenas (strings)
            cliente.nombre = request.form.get('nombre')
            cliente.apellido = request.form.get('apellido')
            cliente.email = request.form.get('email')
            cliente.telefono = request.form.get('telefono')
            
            # Asignación de valores numéricos usando la función de ayuda
            # Pasamos request.form como argumento a la función de ayuda
            cliente.saldo_deuda = get_float_or_none('saldo_deuda', request.form)
            cliente.total_gastado = get_float_or_none('total_gastado', request.form)
            
            # 3. Guardar cambios en la DB
            db.session.commit()
            
            flash(f'Cliente "{cliente.nombre}" actualizado con éxito.', 'success')
            return redirect(url_for('clientes'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error al actualizar el cliente: {e}', 'danger')
            return redirect(url_for('edit_client', client_id=client_id))

    # Si es GET, muestra el formulario precargado
    return render_template('add_client.html', cliente_data=cliente)

# Reemplazar la función delete_client()
@app.route('/delete_client/<int:client_id>', methods=['POST'])
@login_required
def delete_client(client_id):
    # 1. Buscar el cliente
    cliente = Cliente.query.get_or_404(client_id)
    
    try:
        # 2. Eliminar el cliente
        db.session.delete(cliente)
        db.session.commit()
        
        flash(f'Cliente "{cliente.nombre}" eliminado correctamente.', 'danger')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error al eliminar el cliente: {e}', 'danger')
        
    return redirect(url_for('clientes'))

# Ruta para la Gestión de Inventario (¡PROTEGIDA!)
# EN app.py, dentro de tus rutas protegidas:

@app.route('/inventario', defaults={'filtro': 'todos'}) # Permite URLs /inventario (por defecto)
@app.route('/inventario/<filtro>') # Acepta la URL dinámica (ej: /inventario/bajo-stock)
@login_required
def inventario(filtro):
    # 1. Iniciar la consulta base (une Producto e Inventario)
    query = db.session.query(Producto, Inventario).join(Inventario, Producto.producto_id == Inventario.producto_id)
    
    # 2. Aplicar la lógica de filtros según lo que se pida en la URL
    if filtro == 'bajo-stock':
        # Filtro 'Bajo Stock': Stock actual es menor o igual a 5 (Stock Mínimo)
        query = query.filter(Inventario.cantidad_stock <= 5) 
        
    elif filtro == 'mas-vendidos':
        # Filtro 'Más Vendidos': (Simulación simple: ordenar por ID descendente)
        query = query.order_by(Producto.producto_id.desc()) 
    
    # 3. Ejecutar la consulta
    productos_con_stock = query.all()

    # 4. Renderizar la plantilla, pasando la lista y el filtro_actual
    return render_template('inventario.html', 
                           productos=productos_con_stock, 
                           filtro_actual=filtro, # Envía el filtro actual al HTML
                           id_comercio=session.get('id_comercio'))

# En app.py, dentro de tu función de la vista de proveedores (ej. 'proveedores_list'):

# --- RUTA DE LISTADO DE PROVEEDORES (LECTURA) ---

@app.route('/proveedores')
@login_required
def proveedores():
    # 🛑 SOLUCIÓN CRÍTICA: Fuerza a SQLAlchemy a descartar los datos de la caché
    db.session.expire_all() 
    
    # 1. Consulta: Traer todos los proveedores
    lista_proveedores = Proveedor.query.order_by(Proveedor.nombre_proveedor.asc()).all()
    
    # 2. Lógica de Prueba de Estados (TEMPORAL: Solo para mostrar colores)
    #    NOTA: ESTOS CAMBIOS NO SE GUARDAN EN LA DB si no hay commit
    if lista_proveedores:
        if len(lista_proveedores) > 0:
            lista_proveedores[0].estado_pedido = 'Entregado'
        if len(lista_proveedores) > 1:
            lista_proveedores[1].estado_pedido = 'Pendiente'
        if len(lista_proveedores) > 2:
            lista_proveedores[2].estado_pedido = 'Cancelado'
        # Si tienes la lógica de filtros, úsala aquí.

    # 3. Pasa la lista a la plantilla
    return render_template('proveedores.html', proveedores=lista_proveedores)


# --- RUTA DE ALTA DE PROVEEDORES (CREACIÓN) ---
@app.route('/add_provider', methods=['GET', 'POST'])
@login_required
def add_provider():
    if request.method == 'POST':
        try:
            # Lógica para obtener datos del formulario (ej: nombre_proveedor, telefono, email)
            nombre = request.form.get('nombre')
            telefono = request.form.get('telefono')
            email = request.form.get('email')
            
            if not nombre:
                raise ValueError("El nombre del proveedor es obligatorio.")

            # Crear el nuevo Proveedor
            nuevo_proveedor = Proveedor(
                nombre_proveedor=nombre,
                telefono=telefono,
                email=email if email else None
            )
            db.session.add(nuevo_proveedor)
            db.session.commit()
            
            flash(f'Proveedor "{nombre}" agregado con éxito.', 'success')
            return redirect(url_for('proveedores'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error al registrar proveedor: {e}', 'danger')
            return render_template('add_provider.html')

    # Si es GET, muestra el formulario
    return render_template('add_provider.html')


# --- RUTAS ESQUELETO DE EDICIÓN Y BAJA ---

# EN app.py

@app.route('/edit_provider/<int:provider_id>', methods=['GET', 'POST'])
@login_required
def edit_provider(provider_id):
    # 1. Obtener el proveedor DE LA SESIÓN
    proveedor = db.session.query(Proveedor).filter_by(id_proveedor=provider_id).first_or_404()
    
    if request.method == 'POST':
        try:
            # 2. Asignar nuevos valores del formulario
            proveedor.nombre_proveedor = request.form.get('nombre')
            proveedor.telefono = request.form.get('telefono')
            proveedor.email = request.form.get('email')
            
            # Asignación del nuevo estado del pedido
            nuevo_estado = request.form.get('estado_pedido')
            if nuevo_estado:
                proveedor.estado_pedido = nuevo_estado
            
            if not proveedor.nombre_proveedor:
                raise ValueError("El nombre del proveedor no puede estar vacío.")

            # 3. Guardar cambios en la DB
            db.session.commit()
            
            # 4. FORZAR RECARGA: Esto asegura que el objeto en caché se actualice
            db.session.refresh(proveedor) 
            
            flash(f'Proveedor "{proveedor.nombre_proveedor}" actualizado con éxito.', 'success')
            return redirect(url_for('proveedores'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error al actualizar el proveedor: {e}', 'danger')
            return render_template('add_provider.html', proveedor_data=proveedor)

    # Si es GET, muestra el formulario precargado
    return render_template('add_provider.html', proveedor_data=proveedor)

# --- RUTA DE BAJA (ELIMINACIÓN) DE PROVEEDORES ---

@app.route('/delete_provider/<int:provider_id>', methods=['POST'])
@login_required
def delete_provider(provider_id):
    proveedor = Proveedor.query.get_or_404(provider_id)
    nombre = proveedor.nombre_proveedor
    
    try:
        # 1. ELIMINAR REGISTROS DEPENDIENTES EN CASCADA
        
        # A. Encontrar todos los productos asociados a este proveedor
        productos_a_eliminar = Producto.query.filter_by(id_proveedor=provider_id).all()
        
        count_productos = 0
        
        for producto in productos_a_eliminar:
            # B. Eliminar el Inventario asociado a CADA producto (Inventario es el más dependiente)
            inventario_a_eliminar = Inventario.query.filter_by(producto_id=producto.producto_id).first()
            if inventario_a_eliminar:
                db.session.delete(inventario_a_eliminar)
            
            # C. Eliminar el Producto
            db.session.delete(producto)
            count_productos += 1
            
        # 2. Eliminar el Proveedor
        db.session.delete(proveedor)
        db.session.commit()
        
        flash(f'Proveedor "{nombre}" y sus {count_productos} registros asociados (productos e inventario) han sido eliminados.', 'success')
        
    except Exception as e:
        db.session.rollback()
        # Capturamos el error 1451 si persiste para el usuario
        flash(f'Error al dar de baja el proveedor: Revise que no haya otros registros asociados: {e}', 'danger')
        
    return redirect(url_for('proveedores'))
# --- Rutas de Gestión de Producto (Skeletons) ---

# EN app.py, reemplaza la función add_product O edit_product con esta:

@app.route('/add_product', defaults={'product_id': None}, methods=['GET', 'POST'])
@app.route('/edit_product/<int:product_id>', methods=['GET', 'POST'])
@login_required
def product_form(product_id):
    
    # 1. CARGA DE LISTAS (Categorías y Proveedores)
    try:
        categorias = Categoria.query.order_by(Categoria.nombre_categoria).all()
        proveedores = Proveedor.query.order_by(Proveedor.nombre_proveedor).all()
    except Exception:
        flash('Error de Base de Datos: No se pudieron cargar Categorías/Proveedores.', 'danger')
        categorias = []
        proveedores = []

    # 2. IDENTIFICAR MODO y CARGAR DATOS (Producto e Inventario)
    producto = None
    inventario = None
    if product_id is not None:
        producto = Producto.query.get_or_404(product_id)
        inventario = Inventario.query.filter_by(producto_id=product_id).first()
        if inventario is None:
            inventario = Inventario(producto_id=product_id, cantidad_stock=0)

    # --- Manejo del envío del formulario (POST) ---
    if request.method == 'POST':
        try:
            # Funciones de utilidad (Necesitas que get_int_or_none esté definida globalmente)
            def get_int_or_none(field):
                val = request.form.get(field)
                return int(val) if val else None

            # 3. Captura de datos básicos del formulario
            nombre_form = request.form.get('nombre')
            precio_form = float(request.form.get('precio') or 0.00)
            stock_inicial = int(request.form.get('stock') or 0)
            id_proveedor_form = get_int_or_none('id_proveedor') 
            id_categoria_form = get_int_or_none('id_categoria')

            # --- 🛑 LÓGICA DE CARGA DE ARCHIVOS (IMAGEN) 🛑 ---
            file = request.files.get('file')
            
            # Valor actual de la imagen (mantener si no se sube una nueva, o si es Alta)
            final_image_path = producto.imagen_url if producto else '/static/default_product.png'
            
            if file and allowed_file(file.filename): # 'allowed_file' debe ser una función global
                from werkzeug.utils import secure_filename
                
                upload_dir = app.config['UPLOAD_FOLDER'] 
                
                # Solución al Errno 2: Asegurar que el directorio exista
                if not os.path.exists(upload_dir):
                    os.makedirs(upload_dir) 
                
                # Generar nombre único y guardar
                filename = secure_filename(file.filename)
                unique_filename = datetime.now().strftime('%Y%m%d%H%M%S') + '_' + filename
                file.save(os.path.join(upload_dir, unique_filename))
                
                # Guardamos la ruta relativa para la DB
                final_image_path = url_for('static', filename='uploads/' + unique_filename)
            # ---------------------------------------------------

            # 4. VALIDACIÓN FINAL
            if not nombre_form or id_proveedor_form is None or id_categoria_form is None or id_proveedor_form == 0 or id_categoria_form == 0:
                 raise ValueError("Debe ingresar valores válidos para Nombre, Categoría y Proveedor.")
            
            
            if producto is None:
                # MODO ALTA
                producto = Producto(
                    nombre=nombre_form, precio_venta=precio_form, id_proveedor=id_proveedor_form, 
                    id_categoria=id_categoria_form, imagen_url=final_image_path 
                )
                db.session.add(producto)
                db.session.flush()
                
                inventario = Inventario(producto_id=producto.producto_id, cantidad_stock=stock_inicial)
                db.session.add(inventario)
                mensaje = f'Producto "{nombre_form}" dado de alta con éxito.'
            else:
                # MODO EDICIÓN
                producto.nombre = nombre_form
                producto.precio_venta = precio_form
                producto.id_proveedor = id_proveedor_form
                producto.id_categoria = id_categoria_form
                producto.imagen_url = final_image_path # Actualiza la ruta de imagen
                
                if inventario:
                    inventario.cantidad_stock = stock_inicial
                
                mensaje = f'Producto "{producto.nombre}" actualizado con éxito.'

            db.session.commit()
            
            flash(mensaje, 'success')
            return redirect(url_for('inventario'))
            
        except Exception as e:
            db.session.rollback()
            # Devolvemos el formulario con el error visible
            flash(f'Error al procesar el producto: {e}', 'danger')
            return render_template('add_product.html', 
                                   producto_data=producto, 
                                   inventario_data=inventario, 
                                   categorias=categorias, 
                                   proveedores=proveedores)

    # 5. Renderizar el Template (GET)
    return render_template('add_product.html', 
                           producto_data=producto,
                           inventario_data=inventario,
                           categorias=categorias,
                           proveedores=proveedores)
    
# Reemplazar la función delete_product() por esta:
@app.route('/delete_product/<int:product_id>', methods=['POST']) 
@login_required
def delete_product(product_id):
    producto = Producto.query.get_or_404(product_id)
    
    try:
        # 1. Eliminar primero el registro de Inventario (porque tiene la FK)
        inventario = Inventario.query.filter_by(producto_id=product_id).first()
        if inventario:
            db.session.delete(inventario)
            
        # 2. Eliminar el Producto
        db.session.delete(producto)
        db.session.commit()
        
        flash(f'Producto "{producto.nombre}" eliminado correctamente.', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error al eliminar el producto: {e}', 'danger')
        
    return redirect(url_for('inventario'))

# EN app.py, dentro de tus rutas protegidas:

# --- RUTA DE VENTA / PUNTO DE VENTA (POS) ---
# EN app.py

@app.route('/venta')
@login_required
def venta():
    # 1. Obtener todos los datos del carrito a través de la función auxiliar
    carrito, subtotal, iva, total_a_pagar = get_cart_data()
    
    # 2. Obtener todos los productos disponibles (los que tienen stock)
    productos_disponibles = db.session.query(Producto, Inventario).join(
        Inventario, Producto.producto_id == Inventario.producto_id
    ).filter(Inventario.cantidad_stock > 0).all()

    # 3. Renderizar la plantilla, pasando TODAS las variables necesarias
    return render_template('venta.html',
                           productos_disponibles=productos_disponibles,
                           carrito=carrito,
                           subtotal=subtotal,
                           iva=iva,                 # <-- ¡Añadida la variable!
                           total_a_pagar=total_a_pagar) # <-- ¡Añadida la variable!

# --- RUTA PARA AGREGAR PRODUCTO AL CARRITO ---
@app.route('/venta/add/<int:producto_id>', methods=['POST'])
@login_required
def add_to_cart(producto_id):
    # 1. Obtener el objeto producto para su precio y nombre
    producto = Producto.query.get_or_404(producto_id)
    
    # 2. Inicializar o cargar el carrito de la sesión
    carrito = session.get('carrito', {})
    
    # 3. Datos del producto a añadir
    nombre = producto.nombre
    precio = float(producto.precio_venta)
    
    # 4. Actualizar el carrito
    if str(producto_id) in carrito:
        carrito[str(producto_id)]['cantidad'] += 1
    else:
        carrito[str(producto_id)] = {
            'nombre': nombre,
            'precio': precio,
            'cantidad': 1,
            'id': producto_id
        }
        
    # 5. Guardar el carrito de vuelta en la sesión
    session['carrito'] = carrito
    flash(f'{nombre} agregado al carrito.', 'info')
    
    # Redirigir de vuelta a la vista de venta
    return redirect(url_for('venta'))

# --- RUTA PARA LIMPIAR CARRITO ---
@app.route('/venta/clear', methods=['POST'])
@login_required
def clear_cart():
    # Eliminar el carrito de la sesión
    session.pop('carrito', None)
    flash('Carrito limpiado.', 'info')
    return redirect(url_for('venta'))


# EN app.py, dentro de PARTE 5: RUTAS PROTEGIDAS

# EN app.py, dentro de tus rutas protegidas:

@app.route('/checkout', methods=['POST'])
@login_required
def checkout():
    carrito, subtotal, iva, total_a_pagar = get_cart_data()
    user_id = session.get('user_id')
    
    if not carrito:
        flash('El carrito está vacío. Agregue productos para cobrar.', 'warning')
        return redirect(url_for('venta'))

    try:
        # 1. REGISTRAR LA VENTA (Tabla Ventas)
        # 🛑 SOLUCIÓN: Eliminamos el argumento 'cliente_id' 🛑
        nueva_venta = Ventas(
            fecha_venta=datetime.now(),
            total_venta=total_a_pagar,
            usuario_id=user_id, # El empleado que realiza la venta
        )
        db.session.add(nueva_venta)
        db.session.flush() # Obtiene el ID de la venta
        
        # 2. PROCESAR PRODUCTOS Y DESCONTAR STOCK
        for item_id, item in carrito.items():
            producto_id = int(item_id)
            cantidad_vendida = item['cantidad']
            
            # 2a. REGISTRAR DETALLE DE VENTA
            detalle = Detalle_Venta(
                venta_id=nueva_venta.venta_id,
                id_producto=producto_id,
                cantidad=cantidad_vendida,
                precio_unitario=item['precio']
            )
            db.session.add(detalle)
            
            # 2b. DESCONTAR STOCK (CRÍTICO)
            inventario = Inventario.query.filter_by(producto_id=producto_id).first()
            if inventario and inventario.cantidad_stock >= cantidad_vendida:
                inventario.cantidad_stock -= cantidad_vendida
                inventario.ultima_actualizacion = datetime.now()
                db.session.add(inventario)
            else:
                # Si el stock no es suficiente, cancela toda la transacción
                raise Exception(f"Stock insuficiente para {item['nombre']}. La venta fue cancelada.")

        # 3. TRANSACCIÓN EXITOSA: Guardar todo y limpiar
        db.session.commit()
        session.pop('carrito', None)
        
        flash(f'Venta #{nueva_venta.venta_id} realizada con éxito. Total: ${total_a_pagar:.2f}', 'success')
        return redirect(url_for('venta'))

    except Exception as e:
        db.session.rollback() # Revierte todos los cambios si algo falló
        flash(f'Error al procesar la venta: {e}', 'danger')
        return redirect(url_for('venta'))


# EN app.py, dentro de PARTE 5: RUTAS PROTEGIDAS

@app.route('/categorias')
@login_required
def categorias_list():
    current_tienda_id = session.get('tienda_id')
    
    # 🛑 CORRECCIÓN DE ORDEN: Ordenar por nombre_categoria alfabéticamente 🛑
    lista_categorias = Categoria.query.filter(Categoria.tienda_id == current_tienda_id).order_by(Categoria.nombre_categoria.asc()).all()
    
    return render_template('categorias.html', categorias=lista_categorias)

# 2. RUTA UNIFICADA PARA ALTA Y EDICIÓN

# EN app.py, dentro de tus rutas protegidas:

@app.route('/categoria_form', defaults={'categoria_id': None}, methods=['GET', 'POST'])
@app.route('/categoria_form/<int:categoria_id>', methods=['GET', 'POST'])
@login_required
def categoria_form(categoria_id):
    current_tienda_id = session.get('tienda_id')
    
    # 1. IDENTIFICAR MODO y CARGAR DATOS
    categoria = None
    if categoria_id is not None:
        # Busca la categoría si se está editando
        categoria = Categoria.query.get_or_404(categoria_id)
        
        # Seguridad: Verificar que la categoría pertenezca a la tienda del usuario logueado
        if categoria.tienda_id != current_tienda_id:
            flash("Acceso denegado a esa categoría.", "danger")
            return redirect(url_for('categorias_list'))

    if request.method == 'POST':
        # --- Lógica de Manejo POST (Actualización/Guardado) ---
        try:
            # Captura de datos
            nombre = request.form.get('nombre')
            descripcion = request.form.get('descripcion')
            input_id = request.form.get('input_id') 
            
            if not nombre or not input_id:
                raise ValueError("La ID y el Nombre de la categoría son obligatorios.")

            # 2. VERIFICACIÓN DE DUPLICADOS y PROCESAMIENTO
            existing_category = Categoria.query.filter(
                Categoria.id_categoria == int(input_id),
                Categoria.tienda_id == current_tienda_id
            ).first()

            if categoria is None:
                # MODO ALTA (Verificación de existencia)
                if existing_category:
                    raise ValueError(f"La ID de Categoría '{input_id}' ya existe en tu tienda.")
                    
                categoria = Categoria(
                    id_categoria=int(input_id),
                    nombre_categoria=nombre, 
                    descripcion=descripcion,
                    tienda_id=current_tienda_id
                )
                db.session.add(categoria)
                mensaje = f'Categoría {input_id} creada con éxito.'
            else:
                # MODO EDICIÓN (Actualización)
                if existing_category and existing_category.id_categoria != categoria.id_categoria:
                    raise ValueError(f"Ya existe otra categoría llamada '{nombre}' en tu tienda.")
                    
                categoria.nombre_categoria = nombre
                categoria.descripcion = descripcion
                mensaje = f'Categoría "{nombre}" actualizada con éxito.'

            db.session.commit()
            flash(mensaje, 'success')
            return redirect(url_for('categorias_list'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error al guardar la categoría: {e}', 'danger')
            # Vuelve a renderizar el formulario con los datos que se intentaron guardar
            return render_template('categoria_form.html', categoria_data=categoria)

    # 🛑 MODO GET (Muestra el formulario con los datos precargados) 🛑
    return render_template('categoria_form.html', categoria_data=categoria)

# --- RUTA DE ELIMINACIÓN DE CATEGORÍA (CRÍTICA PARA EL HTML) ---
# EN app.py

@app.route('/delete_categoria/<int:categoria_id>', methods=['POST'])
@login_required
def delete_categoria(categoria_id):
    categoria = Categoria.query.get_or_404(categoria_id)
    nombre = categoria.nombre_categoria
    
    try:
        # 1. ENCONTRAR Y ANULAR VÍNCULOS (Clave Foránea)
        productos_a_desvincular = Producto.query.filter_by(id_categoria=categoria_id).all()
        count_productos = 0
        
        for producto in productos_a_desvincular:
            # Establecer la FK a NULL (asumiendo que permitiste NULL en la columna id_categoria)
            producto.id_categoria = None 
            db.session.add(producto)
            count_productos += 1
            
        # 2. Eliminar la Categoría
        db.session.delete(categoria)
        db.session.commit()
        
        flash(f'Categoría "{nombre}" eliminada. Se desvincularon {count_productos} productos.', 'success')
        
    except Exception as e:
        db.session.rollback()
        # Si el error 1452 persiste, la columna id_categoria de producto no permite NULL.
        flash(f'Error al eliminar la categoría: {e}', 'danger')
        
    return redirect(url_for('categorias_list'))


# --- RUTA DE EDICIÓN DE CATEGORÍA (Para completar el CRUD) ---
@app.route('/edit_categoria/<int:categoria_id>', methods=['GET', 'POST'])
@login_required
def edit_categoria(categoria_id):
    # La lógica de edición ya está en 'categoria_form', pero la ruta debe existir.
    flash(f'Ruta de edición de Categoría ID {categoria_id} accesible.', 'info')
    return redirect(url_for('categorias_list'))

# ====================================================================
# PARTE 6: EJECUCIÓN DEL SERVIDOR
# ====================================================================

if __name__ == '__main__':
    with app.app_context():
        try:
            db.engine.connect()
            print("¡Conexión a MariaDB EXITOSA!")
            # ❗ IMPORTANTE: Si la tabla 'usuarios' NO existe, descomenta db.create_all() una vez.
            # db.create_all()
        except Exception as e:
            print("====================================")
            print("FALLO CRÍTICO EN LA CONEXIÓN A DB:")
            print(e)
            print("====================================")
            exit()
            
    app.run(debug=True)