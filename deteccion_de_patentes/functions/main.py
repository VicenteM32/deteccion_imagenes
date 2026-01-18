from firebase_functions import https_fn, options
from firebase_admin import initialize_app
from firebase_admin import storage
import json
import time
import cv2
import base64
import logging
import numpy as np
import requests
import tempfile
import uuid
import os

# Importar nuestros módulos
from config import (
    ALLOWED_EXTENSIONS,
    MAX_IMAGE_SIZE,
    ensure_temp_dirs,
    STORAGE_BUCKET,
)
from patent_detector import PatentDetector
from video_patent_detector import VideoPatentDetector

# Inicializar Firebase Admin
initialize_app()

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Detectores globales (se inicializan lazy)
detector = None
video_detector = None


def get_detector():
    """Obtener detector de imágenes inicializado (lazy loading)"""
    global detector
    if detector is None:
        try:
            logger.info("🔄 Inicializando detector de patentes...")
            detector = PatentDetector()
            logger.info("✅ Detector de patentes inicializado correctamente")
        except Exception as e:
            logger.error(f"❌ Error inicializando detector: {e}")
            raise
    return detector


def get_video_detector():
    """Obtener detector de video inicializado (lazy loading)"""
    global video_detector
    if video_detector is None:
        try:
            logger.info("🎬 Inicializando detector de video...")
            video_detector = VideoPatentDetector()
            logger.info("✅ Detector de video inicializado correctamente")
        except Exception as e:
            logger.error(f"❌ Error inicializando detector de video: {e}")
            raise
    return video_detector


def allowed_file(filename):
    """Verificar si el archivo tiene una extensión permitida"""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# ============================================================================
# CONFIGURACIÓN CORS UNIFICADA
# ============================================================================

# Configuración CORS simplificada - SOLO UNA VEZ
CORS_CONFIG = options.CorsOptions(
    cors_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5002",
    ],
    cors_methods=["GET", "POST", "OPTIONS"],
)


def create_response(data, status=200):
    """Helper para crear respuestas consistentes"""
    return https_fn.Response(
        json.dumps(data) if not isinstance(data, str) else data,
        status=status,
        headers={
            "Content-Type": "application/json",
        },
    )


# ============================================================================
# FUNCIONES PRINCIPALES - IMÁGENES
# ============================================================================


@https_fn.on_request(timeout_sec=60, memory=options.MemoryOption.GB_1, cors=CORS_CONFIG)
def ping_api(req: https_fn.Request) -> https_fn.Response:
    """Endpoint de ping - funcional"""
    try:
        if req.method == "OPTIONS":
            return https_fn.Response(status=200)

        try:
            det = get_detector()
            status_img = "✅ Activo"
        except Exception as e:
            logger.error(f"Error en ping detector imágenes: {e}")
            status_img = "❌ Detector imágenes no inicializado"

        try:
            vid_det = get_video_detector()
            status_vid = "✅ Activo"
        except Exception as e:
            logger.error(f"Error en ping detector video: {e}")
            status_vid = "❌ Detector video no inicializado"

        response_data = {
            "message": "Backend activo",
            "image_detector_status": status_img,
            "video_detector_status": status_vid,
            "timestamp": time.time(),
        }

        return create_response(response_data)

    except Exception as e:
        logger.error(f"❌ Error en ping: {e}")
        return create_response({"error": str(e)}, 500)


