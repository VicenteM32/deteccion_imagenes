from flask import Flask, request, send_from_directory, jsonify, send_file
from flask_cors import CORS
from config import MEDIA_DIR, RESULTADO_DIR, ALLOWED_EXTENSIONS, MAX_IMAGE_SIZE
from patent_detector import PatentDetector
import os
import time
import cv2
import uuid
from werkzeug.utils import secure_filename
import logging

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

# Configurar tamaño máximo de archivo
app.config["MAX_CONTENT_LENGTH"] = MAX_IMAGE_SIZE

# Crear las carpetas necesarias si no existen
for directory in [MEDIA_DIR, RESULTADO_DIR]:
    if not os.path.exists(directory):
        os.makedirs(directory)

# Inicializar detector global
detector = None


def init_detector():
    """Inicializar el detector de patentes"""
    global detector
    try:
        detector = PatentDetector()
        logger.info("✅ Detector de patentes inicializado")
        return True
    except Exception as e:
        logger.error(f"❌ Error inicializando detector: {e}")
        return False


def allowed_file(filename):
    """Verificar si el archivo tiene una extensión permitida"""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/ping")
def ping():
    """Endpoint de prueba"""
    status = "✅ Activo" if detector else "❌ Detector no inicializado"
    return jsonify(
        {
            "message": f"Backend activo",
            "detector_status": status,
            "timestamp": time.time(),
        }
    )


@app.route("/health")
def health():
    """Endpoint de salud detallado"""
    return jsonify(
        {
            "status": "healthy",
            "detector_loaded": detector is not None,
            "ocr_available": detector.ocr_available if detector else False,
            "model_path": "model/best.onnx",
            "directories": {
                "media": os.path.exists(MEDIA_DIR),
                "resultado": os.path.exists(RESULTADO_DIR),
            },
        }
    )


# Endpoint existente de subida de archivos multimedia
@app.route("/upload_media", methods=["POST"])
def upload_media():
    """Subir archivos multimedia"""
    if "files" in request.files:
        files = request.files.getlist("files")
    else:
        files = [f for k, f in request.files.items()]

    files_saved = []
    for file in files:
        if file and allowed_file(file.filename):
            safe_filename = f"{int(time.time())}_{secure_filename(file.filename)}"
            save_path = os.path.join(MEDIA_DIR, safe_filename)
            file.save(save_path)
            files_saved.append(safe_filename)

    if not files_saved:
        return jsonify({"error": "No se subió ningún archivo válido"}), 400

    return (
        jsonify({"message": "Archivos subidos correctamente", "files": files_saved}),
        200,
    )


@app.route("/detect", methods=["POST"])
def detect_license_plates():
    """
    Endpoint principal para detectar patentes
    """
    if not detector:
        return jsonify({"error": "Detector no inicializado"}), 500

    try:
        # Obtener parámetros
        blur_all = request.form.get("blur_all", "false").lower() == "true"
        return_processed_image = (
            request.form.get("return_image", "false").lower() == "true"
        )
        save_result = request.form.get("save_result", "true").lower() == "true"

        # Verificar que se subió un archivo
        if "file" not in request.files:
            return jsonify({"error": "No se encontró archivo de imagen"}), 400

        file = request.files["file"]
        if file.filename == "":
            return jsonify({"error": "No se seleccionó archivo"}), 400

        if not allowed_file(file.filename):
            return (
                jsonify(
                    {
                        "error": "Tipo de archivo no permitido",
                        "allowed_types": list(ALLOWED_EXTENSIONS),
                    }
                ),
                400,
            )

        # Generar ID único para esta detección
        detection_id = str(uuid.uuid4())

        # Guardar archivo temporal
        temp_filename = f"temp_{detection_id}_{secure_filename(file.filename)}"
        temp_path = os.path.join(MEDIA_DIR, temp_filename)
        file.save(temp_path)

        # Cargar imagen
        image = cv2.imread(temp_path)
        if image is None:
            os.remove(temp_path)
            return jsonify({"error": "No se pudo cargar la imagen"}), 400

        # Ejecutar detección
        logger.info(f"Procesando imagen: {file.filename}")
        detections = detector.detect_and_extract(image)

        # Aplicar difuminado
        processed_image = detector.apply_blur_to_detections(image, detections, blur_all)

        # Preparar respuesta
        response_data = {
            "success": True,
            "detection_id": detection_id,
            "filename": file.filename,
            "total_detections": len(detections),
            "valid_license_plates": sum(1 for d in detections if d.is_valid_license),
            "detections": [],
        }

        # Agregar información de cada detección
        for i, detection in enumerate(detections):
            detection_info = {
                "id": i,
                "bbox": {
                    "x": detection.x,
                    "y": detection.y,
                    "width": detection.width,
                    "height": detection.height,
                },
                "confidence": round(detection.confidence, 3),
                "text": detection.text,
                "is_valid_license": detection.is_valid_license,
                "pattern_matched": detection.pattern_matched,
            }
            response_data["detections"].append(detection_info)

        # Guardar imagen procesada si se solicita
        processed_filename = None
        if save_result:
            processed_filename = f"processed_{detection_id}.jpg"
            processed_path = os.path.join(RESULTADO_DIR, processed_filename)
            cv2.imwrite(processed_path, processed_image)
            response_data["processed_image_url"] = f"/resultado/{processed_filename}"

        # Incluir imagen en base64 si se solicita
        if return_processed_image:
            import base64

            _, buffer = cv2.imencode(".jpg", processed_image)
            image_base64 = base64.b64encode(buffer).decode("utf-8")
            response_data["processed_image_base64"] = image_base64

        # Limpiar archivo temporal
        os.remove(temp_path)

        logger.info(
            f"Detección completada: {len(detections)} objetos, "
            f"{response_data['valid_license_plates']} patentes válidas"
        )

        return jsonify(response_data)

    except Exception as e:
        # Limpiar archivo temporal si existe
        if "temp_path" in locals() and os.path.exists(temp_path):
            os.remove(temp_path)

        logger.error(f"Error en detección: {e}")
        return jsonify({"error": f"Error interno: {str(e)}"}), 500


