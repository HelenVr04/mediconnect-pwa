import flet as ft
import json
import datetime
import socket
from firebase_admin import firestore

class OfflineManager:
    def __init__(self, page: ft.Page, db):
        self.page = page
        self.db = db
        self.PENDING_OPS_KEY = "pending_operations"
        self.PACIENTES_KEY = "cached_pacientes"
        self.CITAS_KEY = "cached_citas"
        
    def is_online(self):
        try:
            # Intentar conectar a Google DNS
            socket.create_connection(("8.8.8.8", 53), timeout=3)
            return True
        except OSError:
            return False
        
    def save_pacientes_cache(self, pacientes_list):
        """Guarda la lista de pacientes en caché local"""
        try:
            data = [p.to_dict() for p in pacientes_list]
            self.page.client_storage.set(self.PACIENTES_KEY, json.dumps(data))
            print("Pacientes cacheados localmente")
        except Exception as e:
            print(f"Error cacheando pacientes: {e}")
            
    def save_pacientes_cache_from_dicts(self, pacientes_list):
        """Guarda la lista de pacientes (dicts) en caché local"""
        try:
            self.page.client_storage.set(self.PACIENTES_KEY, json.dumps(pacientes_list))
            print("Pacientes cacheados localmente (manual)")
        except Exception as e:
            print(f"Error cacheando pacientes manual: {e}")

    def get_pacientes_cache(self):
        """Recupera pacientes del caché local"""
        try:
            data = self.page.client_storage.get(self.PACIENTES_KEY)
            if data:
                return json.loads(data)
            return []
        except Exception as e:
            print(f"Error leyendo caché pacientes: {e}")
            return []

    def save_citas_cache_from_dicts(self, citas_list):
        """Guarda la lista de citas (dicts) en caché local"""
        try:
            self.page.client_storage.set(self.CITAS_KEY, json.dumps(citas_list))
            print("Citas cacheadas localmente (manual)")
        except Exception as e:
            print(f"Error cacheando citas manual: {e}")

    def get_citas_cache(self):
        """Recupera citas del caché local"""
        try:
            data = self.page.client_storage.get(self.CITAS_KEY)
            if data:
                return json.loads(data)
            return []
        except Exception as e:
            print(f"Error leyendo caché citas: {e}")
            return []

    def queue_operation(self, collection, operation, data, doc_id=None):
        """Encola una operación para cuando vuelva la conexión"""
        try:
            pending = self.get_pending_operations()
            
            # Deduplicación: Verificar si ya existe una operación idéntica
            # Ignoramos el timestamp para la comparación
            for op in pending:
                if (op.get("collection") == collection and 
                    op.get("operation") == operation and 
                    op.get("doc_id") == doc_id):
                    
                    # Para 'create', comparamos la data completa
                    if operation == "create" and op.get("data") == data:
                        print("Operación duplicada detectada, ignorando.")
                        return True
                    
                    # Para 'update' o 'delete', si es el mismo ID, actualizamos la data o ignoramos
                    if operation in ["update", "delete"] and doc_id:
                        print("Actualizando operación pendiente existente.")
                        op["data"] = data
                        op["timestamp"] = str(datetime.datetime.now())
                        self.page.client_storage.set(self.PENDING_OPS_KEY, json.dumps(pending))
                        return True

            op = {
                "collection": collection,
                "operation": operation, # "create", "update", "delete"
                "data": data,
                "doc_id": doc_id,
                "timestamp": str(datetime.datetime.now())
            }
            pending.append(op)
            self.page.client_storage.set(self.PENDING_OPS_KEY, json.dumps(pending))
            print(f"Operación encolada: {operation} en {collection}")
            return True
        except Exception as e:
            print(f"Error encolando operación: {e}")
            return False

    def get_pending_operations(self):
        """Obtiene operaciones pendientes"""
        try:
            data = self.page.client_storage.get(self.PENDING_OPS_KEY)
            if data:
                return json.loads(data)
            return []
        except:
            return []

    def clear_pending_operations(self):
        self.page.client_storage.remove(self.PENDING_OPS_KEY)

    def sync_pending_operations(self):
        """Sincroniza las operaciones pendientes con Firestore"""
        pending = self.get_pending_operations()
        if not pending:
            return 0

        print(f"Sincronizando {len(pending)} operaciones pendientes...")
        successful_ops = []
        failed_ops = []

        for op in pending:
            try:
                collection = op.get("collection")
                operation = op.get("operation")
                data = op.get("data")
                doc_id = op.get("doc_id")

                col_ref = self.db.collection(collection)

                if operation == "create":
                    if doc_id:
                        col_ref.document(doc_id).set(data)
                    else:
                        col_ref.add(data)
                elif operation == "update":
                    if doc_id:
                        col_ref.document(doc_id).update(data)
                elif operation == "delete":
                    if doc_id:
                        col_ref.document(doc_id).delete()

                successful_ops.append(op)
            except Exception as e:
                print(f"Error sincronizando operación {op}: {e}")
                failed_ops.append(op)

        # Actualizar cola con las fallidas (si las hay)
        if failed_ops:
            self.page.client_storage.set(self.PENDING_OPS_KEY, json.dumps(failed_ops))
        else:
            self.clear_pending_operations()

        return len(successful_ops)