@https_fn.on_request(
    timeout_sec=600,  # 10 minutos para detección
    memory=options.MemoryOption.GB_2,  # 2GB para el modelo
    cors=CORS_CONFIG,
)
def detect_patents_api(req: https_fn.Request) -> https_fn.Response:
    """API de detección de patentes en imágenes - FUNCIONAL ✅"""
    try:
        if req.method == "OPTIONS":
            return https_fn.Response(status=200)

        logger.info("🔍 Iniciando detección de patentes en imagen...")

        # Obtener detector
        det = get_detector()

        if req.method != "POST":
            return create_response(
                {"error": "Método no soportado. Usa POST.", "success": False}, 405
            )

        # Determinar tipo de contenido
        content_type = req.headers.get("content-type", "").lower()

        # Intentar obtener JSON primero, si falla asumir que es binario
        request_json = req.get_json(silent=True)

        if request_json and "image_url" in request_json:
            # Modo JSON: espera URL de imagen
            try:
                image_url = request_json["image_url"]
                blur_all = request_json.get("blur_all", False)
                return_processed_image = request_json.get("return_image", False)

                logger.info(f"📥 Descargando imagen desde: {image_url}")

                # Descargar imagen
                response = requests.get(image_url, timeout=30)
                if response.status_code != 200:
                    return create_response(
                        {
                            "error": f"No se pudo descargar imagen: HTTP {response.status_code}",
                            "success": False,
                        },
                        400,
                    )

                file_content = response.content
                filename = image_url.split("/")[-1] or "imagen_desde_url.jpg"

            except Exception as e:
                return create_response(
                    {"error": f"Error procesando JSON: {str(e)}", "success": False}, 400
                )

        else:
            # Modo binario: datos de imagen directos
            file_content = req.data
            filename = "imagen_binaria.jpg"
            blur_all = False
            return_processed_image = True

            if not file_content:
                return create_response(
                    {
                        "error": "No se recibieron datos de imagen",
                        "info": "Envía los datos de la imagen como contenido binario del POST",
                        "success": False,
                    },
                    400,
                )

        # Procesar imagen
        logger.info(
            f"🖼️ Procesando imagen: {filename}, tamaño: {len(file_content)} bytes"
        )

        # Decodificar imagen
        nparr = np.frombuffer(file_content, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if image is None:
            return create_response(
                {
                    "error": "No se pudo decodificar la imagen. Verifica que sea un formato válido (JPG, PNG, etc.)",
                    "success": False,
                },
                400,
            )

        # Ejecutar detección
        logger.info("🔍 Ejecutando detección...")
        detections = det.detect_and_extract(image)
        logger.info(f"✅ Detección completada: {len(detections)} objetos encontrados")

        # Aplicar difuminado si se solicita
        processed_image = det.apply_blur_to_detections(image, detections, blur_all)

        # Preparar respuesta
        response_data = {
            "success": True,
            "total_detections": len(detections),
            "valid_license_plates": sum(1 for d in detections if d.is_valid_license),
            "message": "Detección completada correctamente",
            "filename": filename,
            "image_size": {"width": image.shape[1], "height": image.shape[0]},
            "detections": [],
        }

        # Agregar información de cada detección
        for i, detection in enumerate(detections):
            detection_info = {
                "id": i,
                "bbox": {
                    "x": int(detection.x),
                    "y": int(detection.y),
                    "width": int(detection.width),
                    "height": int(detection.height),
                },
                "confidence": round(detection.confidence, 3),
                "text": detection.text,
                "is_valid_license": detection.is_valid_license,
                "pattern_matched": detection.pattern_matched,
            }
            response_data["detections"].append(detection_info)

        # Incluir imagen procesada si se solicita
        if return_processed_image:
            _, buffer = cv2.imencode(".jpg", processed_image)
            image_base64 = base64.b64encode(buffer).decode("utf-8")
            response_data["processed_image_base64"] = image_base64

        logger.info(
            f"✅ Enviando respuesta: {len(detections)} detecciones, {response_data['valid_license_plates']} patentes válidas"
        )

        return create_response(response_data)

    except Exception as e:
        logger.error(f"❌ Error en detección: {e}")
        return create_response(
            {"error": f"Error interno: {str(e)}", "success": False}, 500
        )


# ============================================================================
# FUNCIONES PRINCIPALES - VIDEO ✨ NUEVO
# ============================================================================


@https_fn.on_request(
    timeout_sec=3600,  # 1 hora para videos largos
    memory=options.MemoryOption.GB_4,  # 4GB para procesamiento de video
    cors=CORS_CONFIG,
)
def detect_patents_video_api(req: https_fn.Request) -> https_fn.Response:
    """API de detección de patentes en video - CON STORAGE"""
    temp_video_path = None
    processed_video_path = None

    try:
        if req.method == "OPTIONS":
            return https_fn.Response(status=200)

        logger.info("🎬 Iniciando detección de patentes en video...")

        if req.method != "POST":
            return create_response(
                {"error": "Método no soportado. Usa POST.", "success": False}, 405
            )

        # Obtener detector de video
        det = get_video_detector()

        # Leer configuración de query parameters
        config_override = {}
        return_summary_only = True

        if req.args:
            logger.info(f"📋 Query parameters: {dict(req.args)}")

            if "frame_sampling_rate" in req.args:
                config_override["frame_sampling_rate"] = float(
                    req.args.get("frame_sampling_rate")
                )
            if "min_detection_confidence" in req.args:
                config_override["min_detection_confidence"] = float(
                    req.args.get("min_detection_confidence")
                )
            if "quality_threshold" in req.args:
                config_override["quality_threshold"] = float(
                    req.args.get("quality_threshold")
                )
            if "max_video_duration" in req.args:
                config_override["max_video_duration"] = int(
                    req.args.get("max_video_duration")
                )
            if "summary_only" in req.args:
                return_summary_only = req.args.get("summary_only", "true").lower() in (
                    "true",
                    "1",
                    "yes",
                )

        request_json = req.get_json(silent=True)

        # Procesar desde URL
        if request_json and "video_url" in request_json:
            try:
                video_url = request_json["video_url"]
                config_override.update(request_json.get("config", {}))
                return_summary_only = request_json.get("summary_only", True)

                logger.info(f"📥 Descargando video desde: {video_url}")

                response = requests.get(video_url, timeout=120, stream=True)
                if response.status_code != 200:
                    return create_response(
                        {
                            "error": f"No se pudo descargar video: HTTP {response.status_code}",
                            "success": False,
                        },
                        400,
                    )

                video_id = str(uuid.uuid4())
                temp_video_path = os.path.join(
                    tempfile.gettempdir(), f"video_{video_id}.mp4"
                )

                with open(temp_video_path, "wb") as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)

                filename = video_url.split("/")[-1] or "video_desde_url.mp4"

            except Exception as e:
                return create_response(
                    {"error": f"Error procesando JSON: {str(e)}", "success": False}, 400
                )

        # Procesar desde archivo binario
        else:
            file_content = req.data
            filename = "video_binario.mp4"

            if not file_content:
                return create_response(
                    {"error": "No se recibieron datos de video", "success": False}, 400
                )

            video_id = str(uuid.uuid4())
            temp_video_path = os.path.join(
                tempfile.gettempdir(), f"video_{video_id}.mp4"
            )

            with open(temp_video_path, "wb") as f:
                f.write(file_content)

        # Aplicar configuración personalizada
        if config_override:
            logger.info(f"⚙️ Configuración: {config_override}")
            current_config = det.config.copy()
            current_config.update(config_override)
        else:
            current_config = det.config

        logger.info(
            f"🎬 Procesando: {filename}, {os.path.getsize(temp_video_path) / (1024*1024):.2f} MB"
        )

        try:
            # Procesar video
            original_config = det.config.copy()
            det.config = current_config

            logger.info("🔍 Ejecutando detección...")
            result = det.process_video_file(temp_video_path)

            det.config = original_config

            logger.info(
                f"✅ Detección completada: {result.total_detections} detecciones"
            )

            # ============================================================
            # GENERAR Y SUBIR VIDEO PROCESADO A STORAGE
            # ============================================================

            processed_video_url = None

            try:
                logger.info("🎨 Generando video con cajas...")

                # Generar video procesado
                processed_video_id = str(uuid.uuid4())
                processed_video_path = os.path.join(
                    tempfile.gettempdir(), f"processed_{processed_video_id}.mp4"
                )

                # Exportar con detecciones dibujadas
                det.export_detection_video(
                    video_path=temp_video_path,
                    result=result,
                    output_path=processed_video_path,
                    draw_boxes=True,
                )

                file_size_mb = os.path.getsize(processed_video_path) / (1024 * 1024)
                logger.info(f"✅ Video generado: {file_size_mb:.2f} MB")

                # Subir a Firebase Storage
                logger.info("☁️ Subiendo a Storage...")
                bucket = storage.bucket()

                # Ruta en Storage
                storage_path = f"processed_videos/{processed_video_id}.mp4"
                blob = bucket.blob(storage_path)

                # Subir archivo
                blob.upload_from_filename(
                    processed_video_path, content_type="video/mp4"
                )

                # Hacer público
                is_emulator = os.name == "nt"  # Windows = emulador local

                if is_emulator:
                    # URL del emulador (no requiere hacer público)
                    bucket_name = bucket.name
                    encoded_path = storage_path.replace("/", "%2F")
                    processed_video_url = f"http://127.0.0.1:9199/v0/b/{bucket_name}/o/{encoded_path}?alt=media"
                    logger.info(f"🔧 Emulador URL: {processed_video_url}")
                else:
                    # En producción, hacer público el archivo
                    blob.make_public()
                    processed_video_url = blob.public_url
                    logger.info(f"🌐 Producción URL: {processed_video_url}")

                # Limpiar video procesado temporal
                try:
                    os.remove(processed_video_path)
                except:
                    pass

            except Exception as e:
                logger.error(f"⚠️ Error con video procesado: {e}")
                # No fallar la petición completa
                processed_video_url = None

            # Preparar respuesta
            response_data = {
                "success": True,
                "video_filename": filename,
                "processing_time": result.processing_time,
                "config_used": current_config,
                "video_info": {
                    "duration": result.duration,
                    "fps": result.fps,
                    "total_frames": result.total_frames,
                    "processed_frames": result.processed_frames,
                },
                "detection_summary": {
                    "total_detections": result.total_detections,
                    "unique_plates": result.unique_plates,
                    "frames_with_detections": len(result.frame_detections),
                    "most_frequent_plates": result.summary["most_frequent_plates"],
                    "average_confidence": result.summary["average_confidence"],
                },
                "timeline_summary": result.summary["detection_timeline"][:20],
                "message": f"Procesamiento completado. {result.total_detections} detecciones en {result.processed_frames} frames.",
            }

            # Agregar URL del video procesado si existe
            if processed_video_url:
                response_data["processed_video_url"] = processed_video_url
                response_data["message"] += " Video procesado disponible."

            # Detecciones detalladas si se solicitan
            if not return_summary_only:
                response_data["detailed_detections"] = []

                for frame_det in result.frame_detections:
                    frame_info = {
                        "timestamp": frame_det.timestamp,
                        "frame_number": frame_det.frame_number,
                        "frame_quality": frame_det.frame_quality_score,
                        "detections": [],
                    }

                    for detection in frame_det.detections:
                        detection_info = {
                            "bbox": {
                                "x": int(detection.x),
                                "y": int(detection.y),
                                "width": int(detection.width),
                                "height": int(detection.height),
                            },
                            "confidence": round(detection.confidence, 3),
                            "text": detection.text,
                            "is_valid_license": detection.is_valid_license,
                            "pattern_matched": detection.pattern_matched,
                        }
                        frame_info["detections"].append(detection_info)

                    response_data["detailed_detections"].append(frame_info)

            logger.info(
                f"✅ Respuesta lista: {len(result.unique_plates)} placas únicas"
            )

            return create_response(response_data)

        finally:
            # Limpiar video temporal original
            try:
                if temp_video_path and os.path.exists(temp_video_path):
                    os.remove(temp_video_path)
                    logger.info(f"🗑️ Temporal eliminado")
            except Exception as e:
                logger.warning(f"⚠️ No se pudo eliminar temporal: {e}")

    except Exception as e:
        logger.error(f"❌ Error: {e}")
        return create_response(
            {"error": f"Error interno: {str(e)}", "success": False}, 500
        )


