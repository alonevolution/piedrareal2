import json
import os
from flask import Flask, request, render_template, redirect, url_for, session
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'tu_clave_secreta_aqui'

NOMBRE_ARCHIVO = "condominio.json"
base_de_datos = {}
UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

def cargar_datos():
    """Carga los datos del archivo JSON al iniciar la app."""
    global base_de_datos
    try:
        with open(NOMBRE_ARCHIVO, 'r') as archivo:
            data = json.load(archivo)
            if not isinstance(data, dict):
                base_de_datos = {
                    "residentes": [],
                    "compraventa": []
                }
            else:
                base_de_datos = data
                if "residentes" not in base_de_datos:
                    base_de_datos["residentes"] = []
                if "compraventa" not in base_de_datos:
                    base_de_datos["compraventa"] = []
    except (FileNotFoundError, json.JSONDecodeError):
        base_de_datos = {
            "residentes": [],
            "compraventa": []
        }

def guardar_datos():
    """Guarda los datos de la lista en el archivo JSON."""
    with open(NOMBRE_ARCHIVO, 'w') as archivo:
        json.dump(base_de_datos, archivo, indent=4)

@app.route('/')
def mostrar_formulario_condominio():
    cargar_datos()
    return render_template('condominio.html')

@app.route('/agregar_residente', methods=['POST'])
def agregar_residente():
    cargar_datos()
    departamento = request.form['departamento']
    
    departamento_existe = False
    for residente in base_de_datos["residentes"]:
        if residente['departamento'] == departamento:
            departamento_existe = True
            break

    if not departamento_existe:
        nombre_completo = request.form['nombre_completo']
        telefono = request.form['telefono']
        cantidad_estacionamiento = int(request.form['cantidad_estacionamiento'])
        numeros_estacionamiento_str = request.form['numeros_estacionamiento']
        
        if numeros_estacionamiento_str.lower() == 'no tengo':
            numeros_estacionamiento_lista = ["No tiene"]
        else:
            numeros_estacionamiento_lista = [num.strip() for num in numeros_estacionamiento_str.split(',')]
        
        datos_estacionamiento = {
            "cantidad": cantidad_estacionamiento,
            "numeros": numeros_estacionamiento_lista
        }
        cantidad_bodegas = int(request.form['cantidad_bodegas'])
        numeros_bodegas_str = request.form['numeros_bodegas']
        numeros_bodegas_lista = [num.strip() for num in numeros_bodegas_str.split(',')]
        
        datos_bodega = {
            "cantidad": cantidad_bodegas,
            "numeros": numeros_bodegas_lista
        }
        
        nuevo_residente = {
            "nombre_completo": nombre_completo,
            "departamento": departamento,
            "telefono": telefono,
            "estacionamiento": datos_estacionamiento,
            "bodega": datos_bodega
        }
        
        base_de_datos["residentes"].append(nuevo_residente)
        guardar_datos()

    return render_template('condominio.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username_valido = "admin"
        password_valido = "1234"
        username = request.form.get('username')
        password = request.form.get('password')
        
        if username == username_valido and password == password_valido:
            session['logged_in'] = True
            return redirect(url_for('buscar_residente'))
        else:
            return render_template('login.html', error="Credenciales incorrectas")
    
    return render_template('login.html')

@app.route('/busqueda', methods=['GET', 'POST'])
def buscar_residente():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
        
    cargar_datos()
    resultados = []
    query = ""
    search_type = ""
    if request.method == 'POST':
        query = request.form['query']
        search_type = request.form['search_type']
        
        for residente in base_de_datos["residentes"]:
            if search_type == 'departamento':
                if query.lower() == residente['departamento'].lower():
                    resultados.append(residente)
            elif search_type == 'estacionamiento':
                if query.lower() in [num.lower() for num in residente['estacionamiento']['numeros']]:
                    resultados.append(residente)
            elif search_type == 'bodega':
                if query.lower() in [num.lower() for num in residente['bodega']['numeros']]:
                    resultados.append(residente)
    
    return render_template('busqueda.html', resultados=resultados, query=query, search_type=search_type)

@app.route('/compraventa')
def mostrar_compraventa():
    cargar_datos()
    return render_template('compraventa.html')

@app.route('/agregar_producto', methods=['POST'])
def agregar_producto():
    cargar_datos()
    
    tipo = request.form['tipo']
    titulo = request.form['titulo']
    descripcion = request.form['descripcion']
    precio = request.form['precio']
    contacto = request.form['contacto']
    
    imagen_nombre = None
    if 'imagen' in request.files:
        imagen = request.files['imagen']
        if imagen and imagen.filename:
            filename = secure_filename(imagen.filename)
            imagen.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            imagen_nombre = filename
    
    nuevo_producto = {
        "tipo": tipo,
        "titulo": titulo,
        "descripcion": descripcion,
        "precio": precio,
        "contacto": contacto,
        "imagen": imagen_nombre
    }
    
    base_de_datos["compraventa"].append(nuevo_producto)
    guardar_datos()
    
    return redirect(url_for('mostrar_productos'))

@app.route('/modificar_producto/<int:producto_id>')
def modificar_producto(producto_id):
    cargar_datos()
    try:
        producto = base_de_datos["compraventa"][producto_id]
        return render_template('modificar_producto.html', producto=producto, producto_id=producto_id)
    except IndexError:
        return redirect(url_for('mostrar_productos'))

@app.route('/actualizar_producto/<int:producto_id>', methods=['POST'])
def actualizar_producto(producto_id):
    cargar_datos()
    try:
        producto_a_modificar = base_de_datos["compraventa"][producto_id]

        producto_a_modificar["tipo"] = request.form['tipo']
        producto_a_modificar["titulo"] = request.form['titulo']
        producto_a_modificar["descripcion"] = request.form['descripcion']
        producto_a_modificar["precio"] = request.form['precio']
        producto_a_modificar["contacto"] = request.form['contacto']
        
        if 'imagen' in request.files:
            imagen = request.files['imagen']
            if imagen and imagen.filename:
                if producto_a_modificar.get('imagen'):
                    old_path = os.path.join(app.config['UPLOAD_FOLDER'], producto_a_modificar['imagen'])
                    if os.path.exists(old_path):
                        os.remove(old_path)

                filename = secure_filename(imagen.filename)
                imagen.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                producto_a_modificar["imagen"] = filename
        
        guardar_datos()
    except IndexError:
        pass

    return redirect(url_for('mostrar_productos'))

# NUEVA RUTA PARA ELIMINAR
@app.route('/eliminar_producto/<int:producto_id>')
def eliminar_producto(producto_id):
    cargar_datos()
    try:
        # Se elimina la imagen asociada antes de eliminar el producto
        producto_a_eliminar = base_de_datos["compraventa"][producto_id]
        if producto_a_eliminar.get('imagen'):
            image_path = os.path.join(app.config['UPLOAD_FOLDER'], producto_a_eliminar['imagen'])
            if os.path.exists(image_path):
                os.remove(image_path)
        
        del base_de_datos["compraventa"][producto_id]
        guardar_datos()
    except IndexError:
        pass # No hacemos nada si el ID no existe

    return redirect(url_for('mostrar_productos'))


@app.route('/listado_productos')
def mostrar_productos():
    cargar_datos()
    return render_template('listado_productos.html', productos=base_de_datos["compraventa"])

@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    return redirect(url_for('mostrar_formulario_condominio'))

if __name__ == '__main__':
    cargar_datos()
    if not os.path.exists(UPLOAD_FOLDER):
        os.makedirs(UPLOAD_FOLDER)
    app.run(debug=True)