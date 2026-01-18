# Archivo: patent_detector.py
# VERSIÓN BASADA EN EL NOTEBOOK ORIGINAL QUE FUNCIONA

import cv2
import numpy as np
import onnxruntime
import re
import logging
from typing import List, Tuple, Optional
from dataclasses import dataclass, field

# Importa las configuraciones desde tu archivo config.py
from config import (
    DETECTOR_MODEL_PATH,
    OCR_MODEL_PATH,
    YOLO_INPUT_SIZE,
    YOLO_CONFIDENCE_THRESHOLD,
    YOLO_NMS_THRESHOLD,
    OCR_CONFIDENCE_THRESHOLD,
)

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class Detection:
    x: int
    y: int
    width: int
    height: int
    confidence: float
    text: Optional[str] = None
    is_valid_license: bool = True
    pattern_matched: Optional[str] = None
    char_detections: List[dict] = field(default_factory=list)


CLASS_NAMES_OCR = [
    "0",
    "1",
    "2",
    "3",
    "4",
    "5",
    "6",
    "7",
    "8",
    "9",
    "A",
    "B",
    "C",
    "D",
    "E",
    "F",
    "G",
    "H",
    "I",
    "J",
    "K",
    "L",
    "M",
    "N",
    "O",
    "P",
    "Q",
    "R",
    "S",
    "T",
    "U",
    "V",
    "W",
    "X",
    "Y",
    "Z",
]


def is_valid_chilean_plate(text: str) -> bool:
    """Valida si el texto corresponde a una patente chilena válida."""
    clean_text = re.sub(r"[^A-Z0-9]", "", text or "").upper()
    if not clean_text or len(clean_text) not in [5, 6]:
        return False

    patterns = [
        r"^[A-Z]{2}\d{4}$",  # Patrón tradicional: BB1234
        r"^[A-Z]{4}\d{2}$",  # Patrón nuevo: BBBB12
        r"^[BCDFGHJKLMNPQRSTVWXYZ]{4}\d{2}$",  # Sin vocales
        r"^[A-Z]{1}\d{4}$",  # Motos: B1234
    ]
    return any(re.match(pattern, clean_text) for pattern in patterns)


def format_chilean_plate(characters: str) -> str:
    """Formatea los caracteres según patrones de patentes chilenas."""
    clean_chars = re.sub(r"[^A-Z0-9]", "", characters).upper()

    # Si tiene más de 6 caracteres, buscar secuencia válida
    if len(clean_chars) > 6:
        # Buscar patrones válidos de 6 caracteres
        for i in range(len(clean_chars) - 5):
            candidate = clean_chars[i : i + 6]
            if is_valid_chilean_plate(candidate):
                return candidate

        # Buscar patrones válidos de 5 caracteres (motos)
        for i in range(len(clean_chars) - 4):
            candidate = clean_chars[i : i + 5]
            if is_valid_chilean_plate(candidate):
                return candidate

    return clean_chars