@https_fn.on_request(timeout_sec=60, cors=CORS_CONFIG)
def video_info_api(req: https_fn.Request) -> https_fn.Response:
    """Obtener información de video sin procesarlo"""
    try:
        if req.method == "OPTIONS":
            return https_fn.Response(status=200)

        if req.method != "POST":
            return create_response(
                {"error": "Método no soportado. Usa POST.", "success": False}, 405
            )

        request_json = req.get_json(silent=True)

        if not request_json or "video_url" not in request_json:
            return create_response(
                {"error": "Se requiere video_url en JSON", "success": False}, 400
            )

        video_url = request_json["video_url"]
        logger.info(f"📋 Obteniendo info de video: {video_url}")

        # Descargar solo headers para obtener info básica
        response = requests.head(video_url, timeout=30)
        if response.status_code != 200:
            return create_response(
                {
                    "error": f"Video no accesible: HTTP {response.status_code}",
                    "success": False,
                },
                400,
            )

        # Obtener tamaño del archivo
        content_length = response.headers.get("content-length")
        file_size = int(content_length) if content_length else 0

        # Descargar una pequeña parte para analizar con OpenCV
        response = requests.get(
            video_url, timeout=60, headers={"Range": "bytes=0-10485760"}
        )  # Primeros 10MB

        video_id = str(uuid.uuid4())
        temp_video_path = os.path.join(tempfile.gettempdir(), f"info_{video_id}.mp4")

        try:
            with open(temp_video_path, "wb") as f:
                f.write(response.content)

            # Obtener detector y extraer info
            det = get_video_detector()
            video_info = det.extract_video_info(temp_video_path)

            response_data = {
                "success": True,
                "video_url": video_url,
                "file_size_mb": (
                    round(file_size / (1024 * 1024), 2) if file_size else "unknown"
                ),
                "duration": video_info["duration"],
                "fps": video_info["fps"],
                "total_frames": video_info["total_frames"],
                "resolution": video_info["resolution"],
                "estimated_processing_time": round(
                    video_info["duration"] * 2, 1
                ),  # Estimación 2x duración real
                "is_suitable_for_processing": video_info["duration"]
                <= 300,  # Máximo 5 minutos
                "message": "Información de video obtenida correctamente",
            }

            return create_response(response_data)

        finally:
            # Limpiar archivo temporal
            try:
                if os.path.exists(temp_video_path):
                    os.remove(temp_video_path)
            except:
                pass

    except Exception as e:
        logger.error(f"❌ Error obteniendo info de video: {e}")
        return create_response(
            {"error": f"Error interno: {str(e)}", "success": False}, 500
        )


