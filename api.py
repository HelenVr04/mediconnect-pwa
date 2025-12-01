from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import os
from dotenv import load_dotenv
from firebase_service import db, get_citas, get_total_pacientes_count, get_citas_hoy_count
import datetime
import json

load_dotenv()

app = Flask(__name__, static_folder='../public', static_url_path='')
CORS(app)  # Enable CORS for frontend

# Serve static files
@app.route('/')
def index():
    return send_from_directory(app.static_folder, 'index.html')

@app.route('/<path:path>')
def static_files(path):
    return send_from_directory(app.static_folder, path)

# API Endpoints
@app.route('/api/login', methods=['POST'])
def login():
    """Login endpoint"""
    data = request.json
    email = data.get('email')
    password = data.get('password')
    
    # Simple validation (you can enhance this)
    if email and password:
        return jsonify({
            'success': True,
            'user': {
                'name': email.split('@')[0].title(),
                'email': email
            }
        })
    return jsonify({'success': False, 'error': 'Invalid credentials'}), 401

@app.route('/api/pacientes', methods=['GET'])
def get_pacientes():
    """Get all patients"""
    try:
        pacientes_ref = db.collection('pacientes').stream()
        pacientes = []
        for doc in pacientes_ref:
            paciente = doc.to_dict()
            paciente['id'] = doc.id
            pacientes.append(paciente)
        return jsonify({'success': True, 'data': pacientes})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/pacientes', methods=['POST'])
def create_paciente():
    """Create new patient"""
    try:
        data = request.json
        doc_ref = db.collection('pacientes').add(data)
        return jsonify({'success': True, 'id': doc_ref[1].id})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/pacientes/<paciente_id>', methods=['PUT'])
def update_paciente(paciente_id):
    """Update patient"""
    try:
        data = request.json
        db.collection('pacientes').document(paciente_id).update(data)
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/pacientes/<paciente_id>', methods=['DELETE'])
def delete_paciente(paciente_id):
    """Delete patient"""
    try:
        db.collection('pacientes').document(paciente_id).delete()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/citas', methods=['GET'])
def get_citas_api():
    """Get all appointments"""
    try:
        citas_ref = db.collection('citas').stream()
        citas = []
        for doc in citas_ref:
            cita = doc.to_dict()
            cita['id'] = doc.id
            citas.append(cita)
        return jsonify({'success': True, 'data': citas})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/citas', methods=['POST'])
def create_cita():
    """Create new appointment"""
    try:
        data = request.json
        doc_ref = db.collection('citas').add(data)
        
        # Check if notification needed
        fecha_hora_str = data.get('fechaHora')
        if fecha_hora_str:
            try:
                cita_dt = datetime.datetime.strptime(fecha_hora_str, "%Y-%m-%d %H:%M")
                now = datetime.datetime.now()
                diff_seconds = (cita_dt - now).total_seconds()
                
                # If within next hour, queue notification
                if 0 < diff_seconds <= 3600:
                    notification_data = {
                        'title': 'Próxima Cita',
                        'body': f"Cita con {data.get('paciente', 'Paciente')} en {int(diff_seconds/60)} min",
                        'timestamp': str(datetime.datetime.now())
                    }
                    # Store for frontend to pick up
                    return jsonify({
                        'success': True, 
                        'id': doc_ref[1].id,
                        'notification': notification_data
                    })
            except:
                pass
        
        return jsonify({'success': True, 'id': doc_ref[1].id})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/citas/<cita_id>', methods=['PUT'])
def update_cita(cita_id):
    """Update appointment"""
    try:
        data = request.json
        db.collection('citas').document(cita_id).update(data)
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get dashboard statistics"""
    try:
        total_pacientes = get_total_pacientes_count(db)
        citas_hoy = get_citas_hoy_count(db)
        
        # Get pending appointments
        pending_citas = db.collection('citas').where('estado', '==', 'pendiente').stream()
        pending_count = len(list(pending_citas))
        
        return jsonify({
            'success': True,
            'data': {
                'total_pacientes': total_pacientes,
                'citas_hoy': citas_hoy,
                'pendientes': pending_count
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/notifications/check', methods=['GET'])
def check_notifications():
    """Check for pending notifications"""
    try:
        now = datetime.datetime.now()
        citas = db.collection('citas').where('estado', '==', 'pendiente').stream()
        
        notifications = []
        for doc in citas:
            cita = doc.to_dict()
            fecha_hora_str = cita.get('fechaHora')
            if fecha_hora_str:
                try:
                    cita_dt = datetime.datetime.strptime(fecha_hora_str, "%Y-%m-%d %H:%M")
                    diff_seconds = (cita_dt - now).total_seconds()
                    
                    # Within next hour
                    if 0 < diff_seconds <= 3600:
                        minutos = int(diff_seconds / 60)
                        notifications.append({
                            'id': doc.id,
                            'title': 'Próxima Cita',
                            'body': f"Cita con {cita.get('paciente', 'Paciente')} en {minutos} min ({fecha_hora_str})",
                            'timestamp': str(now)
                        })
                except:
                    pass
        
        return jsonify({'success': True, 'notifications': notifications})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
