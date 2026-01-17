import cv2
import base64
import numpy as np
import json
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
import os

# ==================== CONFIGURACIÓN ====================

# Cargar clasificador de rostros
try:
    # Intenta cargar desde OpenCV primero
    face_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
    )
except:
    # Si falla, usa archivo local
    face_cascade = cv2.CascadeClassifier('haarcascade_frontalface_default.xml')

# ==================== VISTA PRINCIPAL ====================

def home(request):
    """Devuelve el HTML directamente - SIN TEMPLATES"""
    html = """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Detector de Rostros</title>
        <style>
            * {
                margin: 0;
                padding: 0;
                box-sizing: border-box;
                font-family: Arial, sans-serif;
            }
            
            body {
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
                padding: 20px;
                color: white;
            }
            
            .container {
                max-width: 1200px;
                margin: 0 auto;
            }
            
            header {
                text-align: center;
                margin-bottom: 30px;
                padding: 20px;
            }
            
            h1 {
                font-size: 2.5rem;
                margin-bottom: 10px;
            }
            
            .main {
                display: flex;
                flex-wrap: wrap;
                gap: 30px;
                justify-content: center;
            }
            
            .panel {
                background: rgba(255, 255, 255, 0.1);
                backdrop-filter: blur(10px);
                border-radius: 15px;
                padding: 25px;
                box-shadow: 0 8px 25px rgba(0,0,0,0.2);
                flex: 1;
                min-width: 300px;
                max-width: 600px;
            }
            
            .camera-box {
                position: relative;
                width: 100%;
                margin-bottom: 20px;
            }
            
            canvas {
                width: 100%;
                height: auto;
                border-radius: 10px;
                background: black;
                display: block;
            }
            
            .controls {
                display: flex;
                gap: 15px;
                margin: 20px 0;
                flex-wrap: wrap;
            }
            
            button {
                padding: 12px 24px;
                border: none;
                border-radius: 8px;
                background: #4ade80;
                color: white;
                font-weight: bold;
                cursor: pointer;
                transition: 0.3s;
                flex: 1;
                min-width: 150px;
            }
            
            button:hover {
                transform: translateY(-2px);
                box-shadow: 0 5px 15px rgba(0,0,0,0.2);
            }
            
            button:disabled {
                opacity: 0.5;
                cursor: not-allowed;
            }
            
            #stopBtn {
                background: #ef4444;
            }
            
            #captureBtn {
                background: #3b82f6;
            }
            
            .stats {
                text-align: center;
                margin: 20px 0;
            }
            
            .counter {
                font-size: 3rem;
                font-weight: bold;
                color: #4ade80;
            }
            
            .file-upload {
                margin: 20px 0;
                padding: 20px;
                border: 2px dashed rgba(255,255,255,0.3);
                border-radius: 10px;
                text-align: center;
            }
            
            .file-input {
                display: none;
            }
            
            .upload-label {
                display: block;
                padding: 15px;
                background: rgba(255,255,255,0.1);
                border-radius: 8px;
                cursor: pointer;
            }
            
            .status {
                padding: 12px;
                border-radius: 8px;
                margin: 15px 0;
                text-align: center;
                background: rgba(255,255,255,0.1);
            }
            
            .active {
                color: #4ade80;
            }
            
            .error {
                color: #ef4444;
            }
            
            @media (max-width: 768px) {
                .main {
                    flex-direction: column;
                }
                
                .panel {
                    max-width: 100%;
                }
                
                .controls {
                    flex-direction: column;
                }
                
                button {
                    width: 100%;
                }
            }
        </style>
    </head>
    <body>
        <div class="container">
            <header>
                <h1>👁️ Detector de Rostros</h1>
                <p>Detección en tiempo real con OpenCV + Django</p>
            </header>
            
            <div class="main">
                <!-- CÁMARA -->
                <div class="panel">
                    <h2>📷 Cámara en Vivo</h2>
                    
                    <div class="camera-box">
                        <canvas id="cameraCanvas"></canvas>
                    </div>
                    
                    <div class="controls">
                        <button id="startBtn">▶️ Activar Cámara</button>
                        <button id="stopBtn" disabled>⏹️ Detener</button>
                        <button id="captureBtn" disabled>📸 Capturar</button>
                    </div>
                    
                    <div class="stats">
                        <div class="counter" id="faceCount">0</div>
                        <p>Rostros Detectados</p>
                    </div>
                    
                    <div class="status" id="cameraStatus">
                        Presiona "Activar Cámara" para comenzar
                    </div>
                </div>
                
                <!-- SUBIR IMAGEN -->
                <div class="panel">
                    <h2>📁 Subir Imagen</h2>
                    
                    <div class="file-upload">
                        <input type="file" id="fileInput" class="file-input" accept="image/*">
                        <label for="fileInput" class="upload-label">
                            📎 Seleccionar Imagen
                        </label>
                        <p style="margin-top:10px;opacity:0.8">o arrastra aquí</p>
                    </div>
                    
                    <div class="stats">
                        <div class="counter" id="uploadCount">0</div>
                        <p>Rostros en Imagen</p>
                    </div>
                    
                    <div class="status" id="uploadStatus">
                        Selecciona una imagen
                    </div>
                    
                    <div style="margin-top:20px">
                        <canvas id="resultCanvas" style="width:100%; border-radius:10px; background:#000;"></canvas>
                    </div>
                </div>
            </div>
        </div>

        <script>
            // ============== ELEMENTOS ==============
            const cameraCanvas = document.getElementById('cameraCanvas');
            const ctx = cameraCanvas.getContext('2d');
            const resultCanvas = document.getElementById('resultCanvas');
            const resultCtx = resultCanvas.getContext('2d');
            const faceCount = document.getElementById('faceCount');
            const uploadCount = document.getElementById('uploadCount');
            const cameraStatus = document.getElementById('cameraStatus');
            const uploadStatus = document.getElementById('uploadStatus');
            const fileInput = document.getElementById('fileInput');
            
            // Botones
            const startBtn = document.getElementById('startBtn');
            const stopBtn = document.getElementById('stopBtn');
            const captureBtn = document.getElementById('captureBtn');
            
            // ============== VARIABLES ==============
            let videoStream = null;
            let isActive = false;
            let detectInterval = null;
            const DETECT_DELAY = 500; // 500ms = 2 FPS (sin parpadeo)
            
            // ============== CÁMARA ==============
            startBtn.addEventListener('click', async () => {
                try {
                    const stream = await navigator.mediaDevices.getUserMedia({
                        video: { width: 640, height: 480 },
                        audio: false
                    });
                    
                    videoStream = stream;
                    
                    // Crear video oculto
                    const video = document.createElement('video');
                    video.srcObject = stream;
                    video.playsInline = true;
                    
                    await new Promise((resolve) => {
                        video.onloadedmetadata = () => {
                            video.play();
                            cameraCanvas.width = video.videoWidth;
                            cameraCanvas.height = video.videoHeight;
                            resolve();
                        };
                    });
                    
                    isActive = true;
                    updateUI();
                    
                    // Guardar video para usarlo después
                    window.videoElement = video;
                    
                    // Iniciar detección
                    startDetection(video);
                    
                } catch (error) {
                    cameraStatus.textContent = 'Error: No se pudo acceder a la cámara';
                    cameraStatus.className = 'status error';
                    console.error(error);
                }
            });
            
            stopBtn.addEventListener('click', () => {
                if (videoStream) {
                    videoStream.getTracks().forEach(track => track.stop());
                    videoStream = null;
                }
                
                isActive = false;
                if (detectInterval) {
                    clearInterval(detectInterval);
                    detectInterval = null;
                }
                
                ctx.clearRect(0, 0, cameraCanvas.width, cameraCanvas.height);
                updateUI();
            });
            
            captureBtn.addEventListener('click', () => {
                if (!isActive) return;
                
                const link = document.createElement('a');
                link.download = 'rostros-' + Date.now() + '.png';
                link.href = cameraCanvas.toDataURL();
                link.click();
                
                cameraStatus.textContent = '¡Foto capturada!';
                setTimeout(() => {
                    if (isActive) cameraStatus.textContent = 'Detectando rostros...';
                }, 2000);
            });
            
            // ============== DETECCIÓN ==============
            function startDetection(video) {
                detectInterval = setInterval(async () => {
                    if (!isActive || !video) return;
                    
                    // 1. Copiar frame del video al canvas
                    ctx.drawImage(video, 0, 0);
                    
                    // 2. Enviar para detección
                    try {
                        const imageData = cameraCanvas.toDataURL('image/jpeg', 0.7);
                        
                        const response = await fetch('/api/detectar/', {
                            method: 'POST',
                            headers: {
                                'Content-Type': 'application/json',
                                'X-CSRFToken': getCSRFToken()
                            },
                            body: JSON.stringify({ image: imageData })
                        });
                        
                        const data = await response.json();
                        
                        if (data.success) {
                            // Actualizar contador
                            faceCount.textContent = data.cantidad;
                            
                            // Limpiar y volver a dibujar video
                            ctx.drawImage(video, 0, 0);
                            
                            // Dibujar rostros detectados
                            data.rostros.forEach((face, i) => {
                                // Rectángulo
                                ctx.strokeStyle = '#4ade80';
                                ctx.lineWidth = 3;
                                ctx.strokeRect(face.x, face.y, face.w, face.h);
                                
                                // Etiqueta
                                ctx.fillStyle = '#4ade80';
                                ctx.fillRect(face.x, face.y - 25, 80, 25);
                                ctx.fillStyle = 'white';
                                ctx.font = 'bold 14px Arial';
                                ctx.fillText('Rostro ' + (i + 1), face.x + 5, face.y - 8);
                            });
                        }
                    } catch (error) {
                        console.error('Error detección:', error);
                    }
                    
                }, DETECT_DELAY);
            }
            
            // ============== SUBIR IMAGEN ==============
            fileInput.addEventListener('change', handleImageUpload);
            
            // Drag & Drop
            const uploadZone = document.querySelector('.file-upload');
            uploadZone.addEventListener('dragover', (e) => {
                e.preventDefault();
                uploadZone.style.background = 'rgba(255,255,255,0.2)';
            });
            
            uploadZone.addEventListener('dragleave', () => {
                uploadZone.style.background = '';
            });
            
            uploadZone.addEventListener('drop', (e) => {
                e.preventDefault();
                uploadZone.style.background = '';
                
                if (e.dataTransfer.files.length) {
                    fileInput.files = e.dataTransfer.files;
                    handleImageUpload();
                }
            });
            
            async function handleImageUpload() {
                const file = fileInput.files[0];
                if (!file || !file.type.startsWith('image/')) {
                    uploadStatus.textContent = 'Selecciona una imagen válida';
                    uploadStatus.className = 'status error';
                    return;
                }
                
                try {
                    uploadStatus.textContent = 'Procesando imagen...';
                    uploadStatus.className = 'status';
                    
                    const formData = new FormData();
                    formData.append('image', file);
                    
                    const response = await fetch('/api/upload/', {
                        method: 'POST',
                        headers: {
                            'X-CSRFToken': getCSRFToken()
                        },
                        body: formData
                    });
                    
                    const data = await response.json();
                    
                    if (data.success) {
                        uploadCount.textContent = data.cantidad;
                        uploadStatus.textContent = data.cantidad + ' rostro(s) detectado(s)';
                        uploadStatus.className = 'status active';
                        
                        // Mostrar imagen con resultados
                        const img = new Image();
                        img.onload = () => {
                            resultCanvas.width = img.width;
                            resultCanvas.height = img.height;
                            resultCtx.drawImage(img, 0, 0);
                            
                            // Dibujar rostros detectados
                            data.rostros.forEach((face, i) => {
                                resultCtx.strokeStyle = '#3b82f6';
                                resultCtx.lineWidth = 3;
                                resultCtx.strokeRect(face.x, face.y, face.w, face.h);
                                
                                resultCtx.fillStyle = '#3b82f6';
                                resultCtx.fillRect(face.x, face.y - 30, 100, 30);
                                resultCtx.fillStyle = 'white';
                                resultCtx.font = 'bold 16px Arial';
                                resultCtx.fillText('Rostro ' + (i + 1), face.x + 5, face.y - 10);
                            });
                        };
                        
                        const reader = new FileReader();
                        reader.onload = (e) => {
                            img.src = e.target.result;
                        };
                        reader.readAsDataURL(file);
                        
                    } else {
                        uploadStatus.textContent = 'Error: ' + data.error;
                        uploadStatus.className = 'status error';
                    }
                    
                } catch (error) {
                    uploadStatus.textContent = 'Error al procesar';
                    uploadStatus.className = 'status error';
                    console.error(error);
                }
            }
            
            // ============== UTILIDADES ==============
            function updateUI() {
                if (isActive) {
                    startBtn.disabled = true;
                    stopBtn.disabled = false;
                    captureBtn.disabled = false;
                    cameraStatus.textContent = 'Detectando rostros...';
                    cameraStatus.className = 'status active';
                } else {
                    startBtn.disabled = false;
                    stopBtn.disabled = true;
                    captureBtn.disabled = true;
                    cameraStatus.textContent = 'Cámara desactivada';
                    cameraStatus.className = 'status';
                    faceCount.textContent = '0';
                }
            }
            
            function getCSRFToken() {
                const name = 'csrftoken';
                let cookieValue = null;
                if (document.cookie && document.cookie !== '') {
                    const cookies = document.cookie.split(';');
                    for (let cookie of cookies) {
                        cookie = cookie.trim();
                        if (cookie.startsWith(name + '=')) {
                            cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                            break;
                        }
                    }
                }
                return cookieValue || '';
            }
            
            // Limpiar al salir
            window.addEventListener('beforeunload', () => {
                if (videoStream) {
                    videoStream.getTracks().forEach(track => track.stop());
                }
            });
            
            // Pausar cuando no está visible
            document.addEventListener('visibilitychange', () => {
                if (document.hidden && detectInterval) {
                    clearInterval(detectInterval);
                    detectInterval = null;
                } else if (!document.hidden && isActive && !detectInterval) {
                    if (window.videoElement) {
                        startDetection(window.videoElement);
                    }
                }
            });
        </script>
    </body>
    </html>
    """
    return HttpResponse(html)