# ============================================================================
# ENDPOINT DE INFORMACIÓN
# ============================================================================


@https_fn.on_request(timeout_sec=30, cors=CORS_CONFIG)
def info_api(req: https_fn.Request) -> https_fn.Response:
    """Información sobre todos los endpoints disponibles"""
    try:
        if req.method == "OPTIONS":
            return https_fn.Response(status=200)

        base_url = "https://us-central1-digitala-spa.cloudfunctions.net"
        local_url = "http://127.0.0.1:5001/digitala-spa/us-central1"

        endpoints_info = {
            "success": True,
            "message": "API de Detección de Patentes - Endpoints Disponibles",
            "version": "3.0 - Con Soporte para Video ✨",
            "timestamp": time.time(),
            "endpoints": {
                "ping": {
                    "url_local": f"{local_url}/ping_api",
                    "url_production": f"{base_url}/ping_api",
                    "method": "GET",
                    "description": "Verifica que el servicio esté activo y los detectores inicializados",
                },
                "detect_image": {
                    "url_local": f"{local_url}/detect_patents_api",
                    "url_production": f"{base_url}/detect_patents_api",
                    "method": "POST",
                    "description": "Detección de patentes en imágenes",
                    "timeout": "10 minutos",
                    "memory": "2GB",
                },
                "detect_video": {
                    "url_local": f"{local_url}/detect_patents_video_api",
                    "url_production": f"{base_url}/detect_patents_video_api",
                    "method": "POST",
                    "description": "Detección de patentes en videos ✨ NUEVO",
                    "timeout": "1 hora",
                    "memory": "4GB",
                    "formats": "MP4, AVI, MOV, MKV, WEBM",
                    "max_duration": "5 minutos recomendado",
                },
                "video_info": {
                    "url_local": f"{local_url}/video_info_api",
                    "url_production": f"{base_url}/video_info_api",
                    "method": "POST",
                    "description": "Información de video sin procesarlo",
                    "timeout": "1 minuto",
                },
                "info": {
                    "url_local": f"{local_url}/info_api",
                    "url_production": f"{base_url}/info_api",
                    "method": "GET",
                    "description": "Esta información",
                },
            },
            "features": {
                "image_detection": "✅ Detección en imágenes estáticas",
                "video_detection": "✨ Detección en videos (NUEVO)",
                "chilean_plates": "✅ Validación de patentes chilenas",
                "ocr_advanced": "✅ OCR avanzado con múltiples técnicas",
                "cors_support": "✅ CORS configurado para desarrollo",
                "json_responses": "✅ Respuestas estructuradas",
            },
            "usage_examples": {
                "image_from_url": {
                    "method": "POST",
                    "endpoint": "/detect_patents_api",
                    "body": {
                        "image_url": "https://example.com/image.jpg",
                        "blur_all": False,
                        "return_image": True,
                    },
                },
                "video_from_url": {
                    "method": "POST",
                    "endpoint": "/detect_patents_video_api",
                    "body": {
                        "video_url": "https://example.com/video.mp4",
                        "summary_only": True,
                        "config": {
                            "frame_sampling_rate": 1.0,
                            "min_detection_confidence": 0.6,
                        },
                    },
                },
                "video_info": {
                    "method": "POST",
                    "endpoint": "/video_info_api",
                    "body": {"video_url": "https://example.com/video.mp4"},
                },
            },
            "notes": {
                "image_formats": "JPG, PNG, JPEG, WEBP, BMP",
                "video_formats": "MP4, AVI, MOV, MKV, WEBM",
                "max_image_size": "16MB",
                "max_video_duration": "Sin límite técnico, pero recomendado 5 minutos",
                "cors": "Configurado para desarrollo local",
                "rate_limiting": "No implementado en esta versión",
            },
        }

        return create_response(endpoints_info)

    except Exception as e:
        logger.error(f"❌ Error en info: {e}")
        return create_response({"error": str(e)}, 500)
