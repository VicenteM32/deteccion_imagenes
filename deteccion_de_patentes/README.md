# deteccion_de_patentes

¿Qué es un contorno en OpenCV?
Un contorno es una curva continua que une todos los puntos que tienen un mismo color o intensidad dentro de una imagen. Se usa para detectar formas y objetos dentro de una imagen binaria (blanco y negro).

En OpenCV, los contornos se extraen con la función cv2.findContours(), que devuelve una lista de contornos, donde cada contorno es un array de coordenadas (x, y) que definen los bordes del objeto detectado.

¿Qué hace cv2.boundingRect() en OpenCV?
La función cv2.boundingRect(contorno) calcula el rectángulo delimitador más pequeño posible que encierra completamente un contorno en una imagen.

El aspect ratio (relación de aspecto) es la proporción entre el ancho y el alto de una imagen, objeto o pantalla. Se expresa como una fracción o un número decimal:

<code>Aspect Ratio = Ancho(𝑤) Alto(ℎ)
Aspect Ratio= Alto(h) Ancho(w)
</code>
​
 
Por ejemplo, una resolución de 1920x1080 píxeles tiene un aspect ratio de 16:9 (1920 ÷ 1080 = 1.78).
 

## Configuración del Entorno Virtual

1. **Crear el entorno virtual**:
   ```bash
   python -m venv .venv
Activar el entorno virtual:

En Windows (PowerShell):

powershell
Copy
.\.venv\Scripts\Activate.ps1

En Linux/MacOS:

bash
Copy
source .venv/bin/activate
Instalar dependencias:

bash
Copy
pip install -r requirements.txt
Desactivar el entorno virtual (opcional):

bash
Copy
deactivate

Ejecutar la Aplicación

bash
Copy
python test_opencv_pytesseract.py

#Generate file onnx
run export_to_onnx.py ->best-.onnx


## Iniciar proyecto con firebase Emulators

1.- Usar ´npm run´ dev en frontend y se levantara el proyecto en front y back