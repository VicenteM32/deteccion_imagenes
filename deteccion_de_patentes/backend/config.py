import os

# Ruta base del backend
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Directorios
MEDIA_DIR = os.path.join(BASE_DIR, "media")
MODEL_DIR = os.path.join(BASE_DIR, "model")
RESULTADO_DIR = os.path.join(BASE_DIR, "resultado")

# Modelos
MODEL_PATH_PT = os.path.join(MODEL_DIR, "best.pt")
MODEL_PATH_ONNX = os.path.join(MODEL_DIR, "best.onnx")

# Configuración del modelo YOLO
YOLO_INPUT_SIZE = 640
YOLO_CONFIDENCE_THRESHOLD = 0.5
YOLO_NMS_THRESHOLD = 0.4

# Extensiones de archivo permitidas
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "bmp", "webp"}

# Límites de tamaño
MAX_IMAGE_SIZE = 16 * 1024 * 1024  # 16MB

# Crear directorios si no existen
for directory in [MEDIA_DIR, MODEL_DIR, RESULTADO_DIR]:
    os.makedirs(directory, exist_ok=True)