@app.route("/detect_from_media/<filename>", methods=["POST"])
def detect_from_existing_media(filename):
    """
    Detectar patentes en un archivo ya subido a media
    """
    if not detector:
        return jsonify({"error": "Detector no inicializado"}), 500

    try:
        # Verificar que el archivo existe
        file_path = os.path.join(MEDIA_DIR, filename)
        if not os.path.exists(file_path):
            return jsonify({"error": "Archivo no encontrado"}), 404

        # Parámetros
        blur_all = request.form.get("blur_all", "false").lower() == "true"

        # Cargar imagen
        image = cv2.imread(file_path)
        if image is None:
            return jsonify({"error": "No se pudo cargar la imagen"}), 400

        # Ejecutar detección
        detection_id = str(uuid.uuid4())
        detections = detector.detect_and_extract(image)

        # Aplicar difuminado
        processed_image = detector.apply_blur_to_detections(image, detections, blur_all)

        # Guardar resultado
        processed_filename = f"processed_{detection_id}_{filename}"
        processed_path = os.path.join(RESULTADO_DIR, processed_filename)
        cv2.imwrite(processed_path, processed_image)

        # Respuesta
        response_data = {
            "success": True,
            "detection_id": detection_id,
            "source_filename": filename,
            "total_detections": len(detections),
            "valid_license_plates": sum(1 for d in detections if d.is_valid_license),
            "processed_image_url": f"/resultado/{processed_filename}",
            "detections": [
                {
                    "id": i,
                    "bbox": {"x": d.x, "y": d.y, "width": d.width, "height": d.height},
                    "confidence": round(d.confidence, 3),
                    "text": d.text,
                    "is_valid_license": d.is_valid_license,
                    "pattern_matched": d.pattern_matched,
                }
                for i, d in enumerate(detections)
            ],
        }

        return jsonify(response_data)

    except Exception as e:
        logger.error(f"Error en detección desde media: {e}")
        return jsonify({"error": f"Error interno: {str(e)}"}), 500


# Endpoints existentes...
@app.route("/media")
def list_media():
    """Listar archivos multimedia"""
    files = []
    for filename in os.listdir(MEDIA_DIR):
        filepath = os.path.join(MEDIA_DIR, filename)
        if os.path.isfile(filepath):
            ext = filename.rsplit(".", 1)[-1].lower()
            stats = os.stat(filepath)
            file_type = (
                "image"
                if ext in ["png", "jpg", "jpeg", "webp", "gif"]
                else (
                    "video"
                    if ext in ["mp4", "avi", "mov", "mkv", "webm", "mpeg"]
                    else "unknown"
                )
            )
            files.append(
                {
                    "filename": filename,
                    "type": file_type,
                    "size_kb": round(stats.st_size / 1024, 2),
                    "created": stats.st_ctime,
                    "modified": stats.st_mtime,
                    "url": f"/media/{filename}",
                }
            )
    files.sort(key=lambda x: x["created"], reverse=True)
    return jsonify(files)


