# video_patent_detector.py - VERSIÓN CON ROTACIÓN
import cv2
import numpy as np
import logging
import json
import os
import time
import subprocess
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, asdict
from patent_detector import PatentDetector, Detection
import tempfile

# Configurar logging
logger = logging.getLogger(__name__)


@dataclass
class VideoDetection:
    """Detección en un frame específico del video"""

    timestamp: float  # Tiempo en segundos
    frame_number: int
    detections: List[Detection]
    frame_quality_score: float = 0.0  # 0-1, calidad del frame para OCR


@dataclass
class VideoProcessingResult:
    """Resultado completo del procesamiento de video"""

    video_filename: str
    duration: float
    fps: float
    total_frames: int
    processed_frames: int
    total_detections: int
    unique_plates: List[str]
    processing_time: float
    frame_detections: List[VideoDetection]
    summary: Dict


class VideoPatentDetector:
    """
    Detector de patentes para videos - Con soporte para rotación automática
    """

    def __init__(self, debug_mode: bool = False):
        """Inicializar el detector de video"""
        self.patent_detector = PatentDetector()
        self.temp_dir = tempfile.gettempdir()
        self.debug_mode = debug_mode

        # Configuración por defecto
        self.config = {
            "frame_sampling_rate": 0.5,  # Procesar cada 0.5 segundos
            "min_detection_confidence": 0.6,  # Confianza mínima
            "quality_threshold": 30.0,  # Umbral de calidad de frame (varianza)
            "max_video_duration": 300,  # 5 minutos máximo
            "consolidation_window": 1.0,  # Ventana para consolidar detecciones similares
            "auto_rotate": True,  # ← NUEVO: Habilitar rotación automática
        }

        # Validar dependencias
        self.ffprobe_available = self._validate_dependencies()

        logger.info("✅ VideoPatentDetector inicializado")
        if self.ffprobe_available:
            logger.info("✅ FFprobe disponible - Rotación automática habilitada")
        else:
            logger.warning(
                "⚠️ FFprobe no disponible - Rotación automática deshabilitada"
            )

    # ==================== NUEVOS MÉTODOS - FASE 1 ====================

    def _validate_dependencies(self) -> bool:
        """
        Verificar que FFprobe está disponible para detectar rotación

        Returns:
            bool: True si FFprobe está disponible
        """
        try:
            result = subprocess.run(
                ["ffprobe", "-version"], capture_output=True, timeout=5, text=True
            )

            if result.returncode == 0:
                logger.info("✅ FFprobe encontrado y funcional")
                return True
            else:
                logger.warning("⚠️ FFprobe encontrado pero no funcional")
                return False

        except FileNotFoundError:
            logger.warning("⚠️ FFprobe no encontrado en PATH")
            logger.warning("   Instala FFmpeg para habilitar detección de rotación")
            logger.warning("   Windows: winget install Gyan.FFmpeg")
            logger.warning("   Linux: sudo apt-get install ffmpeg")
            logger.warning("   macOS: brew install ffmpeg")
            return False

        except subprocess.TimeoutExpired:
            logger.warning("⚠️ FFprobe timeout")
            return False

        except Exception as e:
            logger.warning(f"⚠️ Error validando FFprobe: {e}")
            return False

    def _get_video_rotation(self, video_path: str) -> int:
        """
        Obtener rotación del video desde metadata usando FFprobe

        Args:
            video_path: Ruta al archivo de video

        Returns:
            int: Ángulo de rotación (0, 90, 180, 270)
        """
        if not self.ffprobe_available:
            logger.debug("FFprobe no disponible, asumiendo rotación 0°")
            return 0

        try:
            cmd = [
                "ffprobe",
                "-v",
                "quiet",
                "-print_format",
                "json",
                "-show_streams",
                video_path,
            ]

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)

            if result.returncode == 0:
                data = json.loads(result.stdout)

                for stream in data.get("streams", []):
                    if stream.get("codec_type") == "video":
                        # Método 1: Buscar en tags
                        tags = stream.get("tags", {})
                        if "rotate" in tags:
                            rotation = int(tags["rotate"])
                            rotation = abs(rotation) % 360
                            logger.info(f"🔄 Rotación detectada (tags): {rotation}°")
                            return rotation

                        # Método 2: Buscar en side_data (videos de iPhone/móviles)
                        for side_data in stream.get("side_data_list", []):
                            if side_data.get("side_data_type") == "Display Matrix":
                                if "rotation" in side_data:
                                    rotation = int(float(side_data["rotation"]))
                                    # Convertir rotaciones negativas a positivas
                                    if rotation == -90:
                                        rotation = 90
                                    elif rotation == -180:
                                        rotation = 180
                                    elif rotation == -270:
                                        rotation = 270
                                    else:
                                        rotation = abs(rotation) % 360

                                    logger.info(
                                        f"🔄 Rotación detectada (display matrix): {rotation}°"
                                    )
                                    return rotation

            logger.debug("No se encontró metadata de rotación - asumiendo 0°")
            return 0

        except subprocess.TimeoutExpired:
            logger.warning("⚠️ Timeout ejecutando FFprobe")
            return 0

        except json.JSONDecodeError:
            logger.warning("⚠️ Error parseando salida de FFprobe")
            return 0

        except Exception as e:
            logger.warning(f"⚠️ Error obteniendo rotación: {e}")
            return 0

    def _rotate_frame(self, frame: np.ndarray, angle: int) -> np.ndarray:
        """
        Rotar frame por el ángulo especificado

        Args:
            frame: Frame a rotar (numpy array)
            angle: Ángulo de rotación (0, 90, 180, 270)

        Returns:
            Frame rotado
        """
        if angle == 0:
            return frame
        elif angle == 90:
            return cv2.rotate(frame, cv2.ROTATE_90_CLOCKWISE)
        elif angle == 180:
            return cv2.rotate(frame, cv2.ROTATE_180)
        elif angle == 270:
            return cv2.rotate(frame, cv2.ROTATE_90_COUNTERCLOCKWISE)
        else:
            logger.warning(f"⚠️ Ángulo de rotación no soportado: {angle}°, ignorando")
            return frame

    # ==================== MÉTODOS MODIFICADOS ====================

    def calculate_frame_quality(self, frame: np.ndarray) -> float:
        """
        Calcular calidad del frame basado en nitidez (varianza del Laplaciano)
        Retorna valor 0-1, donde 1 es mejor calidad
        """
        try:
            gray = (
                cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                if len(frame.shape) == 3
                else frame
            )
            laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()

            # Normalizar entre 0-1 (30 es un umbral empírico para buena calidad)
            quality = min(laplacian_var / 100.0, 1.0)
            return quality

        except Exception as e:
            logger.warning(f"Error calculando calidad del frame: {e}")
            return 0.5

    def extract_video_info(self, video_path: str) -> Dict:
        """
        Extraer información básica del video INCLUYENDO rotación

        Args:
            video_path: Ruta al video

        Returns:
            Dict con info del video incluyendo rotación
        """
        try:
            cap = cv2.VideoCapture(video_path)

            if not cap.isOpened():
                raise ValueError(f"No se pudo abrir el video: {video_path}")

            # Info básica de OpenCV
            fps = cap.get(cv2.CAP_PROP_FPS)
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            duration = frame_count / fps if fps > 0 else 0
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

            cap.release()

            # ← NUEVO: Detectar rotación
            rotation = self._get_video_rotation(video_path)

            # ← NUEVO: Ajustar dimensiones según rotación
            # Si el video está rotado 90° o 270°, las dimensiones reales están invertidas
            display_width = width
            display_height = height
            if rotation in [90, 270]:
                display_width, display_height = height, width
                logger.info(
                    f"📐 Dimensiones ajustadas por rotación: {display_width}x{display_height}"
                )

            info = {
                "fps": fps,
                "total_frames": frame_count,
                "duration": duration,
                "resolution": {
                    "width": width,  # Dimensiones originales en archivo
                    "height": height,
                },
                "display_resolution": {  # ← NUEVO: Dimensiones después de rotar
                    "width": display_width,
                    "height": display_height,
                },
                "rotation": rotation,  # ← NUEVO
                "needs_rotation": rotation != 0,  # ← NUEVO
                "file_size": os.path.getsize(video_path),
            }

            logger.info(
                f"📹 Video info: {duration:.1f}s, {fps:.1f}fps, {frame_count} frames"
            )
            logger.info(f"📐 Resolución archivo: {width}x{height}")
            if rotation != 0:
                logger.info(
                    f"🔄 Rotación: {rotation}° → Display: {display_width}x{display_height}"
                )

            return info

        except Exception as e:
            logger.error(f"Error extrayendo info del video: {e}")
            raise

    def should_process_frame(
        self, frame_number: int, fps: float, last_processed_time: float
    ) -> bool:
        """Determinar si se debe procesar este frame basado en el rate de sampling"""
        current_time = frame_number / fps
        time_since_last = current_time - last_processed_time
        return time_since_last >= self.config["frame_sampling_rate"]

    def process_video_file(
        self, video_path: str, output_dir: Optional[str] = None
    ) -> VideoProcessingResult:
        """
        Procesar video completo y extraer detecciones
        """
        start_time = time.time()

        try:
            # Validar archivo
            if not os.path.exists(video_path):
                raise FileNotFoundError(f"Video no encontrado: {video_path}")

            # Extraer info del video (ahora incluye rotación)
            video_info = self.extract_video_info(video_path)

            # Validar duración
            if video_info["duration"] > self.config["max_video_duration"]:
                logger.warning(
                    f"⚠️ Video muy largo ({video_info['duration']:.1f}s), "
                    f"procesando solo primeros {self.config['max_video_duration']}s"
                )

            # Procesar frames (ahora con rotación)
            frame_detections = self._process_video_frames(video_path, video_info)

            # Consolidar resultados
            result = self._consolidate_results(
                video_path, video_info, frame_detections, start_time
            )

            # Guardar resultados si se especifica directorio
            if output_dir:
                self._save_results(result, output_dir)

            logger.info(f"✅ Procesamiento completado en {result.processing_time:.2f}s")
            return result

        except Exception as e:
            logger.error(f"❌ Error procesando video: {e}")
            raise

    def _process_video_frames(
        self, video_path: str, video_info: Dict
    ) -> List[VideoDetection]:
        """
        Procesar frames del video y extraer detecciones
        MODIFICADO: Ahora aplica rotación si es necesario
        """
        cap = cv2.VideoCapture(video_path)
        frame_detections = []

        frame_number = 0
        last_processed_time = -1
        fps = video_info["fps"]
        max_frames = min(
            video_info["total_frames"], int(self.config["max_video_duration"] * fps)
        )

        # ← NUEVO: Obtener rotación
        rotation = video_info.get("rotation", 0)
        should_rotate = rotation != 0 and self.config["auto_rotate"]

        if should_rotate:
            logger.info(f"🔄 Aplicando rotación de {rotation}° a los frames")

        logger.info(f"🎬 Iniciando procesamiento de {max_frames} frames...")

        try:
            while cap.isOpened() and frame_number < max_frames:
                ret, frame = cap.read()
                if not ret:
                    break

                current_time = frame_number / fps

                # Determinar si procesar este frame
                if self.should_process_frame(frame_number, fps, last_processed_time):

                    # ← NUEVO: Aplicar rotación si es necesario
                    if should_rotate:
                        frame = self._rotate_frame(frame, rotation)
                        if frame_number % 100 == 0:  # Log cada 100 frames
                            logger.debug(f"🔄 Frame {frame_number} rotado {rotation}°")

                    logger.debug(
                        f"🔍 Procesando frame {frame_number} (t={current_time:.2f}s)"
                    )

                    # Calcular calidad del frame
                    quality_score = self.calculate_frame_quality(frame)

                    # Solo procesar frames de calidad suficiente
                    if quality_score >= (self.config["quality_threshold"] / 100.0):

                        # Aplicar detección usando el detector existente
                        detections = self.patent_detector.detect_and_extract(frame)

                        # Filtrar por confianza
                        filtered_detections = [
                            d
                            for d in detections
                            if d.confidence >= self.config["min_detection_confidence"]
                        ]

                        if filtered_detections:
                            logger.info(
                                f"📍 Frame {frame_number}: {len(filtered_detections)} "
                                f"detecciones (calidad: {quality_score:.2f})"
                            )

                            video_detection = VideoDetection(
                                timestamp=current_time,
                                frame_number=frame_number,
                                detections=filtered_detections,
                                frame_quality_score=quality_score,
                            )
                            frame_detections.append(video_detection)

                        last_processed_time = current_time
                    else:
                        logger.debug(
                            f"⚠️ Frame {frame_number} descartado por baja calidad "
                            f"({quality_score:.2f})"
                        )

                frame_number += 1

                # Log progreso cada 100 frames
                if frame_number % 100 == 0:
                    progress = (frame_number / max_frames) * 100
                    logger.info(
                        f"📊 Progreso: {progress:.1f}% ({frame_number}/{max_frames} frames)"
                    )

        finally:
            cap.release()

        logger.info(
            f"✅ Procesamiento de frames completado: "
            f"{len(frame_detections)} detecciones encontradas"
        )
        return frame_detections

    def _consolidate_results(
        self,
        video_path: str,
        video_info: Dict,
        frame_detections: List[VideoDetection],
        start_time: float,
    ) -> VideoProcessingResult:
        """Consolidar todos los resultados en un objeto final"""

        # Extraer todas las detecciones
        all_detections = []
        for frame_det in frame_detections:
            all_detections.extend(frame_det.detections)

        # Encontrar placas únicas
        unique_plates = list(
            set(
                [
                    d.text
                    for d in all_detections
                    if d.text and d.text.strip() and d.is_valid_license
                ]
            )
        )

        # Crear resumen
        summary = {
            "frames_with_detections": len(frame_detections),
            "total_detections": len(all_detections),
            "valid_plates": len(unique_plates),
            "average_confidence": (
                np.mean([d.confidence for d in all_detections]) if all_detections else 0
            ),
            "detection_timeline": self._create_timeline_summary(frame_detections),
            "most_frequent_plates": self._get_most_frequent_plates(all_detections),
        }

        processing_time = time.time() - start_time

        result = VideoProcessingResult(
            video_filename=os.path.basename(video_path),
            duration=video_info["duration"],
            fps=video_info["fps"],
            total_frames=video_info["total_frames"],
            processed_frames=len(frame_detections),
            total_detections=len(all_detections),
            unique_plates=unique_plates,
            processing_time=processing_time,
            frame_detections=frame_detections,
            summary=summary,
        )

        return result

    def _create_timeline_summary(
        self, frame_detections: List[VideoDetection]
    ) -> List[Dict]:
        """
        Crear resumen temporal de las detecciones
        MEJORADO: Agrupa por tiempo y muestra TODAS las patentes detectadas
        """
        timeline = []

        # Diccionario para agrupar detecciones por segundo
        detections_by_second = {}

        for frame_det in frame_detections:
            # Filtrar solo detecciones que tienen texto
            detections_with_text = [
                d for d in frame_det.detections if d.text and d.text.strip()
            ]

            if detections_with_text:
                # Redondear timestamp al segundo más cercano para agrupar
                second_key = round(frame_det.timestamp, 1)

                if second_key not in detections_by_second:
                    detections_by_second[second_key] = {
                        "timestamp": frame_det.timestamp,
                        "second_key": second_key,
                        "frames": [],
                        "all_plates": [],
                        "all_confidences": [],
                        "min_frame": frame_det.frame_number,
                        "max_frame": frame_det.frame_number,
                    }

                # Actualizar información agrupada
                detections_by_second[second_key]["frames"].append(
                    frame_det.frame_number
                )
                detections_by_second[second_key]["min_frame"] = min(
                    detections_by_second[second_key]["min_frame"],
                    frame_det.frame_number,
                )
                detections_by_second[second_key]["max_frame"] = max(
                    detections_by_second[second_key]["max_frame"],
                    frame_det.frame_number,
                )

                # Agregar todas las patentes detectadas
                for det in detections_with_text:
                    plate_text = det.text.strip()
                    detections_by_second[second_key]["all_plates"].append(plate_text)
                    detections_by_second[second_key]["all_confidences"].append(
                        det.confidence
                    )

        # Convertir a lista de timeline
        for second_key in sorted(detections_by_second.keys()):
            data = detections_by_second[second_key]

            # Obtener patentes únicas en este segundo
            unique_plates_in_second = list(set(data["all_plates"]))

            # Calcular confianza promedio
            avg_confidence = (
                np.mean(data["all_confidences"]) if data["all_confidences"] else 0
            )
            max_confidence = (
                max(data["all_confidences"]) if data["all_confidences"] else 0
            )

            timeline_entry = {
                "timestamp": data["second_key"],
                "frame_number": data["min_frame"],  # Frame inicial del grupo
                "frame_range": (
                    f"{data['min_frame']}-{data['max_frame']}"
                    if data["min_frame"] != data["max_frame"]
                    else str(data["min_frame"])
                ),
                "detection_count": len(
                    unique_plates_in_second
                ),  # Número de patentes únicas
                "total_detections": len(data["all_plates"]),  # Total de detecciones
                "plates_detected": unique_plates_in_second,  # Lista de patentes únicas
                "avg_confidence": avg_confidence,
                "max_confidence": max_confidence,
            }

            timeline.append(timeline_entry)

        # Limitar a los primeros 50 entries para no sobrecargar la UI
        return timeline[:50]

    def _get_most_frequent_plates(
        self, detections: List[Detection], top_n: int = 5
    ) -> List[Dict]:
        """Obtener las placas más frecuentemente detectadas"""
        plate_counts = {}

        for detection in detections:
            if detection.text and detection.is_valid_license:
                plate = detection.text.strip()
                if plate not in plate_counts:
                    plate_counts[plate] = {
                        "count": 0,
                        "avg_confidence": 0,
                        "confidences": [],
                    }

                plate_counts[plate]["count"] += 1
                plate_counts[plate]["confidences"].append(detection.confidence)
                plate_counts[plate]["avg_confidence"] = np.mean(
                    plate_counts[plate]["confidences"]
                )

        # Ordenar por frecuencia y confianza
        sorted_plates = sorted(
            plate_counts.items(),
            key=lambda x: (x[1]["count"], x[1]["avg_confidence"]),
            reverse=True,
        )

        return [
            {
                "plate": plate,
                "count": data["count"],
                "avg_confidence": data["avg_confidence"],
            }
            for plate, data in sorted_plates[:top_n]
        ]

    def _save_results(self, result: VideoProcessingResult, output_dir: str):
        """Guardar resultados en archivos JSON"""
        os.makedirs(output_dir, exist_ok=True)

        # Convertir result a dict manualmente
        result_dict = {
            "video_filename": result.video_filename,
            "duration": result.duration,
            "fps": result.fps,
            "total_frames": result.total_frames,
            "processed_frames": result.processed_frames,
            "total_detections": result.total_detections,
            "unique_plates": result.unique_plates,
            "processing_time": result.processing_time,
            "frame_detections": [],
            "summary": result.summary,
        }

        # Convertir frame_detections manualmente
        for frame_det in result.frame_detections:
            frame_dict = {
                "timestamp": frame_det.timestamp,
                "frame_number": frame_det.frame_number,
                "frame_quality_score": frame_det.frame_quality_score,
                "detections": [],
            }

            # Convertir cada Detection a dict
            for detection in frame_det.detections:
                det_dict = {
                    "x": detection.x,
                    "y": detection.y,
                    "width": detection.width,
                    "height": detection.height,
                    "confidence": detection.confidence,
                    "text": detection.text,
                    "is_valid_license": detection.is_valid_license,
                    "pattern_matched": detection.pattern_matched,
                    "char_detections": detection.char_detections,
                }
                frame_dict["detections"].append(det_dict)

            result_dict["frame_detections"].append(frame_dict)

        # Guardar resultado completo
        output_file = os.path.join(
            output_dir, f"{result.video_filename}_detections.json"
        )
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(result_dict, f, indent=2, ensure_ascii=False)

        # Guardar solo resumen
        summary_file = os.path.join(output_dir, f"{result.video_filename}_summary.json")
        with open(summary_file, "w", encoding="utf-8") as f:
            json.dump(result.summary, f, indent=2, ensure_ascii=False)

        logger.info(f"💾 Resultados guardados en: {output_dir}")

    def get_detection_at_time(
        self, result: VideoProcessingResult, timestamp: float, tolerance: float = 0.5
    ) -> Optional[VideoDetection]:
        """Obtener detección más cercana a un timestamp específico"""
        closest_detection = None
        min_diff = float("inf")

        for frame_det in result.frame_detections:
            time_diff = abs(frame_det.timestamp - timestamp)
            if time_diff <= tolerance and time_diff < min_diff:
                min_diff = time_diff
                closest_detection = frame_det

        return closest_detection

    def export_detection_video(
        self,
        video_path: str,
        result: VideoProcessingResult,
        output_path: str,
        draw_boxes: bool = True,
    ):
        """
        Exportar video con las detecciones marcadas
        """
        try:
            cap = cv2.VideoCapture(video_path)

            # Configurar writer
            fps = result.fps
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            fourcc = cv2.VideoWriter_fourcc(*"mp4v")
            out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

            frame_number = 0
            detection_map = {fd.frame_number: fd for fd in result.frame_detections}

            logger.info(f"🎥 Exportando video con detecciones a: {output_path}")

            while cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    break

                # Si hay detecciones en este frame, dibujarlas
                if frame_number in detection_map and draw_boxes:
                    frame_detection = detection_map[frame_number]
                    frame = self.patent_detector.draw_detections(
                        frame, frame_detection.detections
                    )

                out.write(frame)
                frame_number += 1

            cap.release()
            out.release()

            logger.info(f"✅ Video exportado exitosamente")

        except Exception as e:
            logger.error(f"❌ Error exportando video: {e}")
            raise


def main():
    """Función principal para testing local"""
    import sys

    if len(sys.argv) != 2:
        print("Uso: python video_patent_detector.py <path_to_video>")
        sys.exit(1)

    video_path = sys.argv[1]

    # Configurar logging
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
    )

    try:
        # Crear detector
        detector = VideoPatentDetector()

        # Procesar video
        print(f"🎬 Procesando video: {video_path}")
        result = detector.process_video_file(video_path, output_dir="resultado")

        # Mostrar resumen
        print(f"\n📊 RESUMEN:")
        print(f"Duración: {result.duration:.1f}s")
        print(f"Frames procesados: {result.processed_frames}/{result.total_frames}")
        print(f"Detecciones totales: {result.total_detections}")
        print(f"Placas únicas: {len(result.unique_plates)}")
        print(f"Tiempo de procesamiento: {result.processing_time:.2f}s")

        if result.unique_plates:
            print(f"\n🎯 Placas detectadas:")
            for plate in result.unique_plates:
                print(f"  - {plate}")

        print(f"\n💾 Resultados guardados en directorio 'resultado'")

    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
