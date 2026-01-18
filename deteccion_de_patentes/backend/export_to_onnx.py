from ultralytics import YOLO

# Carga el modelo entrenado
modelo = YOLO("./best.pt")  # Ajusta esta ruta si es diferente

# Exporta a formato ONNX
modelo.export(format="onnx")