@app.route("/media/<filename>")
def get_media(filename):
    """Servir archivo multimedia"""
    return send_from_directory(MEDIA_DIR, filename)


@app.route("/resultado/<filename>")
def get_result(filename):
    """Servir archivo de resultado procesado"""
    return send_from_directory(RESULTADO_DIR, filename)


@app.route("/media/<filename>", methods=["DELETE"])
def delete_media(filename):
    """Eliminar archivo multimedia"""
    file_path = os.path.join(MEDIA_DIR, filename)
    if os.path.exists(file_path):
        os.remove(file_path)
        return jsonify({"message": "Archivo eliminado"}), 200
    else:
        return jsonify({"error": "Archivo no encontrado"}), 404


@app.route("/batch_detect", methods=["POST"])
def batch_detect():
    """
    Procesar múltiples imágenes en lote
    """
    if not detector:
        return jsonify({"error": "Detector no inicializado"}), 500

    try:
        files = request.files.getlist("files")
        if not files:
            return jsonify({"error": "No se encontraron archivos"}), 400

        blur_all = request.form.get("blur_all", "false").lower() == "true"
        results = []

        for file in files:
            if file and allowed_file(file.filename):
                try:
                    # Procesar cada archivo
                    detection_id = str(uuid.uuid4())

                    # Guardar temporalmente
                    temp_filename = (
                        f"batch_temp_{detection_id}_{secure_filename(file.filename)}"
                    )
                    temp_path = os.path.join(MEDIA_DIR, temp_filename)
                    file.save(temp_path)

                    # Procesar
                    image = cv2.imread(temp_path)
                    if image is not None:
                        detections = detector.detect_and_extract(image)
                        processed_image = detector.apply_blur_to_detections(
                            image, detections, blur_all
                        )

                        # Guardar resultado
                        processed_filename = f"batch_processed_{detection_id}.jpg"
                        processed_path = os.path.join(RESULTADO_DIR, processed_filename)
                        cv2.imwrite(processed_path, processed_image)

                        results.append(
                            {
                                "filename": file.filename,
                                "detection_id": detection_id,
                                "success": True,
                                "total_detections": len(detections),
                                "valid_licenses": sum(
                                    1 for d in detections if d.is_valid_license
                                ),
                                "processed_image_url": f"/resultado/{processed_filename}",
                            }
                        )
                    else:
                        results.append(
                            {
                                "filename": file.filename,
                                "success": False,
                                "error": "No se pudo cargar la imagen",
                            }
                        )

                    # Limpiar archivo temporal
                    if os.path.exists(temp_path):
                        os.remove(temp_path)

                except Exception as e:
                    results.append(
                        {"filename": file.filename, "success": False, "error": str(e)}
                    )

        return jsonify(
            {
                "success": True,
                "total_files": len(files),
                "processed_files": len([r for r in results if r.get("success", False)]),
                "failed_files": len(
                    [r for r in results if not r.get("success", False)]
                ),
                "results": results,
            }
        )

    except Exception as e:
        logger.error(f"Error en procesamiento por lotes: {e}")
        return jsonify({"error": f"Error interno: {str(e)}"}), 500


if __name__ == "__main__":
    print("🚀 Iniciando API de Detección de Patentes con YOLO + OCR...")
    print("📋 Endpoints disponibles:")
    print("   GET  /ping                          - Test de conexión")
    print("   GET  /health                        - Estado detallado del sistema")
    print("   POST /upload_media                  - Subir archivos multimedia")
    print("   GET  /media                         - Listar archivos multimedia")
    print("   GET  /media/<filename>              - Obtener archivo multimedia")
    print("   DELETE /media/<filename>            - Eliminar archivo multimedia")
    print("   POST /detect                        - Detectar patentes (archivo nuevo)")
    print("   POST /detect_from_media/<filename>  - Detectar en archivo existente")
    print("   POST /batch_detect                  - Procesamiento por lotes")
    print("   GET  /resultado/<filename>          - Obtener imagen procesada")

    # Inicializar detector
    if init_detector():
        print("✅ Detector inicializado correctamente")
        print(f"✅ OCR disponible: {detector.ocr_available}")
    else:
        print("❌ Error al inicializar detector")

    print("\n🌐 Servidor iniciando en http://localhost:5000")
    app.run(debug=True, host="0.0.0.0", port=5000)