# ==================== APIS ====================

@csrf_exempt
def detectar_rostros(request):
    """API para detección desde cámara"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            image_data = data.get('image', '')
            
            if not image_data:
                return JsonResponse({
                    'success': False,
                    'error': 'No se recibió imagen',
                    'cantidad': 0,
                    'rostros': []
                }, status=400)
            
            # Decodificar base64
            if ',' in image_data:
                img_bytes = base64.b64decode(image_data.split(',')[1])
            else:
                img_bytes = base64.b64decode(image_data)
            
            # Convertir a imagen
            np_arr = np.frombuffer(img_bytes, np.uint8)
            img = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
            
            if img is None:
                return JsonResponse({
                    'success': False,
                    'error': 'Imagen no válida',
                    'cantidad': 0,
                    'rostros': []
                }, status=400)
            
            # Detectar rostros
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray, 1.1, 5)
            
            # Preparar respuesta
            rostros = []
            for (x, y, w, h) in faces:
                rostros.append({
                    'x': int(x),
                    'y': int(y),
                    'w': int(w),
                    'h': int(h)
                })
            
            return JsonResponse({
                'success': True,
                'cantidad': len(rostros),
                'rostros': rostros,
                'width': img.shape[1],
                'height': img.shape[0]
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e),
                'cantidad': 0,
                'rostros': []
            }, status=500)
    
    return JsonResponse({'error': 'Método no permitido'}, status=405)

@csrf_exempt
def upload_image(request):
    """API para subir imágenes"""
    if request.method == 'POST':
        try:
            if 'image' not in request.FILES:
                return JsonResponse({
                    'success': False,
                    'error': 'No se subió imagen'
                }, status=400)
            
            imagen = request.FILES['image']
            
            # Leer imagen
            img_bytes = imagen.read()
            np_arr = np.frombuffer(img_bytes, np.uint8)
            img = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
            
            if img is None:
                return JsonResponse({
                    'success': False,
                    'error': 'Formato no soportado'
                }, status=400)
            
            # Detectar rostros
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray, 1.1, 5)
            
            # Preparar respuesta
            rostros = []
            for (x, y, w, h) in faces:
                rostros.append({
                    'x': int(x),
                    'y': int(y),
                    'w': int(w),
                    'h': int(h)
                })
            
            return JsonResponse({
                'success': True,
                'cantidad': len(rostros),
                'rostros': rostros,
                'filename': imagen.name
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)
    
    return JsonResponse({'error': 'Método no permitido'}, status=405)

def test_api(request):
    """API de prueba"""
    return JsonResponse({
        'status': 'ok',
        'message': 'Servicio de detección facial activo'
    })