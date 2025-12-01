import os
import firebase_admin
from firebase_admin import credentials, firestore
from firebase_admin.exceptions import FirebaseError

# Inicializar Firebase solo una vez
if not firebase_admin._apps:
    ruta_json = os.path.join(os.path.dirname(os.path.dirname(__file__)), "firebase_config.json")
    cred = credentials.Certificate(ruta_json)
    firebase_admin.initialize_app(cred)

db = firestore.client()

# === REGISTRO ===
def register_user(email, password, nombre, telefono):
    # TODO: [SECURITY WARNING] Passwords are currently stored in plain text.
    # This is highly insecure. Migrate to Firebase Authentication or hash passwords (e.g., bcrypt) before storing.
    try:
        users_ref = db.collection("usuarios")
        existing_user = users_ref.where(field_path="email", op_string="==", value=email).get()
        if existing_user:
            return None  # Ya existe
        users_ref.add({
            "email": email,
            "password": password,
            "nombre": nombre,
            "telefono": telefono
        })
        return True
    except FirebaseError as e:
        print("Error al registrar usuario:", e)
        return None

# === LOGIN ===
def authenticate_user(email, password):
    try:
        users_ref = db.collection("usuarios")
        # Usando kwargs para evitar warnings
        query = users_ref.where(field_path="email", op_string="==", value=email).where(field_path="password", op_string="==", value=password).get()
        if query:
            # Retornar el nombre del usuario si existe, sino "Usuario"
            user_data = query[0].to_dict()
            return user_data.get("nombre", "Usuario")
        else:
            return None
    except FirebaseError as e:
        print("Error al autenticar usuario:", e)
        return None

def get_pacientes(offline_manager=None):
    """Devuelve la lista de pacientes en Firestore incluyendo el ID del documento"""
    try:
        pacientes_ref = db.collection("pacientes")
        docs = pacientes_ref.stream()
        pacientes_list = [
            {
                "id": doc.id,
                "nombre": doc.get("nombre"),
                "edad": doc.get("edad"),
                "telefono": doc.get("telefono"),
                "sintomas": doc.get("sintomas"),
            }
            for doc in docs
        ]
        
        # Guardar en caché si tenemos manager
        if offline_manager:
            try:
                # Serializador personalizado para datetime
                def json_serial(obj):
                    if isinstance(obj, (datetime.datetime, datetime.date)):
                        return obj.isoformat()
                    raise TypeError (f"Type {type(obj)} not serializable")

                import json
                import datetime
                offline_manager.page.client_storage.set(
                    offline_manager.PACIENTES_KEY, 
                    json.dumps(pacientes_list, default=json_serial)
                )
            except Exception as cache_error:
                print(f"Error cacheando pacientes: {cache_error}")
            
        return pacientes_list
    except Exception as e:
        print("Error al obtener pacientes (posible offline):", e)
        if offline_manager:
            print("Intentando recuperar de caché local...")
            return offline_manager.get_pacientes_cache()
        return []

def add_paciente(nombre, edad, telefono, sintomas, offline_manager=None):
    """Agrega un paciente a la colección 'pacientes'"""
    # Verificar conexión antes de intentar (para evitar timeout)
    if offline_manager and not offline_manager.is_online():
        print("Modo offline detectado, encolando directamente...")
        data = {
            "nombre": nombre,
            "edad": edad,
            "telefono": telefono,
            "sintomas": sintomas
        }
        offline_manager.queue_operation("pacientes", "create", data)
        
        # Actualización optimista del caché
        try:
            import datetime
            cached = offline_manager.get_pacientes_cache()
            data_cache = data.copy()
            data_cache["id"] = "temp_" + str(datetime.datetime.now().timestamp())
            cached.append(data_cache)
            offline_manager.save_pacientes_cache_from_dicts(cached)
        except Exception as ex:
            print(f"Error actualizando caché optimista: {ex}")
            
        return "queued"

    try:
        doc_ref = db.collection("pacientes").document()
        data = {
            "nombre": nombre,
            "edad": edad,
            "telefono": telefono,
            "sintomas": sintomas
        }
        doc_ref.set(data)
        return True
    except Exception as e:
        print("Error al agregar paciente:", e)
        if offline_manager:
            print("Encolando operación offline (por error)...")
            data = {
                "nombre": nombre,
                "edad": edad,
                "telefono": telefono,
                "sintomas": sintomas
            }
            offline_manager.queue_operation("pacientes", "create", data)
            
            # Actualización optimista del caché
            try:
                import datetime
                cached = offline_manager.get_pacientes_cache()
                data_cache = data.copy()
                data_cache["id"] = "temp_" + str(datetime.datetime.now().timestamp())
                cached.append(data_cache)
                offline_manager.save_pacientes_cache_from_dicts(cached)
            except Exception as ex:
                print(f"Error actualizando caché optimista: {ex}")
                
            return "queued" # Retorno específico para offline
        return False