class PatentDetector:
    def __init__(self):
        self.detector_session = None
        self.ocr_session = None
        self.load_models()

    def load_models(self):
        """Carga los modelos ONNX de detección y OCR."""
        try:
            self.detector_session = onnxruntime.InferenceSession(
                DETECTOR_MODEL_PATH, providers=["CPUExecutionProvider"]
            )
            self.detector_input_name = self.detector_session.get_inputs()[0].name
            logger.info(f"Modelo DETECTOR cargado: {DETECTOR_MODEL_PATH}")

            self.ocr_session = onnxruntime.InferenceSession(
                OCR_MODEL_PATH, providers=["CPUExecutionProvider"]
            )
            self.ocr_input_name = self.ocr_session.get_inputs()[0].name
            logger.info(f"Modelo OCR cargado: {OCR_MODEL_PATH}")

        except Exception as e:
            logger.error(f"Error cargando modelos ONNX: {e}", exc_info=True)
            raise

    def preprocess_for_yolo(
        self, image: np.ndarray, target_size: int = 640
    ) -> Tuple[np.ndarray, float, int, int]:
        """Preprocesa una imagen para un modelo YOLOv8 - IDÉNTICO AL NOTEBOOK."""
        h, w, _ = image.shape
        scale = target_size / max(h, w)
        resized_h, resized_w = int(h * scale), int(w * scale)

        resized_image = cv2.resize(image, (resized_w, resized_h))

        padded_image = np.full((target_size, target_size, 3), 114, dtype=np.uint8)
        top = (target_size - resized_h) // 2
        left = (target_size - resized_w) // 2
        padded_image[top : top + resized_h, left : left + resized_w] = resized_image

        img_data = np.array(padded_image, dtype=np.float32) / 255.0
        img_data = np.transpose(img_data, (2, 0, 1))
        img_data = np.expand_dims(img_data, axis=0)

        return img_data, scale, left, top

    def non_max_suppression(
        self,
        boxes: list,
        scores: list,
        score_threshold: float = 0.5,
        iou_threshold: float = 0.5,
    ) -> list:
        """Aplica Non-Maximum Suppression - IDÉNTICO AL NOTEBOOK."""
        indices = cv2.dnn.NMSBoxes(boxes, scores, score_threshold, iou_threshold)
        return indices.flatten() if len(indices) > 0 else []

    def postprocess_detector_output(
        self,
        output: np.ndarray,
        original_shape: tuple,
        scale: float,
        pad_left: int,
        pad_top: int,
        conf_threshold: float = 0.5,
    ) -> List[Detection]:
        """Procesa la salida del modelo detector - BASADO EN NOTEBOOK."""
        preds = np.squeeze(output[0]).T
        boxes = []
        scores = []

        for pred in preds:
            box_score = pred[4]
            if box_score > conf_threshold:
                x_center, y_center, w, h = pred[:4]
                x1 = int((x_center - w / 2 - pad_left) / scale)
                y1 = int((y_center - h / 2 - pad_top) / scale)
                x2 = int((x_center + w / 2 - pad_left) / scale)
                y2 = int((y_center + h / 2 - pad_top) / scale)
                boxes.append([x1, y1, x2 - x1, y2 - y1])
                scores.append(float(box_score))

        boxes_for_nms = [[box[0], box[1], box[2], box[3]] for box in boxes]

        if not boxes_for_nms:
            return []

        indices = self.non_max_suppression(
            boxes_for_nms, scores, score_threshold=conf_threshold, iou_threshold=0.5
        )

        final_detections = []
        for i in indices:
            x, y, w, h = boxes[i]
            # Asegurar límites como en el notebook
            x1, y1 = max(0, x), max(0, y)
            x2, y2 = min(original_shape[1], x + w), min(original_shape[0], y + h)

            final_detections.append(
                Detection(
                    x=x1, y=y1, width=x2 - x1, height=y2 - y1, confidence=scores[i]
                )
            )

        return final_detections

    def postprocess_ocr_output(
        self,
        output: np.ndarray,
        original_shape: tuple,
        scale: float,
        pad_left: int,
        pad_top: int,
        conf_threshold: float = 0.3,
    ) -> List[dict]:
        """Procesa la salida del modelo OCR - IDÉNTICO AL NOTEBOOK."""
        preds = np.squeeze(output[0]).T
        boxes, scores, class_ids = [], [], []

        for pred in preds:
            class_scores = pred[4:]
            max_score = np.max(class_scores)
            if max_score > conf_threshold:
                class_id = np.argmax(class_scores)
                x_center, y_center, w, h = pred[:4]
                x1 = int((x_center - w / 2 - pad_left) / scale)
                y1 = int((y_center - h / 2 - pad_top) / scale)
                x2 = int((x_center + w / 2 - pad_left) / scale)
                y2 = int((y_center + h / 2 - pad_top) / scale)

                boxes.append([x1, y1, x2 - x1, y2 - y1])
                scores.append(float(max_score))
                class_ids.append(int(class_id))

        boxes_for_nms = [[box[0], box[1], box[2], box[3]] for box in boxes]
        if not boxes_for_nms:
            return []

        indices = self.non_max_suppression(
            boxes_for_nms, scores, score_threshold=conf_threshold, iou_threshold=0.3
        )

        detections = []
        for i in indices:
            x, y, w, h = boxes[i]
            detections.append(
                {
                    "bbox": [x, y, x + w, y + h],
                    "class_id": class_ids[i],
                    "confidence": scores[i],
                    "character": CLASS_NAMES_OCR[class_ids[i]],
                }
            )

        return detections

    def sort_characters_left_to_right(self, detections: List[dict]) -> List[dict]:
        """Ordena las detecciones de izquierda a derecha - IDÉNTICO AL NOTEBOOK."""
        return sorted(detections, key=lambda x: x["bbox"][0])

    def extract_text_from_detection(
        self, roi: np.ndarray
    ) -> Tuple[Optional[str], List[dict]]:
        """Extrae texto de una región de interés - BASADO EN NOTEBOOK."""
        if not self.ocr_session or roi.size == 0:
            return None, []

        try:
            # USAR IMAGEN ORIGINAL COMO EN EL NOTEBOOK
            preprocessed_plate, scale_ocr, pad_left_ocr, pad_top_ocr = (
                self.preprocess_for_yolo(roi)
            )

            outputs = self.ocr_session.run(
                None, {self.ocr_input_name: preprocessed_plate}
            )

            detections = self.postprocess_ocr_output(
                outputs,
                roi.shape,
                scale_ocr,
                pad_left_ocr,
                pad_top_ocr,
                conf_threshold=0.32,
            )

            if detections:
                sorted_detections = self.sort_characters_left_to_right(detections)
                characters = "".join([d["character"] for d in sorted_detections])
                formatted_plate = format_chilean_plate(characters)

                logger.info(f"Caracteres detectados: {characters}")
                logger.info(f"Placa formateada: {formatted_plate}")

                return formatted_plate, sorted_detections
            else:
                return None, []

        except Exception as e:
            logger.error(f"Error durante la inferencia OCR: {e}", exc_info=True)
            return None, []

    def detect_and_extract(self, image: np.ndarray) -> List[Detection]:
        """Pipeline principal - BASADO EN NOTEBOOK."""
        if not self.detector_session:
            return []

        try:
            logger.info("1. Detectando placa con el modelo detector...")
            preprocessed_img, scale, pad_left, pad_top = self.preprocess_for_yolo(image)

            outputs = self.detector_session.run(
                None, {self.detector_input_name: preprocessed_img}
            )

            detections = self.postprocess_detector_output(
                outputs, image.shape, scale, pad_left, pad_top, conf_threshold=0.5
            )

            logger.info(f"Encontradas {len(detections)} patentes candidatas.")

            for i, detection in enumerate(detections):
                logger.info(f"--- Procesando Placa Candidata #{i+1} ---")

                x1, y1 = detection.x, detection.y
                x2, y2 = x1 + detection.width, y1 + detection.height

                # Asegurar límites como en el notebook
                x1, y1 = max(0, x1), max(0, y1)
                x2, y2 = min(image.shape[1], x2), min(image.shape[0], y2)

                # Recortar como en el notebook
                plate_roi = image[y1:y2, x1:x2]

                if plate_roi.size == 0:
                    logger.warning("El recorte de la placa está vacío. Saltando.")
                    continue

                logger.info("2. Aplicando OCR en la placa recortada...")

                text, char_detections = self.extract_text_from_detection(plate_roi)

                if text:
                    detection.text = text
                    detection.char_detections = char_detections
                    detection.is_valid_license = is_valid_chilean_plate(text)
                    detection.pattern_matched = "ONNX_OCR_MODEL_V4"
                    logger.info(f"Texto extraído: '{text}'")
                else:
                    logger.warning(f"No se pudo extraer texto de la patente")

            return detections

        except Exception as e:
            logger.error(f"Error en el pipeline de detección: {e}", exc_info=True)
            return []

    def draw_detections(
        self, image: np.ndarray, detections: List[Detection]
    ) -> np.ndarray:
        """Dibuja las detecciones en la imagen."""
        result_image = image.copy()

        for detection in detections:
            if not detection.text:
                continue

            x, y, w, h = detection.x, detection.y, detection.width, detection.height

            cv2.rectangle(result_image, (x, y), (x + w, y + h), (0, 255, 0), 3)

            label = f"{detection.text} ({detection.confidence:.2f})"
            (label_width, label_height), _ = cv2.getTextSize(
                label, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2
            )

            cv2.rectangle(
                result_image,
                (x, y - label_height - 10),
                (x + label_width, y),
                (0, 255, 0),
                -1,
            )

            cv2.putText(
                result_image,
                label,
                (x, y - 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 0, 0),
                2,
            )

        return result_image

    def apply_blur_to_detections(
        self, image: np.ndarray, detections: List[Detection], blur_all: bool = False
    ) -> np.ndarray:
        """Aplica blur a las detecciones."""
        return self.draw_detections(image, detections)
