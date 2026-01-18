# Archivo: config.py (CORREGIDO)

import os
import tempfile

# Detectar si estamos en emuladores locales o en producción
if os.name == "nt":  # Windows (emuladores locales)
    TEMP_DIR = tempfile.gettempdir()  # Usar temp de Windows
else:  # Linux (Cloud Functions en producción)
    TEMP_DIR = "/tmp"

# Directorios temporales
MEDIA_DIR = os.path.join(TEMP_DIR, "patent_media")
MODEL_DIR = os.path.join(TEMP_DIR, "patent_model")
RESULTADO_DIR = os.path.join(TEMP_DIR, "patent_resultado")

# --- RUTAS DE MODELOS (SECCIÓN CORREGIDA) ---
# Se definen las dos rutas que necesita patent_detector.py
# Asegúrate de que ambos archivos .onnx estén en la misma carpeta que este config.py
BASE_DIR = os.path.dirname(__file__)
DETECTOR_MODEL_PATH = os.path.join(BASE_DIR, "best.onnx")
OCR_MODEL_PATH = os.path.join(BASE_DIR, "ocr_license_plates.onnx")


# --- CONFIGURACIÓN DE LOS MODELOS ---
YOLO_INPUT_SIZE = 640
YOLO_CONFIDENCE_THRESHOLD = 0.5  # Para la detección de la PLACA
YOLO_NMS_THRESHOLD = 0.5
OCR_CONFIDENCE_THRESHOLD = 0.32

# Extensiones de archivo permitidas
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "bmp", "webp"}

# Límites de tamaño
MAX_IMAGE_SIZE = 16 * 1024 * 1024  # 16MB

# Bucket de Firebase Storage
STORAGE_BUCKET = "digitala-spa.appspot.com"


# Crear directorios temporales si no existen
def ensure_temp_dirs():
    """Crear directorios temporales necesarios"""
    for directory in [MEDIA_DIR, MODEL_DIR, RESULTADO_DIR]:
        os.makedirs(directory, exist_ok=True)


# Configuración de CORS para Cloud Functions
CORS_ORIGINS = [
    "https://digitala-spa.firebaseapp.com",
    "https://digitala-spa.web.app",
    "http://127.0.0.1:5000",  # Emulator hosting
    "http://localhost:5000",  # Local development
    "http://127.0.0.1:5003",
    "https://firma-pdfs.digitala.cl",
]