def update_paciente(paciente_id, nombre, edad, telefono, sintomas, offline_manager=None):
    """Actualiza los datos de un paciente por su ID"""
    if offline_manager and not offline_manager.is_online():
        data = {
            "nombre": nombre,
            "edad": edad,
            "telefono": telefono,
            "sintomas": sintomas
        }
        offline_manager.queue_operation("pacientes", "update", data, doc_id=paciente_id)
        
        # Actualización optimista del caché
        try:
            cached = offline_manager.get_pacientes_cache()
            for p in cached:
                if p.get("id") == paciente_id:
                    p.update(data)
                    break
            offline_manager.save_pacientes_cache_from_dicts(cached)
        except Exception as ex:
            print(f"Error actualizando caché optimista (update): {ex}")
        return "queued"

    try:
        data = {
            "nombre": nombre,
            "edad": edad,
            "telefono": telefono,
            "sintomas": sintomas
        }
        db.collection("pacientes").document(paciente_id).update(data)
        return True
    except Exception as e:
        print("Error al actualizar paciente:", e)
        if offline_manager:
            data = {
                "nombre": nombre,
                "edad": edad,
                "telefono": telefono,
                "sintomas": sintomas
            }
            offline_manager.queue_operation("pacientes", "update", data, doc_id=paciente_id)
            
            # Actualización optimista del caché
            try:
                cached = offline_manager.get_pacientes_cache()
                for p in cached:
                    if p.get("id") == paciente_id:
                        p.update(data)
                        break
                offline_manager.save_pacientes_cache_from_dicts(cached)
            except Exception as ex:
                print(f"Error actualizando caché optimista (update): {ex}")

            return "queued"
        return False

def delete_paciente(paciente_id, offline_manager=None):
    """Elimina un paciente por su ID"""
    if offline_manager and not offline_manager.is_online():
        offline_manager.queue_operation("pacientes", "delete", {}, doc_id=paciente_id)
        
        # Actualización optimista del caché
        try:
            cached = offline_manager.get_pacientes_cache()
            cached = [p for p in cached if p.get("id") != paciente_id]
            offline_manager.save_pacientes_cache_from_dicts(cached)
        except Exception as ex:
            print(f"Error actualizando caché optimista (delete): {ex}")
        return "queued"

    try:
        db.collection("pacientes").document(paciente_id).delete()
        return True
    except Exception as e:
        print("Error al eliminar paciente:", e)
        if offline_manager:
            offline_manager.queue_operation("pacientes", "delete", {}, doc_id=paciente_id)
            
            # Actualización optimista del caché
            try:
                cached = offline_manager.get_pacientes_cache()
                cached = [p for p in cached if p.get("id") != paciente_id]
                offline_manager.save_pacientes_cache_from_dicts(cached)
            except Exception as ex:
                print(f"Error actualizando caché optimista (delete): {ex}")

            return "queued"
        return False

def get_total_pacientes_count(db_instance=None):
    """Devuelve el número total de pacientes registrados"""
    try:
        db_to_use = db_instance if db_instance else db
        docs = db_to_use.collection("pacientes").stream()
        return len(list(docs))
    except Exception as e:
        print("Error al contar pacientes:", e)
        return 0

def get_citas_hoy_count(db_instance=None):
    """Devuelve el número de citas pendientes para el día de hoy"""
    try:
        import datetime
        from google.cloud.firestore import FieldFilter
        db_to_use = db_instance if db_instance else db
        hoy_str = datetime.date.today().strftime("%Y-%m-%d")
        fecha_inicio = f"{hoy_str} 00:00"
        fecha_fin = f"{hoy_str} 23:59"
        docs = db_to_use.collection("citas")\
            .where(filter=FieldFilter("fechaHora", ">=", fecha_inicio))\
            .where(filter=FieldFilter("fechaHora", "<=", fecha_fin))\
            .stream()
        
        count = 0
        citas_list = []
        for doc in docs:
            data = doc.to_dict()
            citas_list.append(data) # Guardar para caché
            if data.get("estado", "pendiente") == "pendiente":
                count += 1
                
        # Cachear citas de hoy (parcial, pero algo es algo)
        # Idealmente cachearíamos todas las citas en get_citas
        
        return count
    except Exception as e:
        print("Error al contar citas de hoy:", e)
        # Difícil recuperar solo las de hoy del caché si no tenemos filtro local
        # Retornamos 0 o intentamos filtrar el caché completo si existiera
        return 0

def get_citas(offline_manager=None):
    try:
        docs = db.collection("citas").stream()
        citas_list = []
        for doc in docs:
            data = doc.to_dict()
            data['id'] = doc.id
            citas_list.append(data)
            
        if offline_manager:
            try:
                def json_serial(obj):
                    if isinstance(obj, (datetime.datetime, datetime.date)):
                        return obj.isoformat()
                    raise TypeError (f"Type {type(obj)} not serializable")

                import json
                import datetime
                offline_manager.page.client_storage.set(
                    offline_manager.CITAS_KEY, 
                    json.dumps(citas_list, default=json_serial)
                )
            except Exception as cache_error:
                print(f"Error cacheando citas: {cache_error}")
            
        return citas_list
    except Exception as e:
        print("Error al obtener citas:", e)
        if offline_manager:
            return offline_manager.get_citas_cache()
        return []
