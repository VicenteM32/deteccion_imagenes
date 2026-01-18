import cv2
import numpy as np
import onnxruntime
import pytesseract
import re
import logging
from typing import List, Tuple, Optional
from dataclasses import dataclass
from config import (
    MODEL_PATH_ONNX,
    YOLO_INPUT_SIZE,
    YOLO_CONFIDENCE_THRESHOLD,
    YOLO_NMS_THRESHOLD,
)

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class Detection:
    """Clase para representar una detección de patente"""

    x: int
    y: int
    width: int
    height: int
    confidence: float
    text: Optional[str] = None
    is_valid_license: bool = True  # Siempre True para simplicidad
    pattern_matched: Optional[str] = None


class PatentDetector:
    """
    Detector de patentes simple - cuadros verdes + OCR
    """

    def __init__(self):
        """Inicializar el detector"""
        self.session = None
        self.input_name = None
        self.output_name = None
        self.load_model()

        # Verificar Tesseract para extraer texto
        self.ocr_available = self._check_tesseract()

    def load_model(self) -> bool:
        """Cargar el modelo ONNX"""
        try:
            self.session = onnxruntime.InferenceSession(MODEL_PATH_ONNX)
            self.input_name = self.session.get_inputs()[0].name
            self.output_name = self.session.get_outputs()[0].name
            logger.info(f"✅ Modelo ONNX cargado desde {MODEL_PATH_ONNX}")
            return True
        except Exception as e:
            logger.error(f"❌ Error cargando modelo ONNX: {e}")
            return False

    def _check_tesseract(self) -> bool:
        """Verificar si Tesseract está disponible"""
        try:
            pytesseract.get_tesseract_version()
            logger.info("✅ Tesseract OCR disponible")
            return True
        except Exception as e:
            logger.warning(f"⚠️ Tesseract no disponible: {e}")
            return False

    def preprocess_image(
        self, image: np.ndarray
    ) -> Tuple[np.ndarray, float, float, int, int]:
        """
        Preprocesar imagen para YOLO
        """
        original_height, original_width = image.shape[:2]

        # Redimensionar manteniendo aspect ratio
        scale = min(YOLO_INPUT_SIZE / original_width, YOLO_INPUT_SIZE / original_height)
        new_width = int(original_width * scale)
        new_height = int(original_height * scale)

        # Crear imagen con padding
        resized_image = cv2.resize(image, (new_width, new_height))
        padded_image = np.full(
            (YOLO_INPUT_SIZE, YOLO_INPUT_SIZE, 3), 114, dtype=np.uint8
        )

        # Centrar imagen redimensionada
        y_offset = (YOLO_INPUT_SIZE - new_height) // 2
        x_offset = (YOLO_INPUT_SIZE - new_width) // 2
        padded_image[
            y_offset : y_offset + new_height, x_offset : x_offset + new_width
        ] = resized_image

        # Convertir a formato YOLO
        input_tensor = padded_image.transpose(2, 0, 1).astype(np.float32)
        input_tensor = input_tensor / 255.0
        input_tensor = np.expand_dims(input_tensor, axis=0)

        # Calcular escalas para convertir coordenadas de vuelta
        scale_x = original_width / new_width
        scale_y = original_height / new_height

        return input_tensor, scale_x, scale_y, x_offset, y_offset

    def postprocess_detections(
        self,
        outputs: np.ndarray,
        scale_x: float,
        scale_y: float,
        x_offset: int,
        y_offset: int,
    ) -> List[Detection]:
        """
        Procesar salidas del modelo YOLO
        """
        predictions = outputs[0].transpose(1, 0)  # [5, 8400] -> [8400, 5]

        boxes = []
        confidences = []

        for prediction in predictions:
            if len(prediction) < 5:
                continue

            confidence = prediction[4]
            if confidence > YOLO_CONFIDENCE_THRESHOLD:
                # YOLO formato: [center_x, center_y, width, height, confidence]
                center_x, center_y, width, height = prediction[:4]

                # Las coordenadas ya vienen en píxeles del modelo
                # Solo necesitamos ajustar por padding y escala
                center_x = (center_x - x_offset) * scale_x
                center_y = (center_y - y_offset) * scale_y
                width *= scale_x
                height *= scale_y

                # Convertir a formato x, y, width, height
                x = int(center_x - width / 2)
                y = int(center_y - height / 2)

                boxes.append([x, y, int(width), int(height)])
                confidences.append(float(confidence))

        # Aplicar Non-Maximum Suppression
        detections = []
        if boxes:
            indices = cv2.dnn.NMSBoxes(
                boxes, confidences, YOLO_CONFIDENCE_THRESHOLD, YOLO_NMS_THRESHOLD
            )

            if len(indices) > 0:
                for i in indices.flatten():
                    x, y, w, h = boxes[i]
                    detection = Detection(
                        x=max(0, x),
                        y=max(0, y),
                        width=w,
                        height=h,
                        confidence=confidences[i],
                        is_valid_license=True,  # Siempre válida
                    )
                    detections.append(detection)

        return detections

    def extract_text_from_detection(
        self, image: np.ndarray, detection: Detection
    ) -> str:
        """Extraer texto de una región detectada usando OCR - versión que funcionaba ayer"""
        if not self.ocr_available:
            return ""

        try:
            # Extraer ROI
            x, y, w, h = detection.x, detection.y, detection.width, detection.height

            # Asegurar que las coordenadas estén dentro de los límites
            x = max(0, x)
            y = max(0, y)
            w = min(w, image.shape[1] - x)
            h = min(h, image.shape[0] - y)

            if w <= 0 or h <= 0:
                return ""

            roi = image[y : y + h, x : x + w]

            # Preprocesar ROI para OCR - EXACTAMENTE como funcionaba ayer
            gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY) if len(roi.shape) == 3 else roi

            # Aplicar mejoras para OCR
            gray = cv2.resize(gray, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
            gray = cv2.GaussianBlur(gray, (1, 1), 0)
            gray = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]

            # Extraer texto - configuración que funcionaba ayer
            config = "--psm 8 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
            text = pytesseract.image_to_string(gray, lang="eng", config=config)
            text = text.strip().replace("\n", " ").replace("\r", " ")

            # Limpiar texto - exactamente como ayer
            text = re.sub(r"[^A-Z0-9\s\*★]", "", text.upper())
            text = " ".join(text.split())  # Normalizar espacios

            return text

        except Exception as e:
            logger.warning(f"Error en OCR: {e}")
            return ""

    def detect_and_extract(self, image: np.ndarray) -> List[Detection]:
        """
        Detectar patentes y extraer texto
        """
        if self.session is None:
            logger.error("Modelo no cargado")
            return []

        try:
            # Preprocesar imagen
            input_tensor, scale_x, scale_y, x_offset, y_offset = self.preprocess_image(
                image
            )

            # Ejecutar inferencia
            outputs = self.session.run(
                [self.output_name], {self.input_name: input_tensor}
            )

            # Procesar detecciones
            detections = self.postprocess_detections(
                outputs[0], scale_x, scale_y, x_offset, y_offset
            )

            # Extraer texto de cada detección
            for detection in detections:
                text = self.extract_text_from_detection(image, detection)
                detection.text = text

            logger.info(f"Detectadas {len(detections)} patentes")

            return detections

        except Exception as e:
            logger.error(f"Error en detección: {e}")
            return []

    def draw_detections(
        self, image: np.ndarray, detections: List[Detection]
    ) -> np.ndarray:
        """
        Dibujar cuadros verdes alrededor de las detecciones
        """
        result_image = image.copy()

        for detection in detections:
            x, y, w, h = detection.x, detection.y, detection.width, detection.height

            # Asegurar coordenadas válidas
            x = max(0, x)
            y = max(0, y)
            w = min(w, image.shape[1] - x)
            h = min(h, image.shape[0] - y)

            if w > 0 and h > 0:
                # Dibujar rectángulo verde
                cv2.rectangle(result_image, (x, y), (x + w, y + h), (0, 255, 0), 3)

                # Agregar etiqueta con texto y confianza
                if detection.text:
                    label = f"{detection.text} ({detection.confidence:.2f})"
                else:
                    label = f"Patente {detection.confidence:.2f}"

                label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)[0]

                # Fondo para el texto
                cv2.rectangle(
                    result_image,
                    (x, y - label_size[1] - 10),
                    (x + label_size[0], y),
                    (0, 255, 0),
                    -1,
                )

                # Texto blanco
                cv2.putText(
                    result_image,
                    label,
                    (x, y - 5),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 255),
                    2,
                )

        return result_image

    def apply_blur_to_detections(
        self, image: np.ndarray, detections: List[Detection], blur_all: bool = False
    ) -> np.ndarray:
        """
        NO aplica difuminado - solo dibuja cuadros verdes
        """
        return self.draw_detections(image, detections)
