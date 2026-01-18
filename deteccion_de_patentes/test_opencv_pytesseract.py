# import cv2
# import pytesseract

# # Configurar la ruta de Tesseract (ajusta si es necesario)
# pytesseract.pytesseract.tesseract_cmd = '/opt/homebrew/bin/tesseract'

# # Cargar imagen
# image = cv2.imread('/Users/caoyarzom/my_bucket/digitala/suzuki/src/images/ext_6.jpeg')

# # Verificar si la imagen se cargó correctamente
# if image is None:
#     print("Error: No se pudo cargar la imagen. Verifica la ruta.")
#     exit()

# # Convertir a escala de grises
# gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

# # Aplicar preprocesamiento
# #gray = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
# #                            cv2.THRESH_BINARY, 11, 2)

# # Mostrar imagen procesada para debug
# cv2.imshow("Imagen Procesada", gray)

# # Esperar una tecla y permitir cierre con ESC
# while True:
#     key = cv2.waitKey(1) & 0xFF
#     if key == 27:  # Tecla ESC para salir
#         break

# cv2.destroyAllWindows()


# # Configuración personalizada para mejorar detección
# custom_config = r'--oem 3 --psm 6'

# # Extraer texto con idioma en español
# text = pytesseract.image_to_string(gray, lang='spa', config=custom_config)
# #text = pytesseract.image_to_string(gray)

# # Imprimir el texto extraído
# print("Texto detectado:", text)
# import cv2
# import pytesseract
# import re
# import numpy as np

# # Configurar Tesseract
# pytesseract.pytesseract.tesseract_cmd = "/opt/homebrew/bin/tesseract"

# # Expresiones regulares para detectar patentes chilenas
# patron_parcial = r"[A-Z]{2} [A-Z]{2}|[A-Z]{2}★[0-9]{2}"  # Detecta "XX XX" o "XX★NN"
# patron_completo = r"[A-Z]{2} [A-Z]{2}★[0-9]{2}"  # Detecta el formato completo

# def detectar_y_difuminar_patente(ruta_imagen, modo_libre=False):
#     # Cargar imagen
#     imagen = cv2.imread(ruta_imagen)
#     if imagen is None:
#         print("Error: No se pudo cargar la imagen.")
#         return
    
#     # Convertir a escala de grises
#     gris = cv2.cvtColor(imagen, cv2.COLOR_BGR2GRAY)

#     # Aplicar desenfoque para reducir ruido
#     gris = cv2.GaussianBlur(gris, (5, 5), 0)

#     if not modo_libre:
#         # Detectar bordes con Canny (solo en modo estructurado)
#         bordes = cv2.Canny(gris, 50, 200)
#         contornos, _ = cv2.findContours(bordes, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
#     else:
#         # Si estamos en modo libre, usamos toda la imagen como ROI
#         contornos = [np.array([[0, 0], [0, gris.shape[0]], [gris.shape[1], gris.shape[0]], [gris.shape[1], 0]])]

#     for contorno in contornos:
#         x, y, w, h = (0, 0, gris.shape[1], gris.shape[0]) if modo_libre else cv2.boundingRect(contorno)

#         # En modo estructurado, verificamos que el contorno sea un rectángulo y tenga proporciones de patente
#         if modo_libre or (2.5 < w / float(h) < 5.5):
#             roi = gris[y:y+h, x:x+w]  # Extraer la región candidata

#             # Aplicar OCR con configuración optimizada
#             texto_detectado = pytesseract.image_to_string(roi, config="--psm 7", lang="eng").strip()

#             # Si detectamos una patente completa, difuminar toda la región
#             if re.fullmatch(patron_completo, texto_detectado):
#                 print(f"Patente detectada: {texto_detectado}")
#                 imagen[y:y+h, x:x+w] = cv2.GaussianBlur(imagen[y:y+h, x:x+w], (25, 25), 30)

#             # Si detectamos una parte del formato, difuminar también
#             elif re.search(patron_parcial, texto_detectado):
#                 print(f"Posible patente detectada: {texto_detectado}")
#                 imagen[y:y+h, x:x+w] = cv2.GaussianBlur(imagen[y:y+h, x:x+w], (15, 15), 20)

#     # Guardar y mostrar la imagen con la patente difuminada
#     cv2.imwrite("imagen_difuminada.jpg", imagen)
#     cv2.imshow("Patente Difuminada", imagen)
#     cv2.waitKey(0)
#     cv2.destroyAllWindows()

# # Prueba en modo estructurado
# #detectar_y_difuminar_patente("/Users/caoyarzom/my_bucket/digitala/suzuki/src/images/ext_1.jpeg")

# # Prueba en modo libre
# detectar_y_difuminar_patente("/Users/caoyarzom/my_bucket/digitala/suzuki/src/images/ext_1.jpeg", modo_libre=True)

# # Prueba con una imagen de patente
# #detectar_y_difuminar_patente("/Users/caoyarzom/my_bucket/digitala/suzuki/src/images/ext_1.jpeg")

# import cv2
# import numpy as np

# def detectar_y_difuminar_patente(ruta_imagen, ruta_salida):
#     # Cargar la imagen
#     imagen = cv2.imread(ruta_imagen)
#     if imagen is None:
#         print("Error: No se pudo cargar la imagen.")
#         return
    
#     # Convertir a escala de grises
#     gris = cv2.cvtColor(imagen, cv2.COLOR_BGR2GRAY)

 
    
#     # Aplicar umbral adaptativo para mejorar contraste
#     umbral = cv2.adaptiveThreshold(gris, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
#                                    cv2.THRESH_BINARY, 11, 2)
    
#     cv2.imshow("Patente Tratada", imagen)
#     cv2.waitKey(0)
#     cv2.destroyAllWindows()

#     # Detectar bordes con Canny
#     bordes = cv2.Canny(umbral, 50, 200)
#     print(f"bordes: {bordes}")
    
#     # Encontrar contornos
#     contornos, _ = cv2.findContours(bordes, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
#     print(f"contornos: {contornos}")
    
#     regiones_patente = []
    
#     for contorno in contornos:
#         x, y, w, h = cv2.boundingRect(contorno)
        
#         # Filtrar por proporciones típicas de una patente
#         aspect_ratio = w / float(h)
#         if 2.5 < aspect_ratio < 5.5 and 100 < w < 400 and 30 < h < 100:
#             regiones_patente.append((x, y, w, h))
    
#     # Ordenar por tamaño y tomar la región más grande que parezca una patente
#     if regiones_patente:
#         regiones_patente = sorted(regiones_patente, key=lambda r: r[2] * r[3], reverse=True)
#         x, y, w, h = regiones_patente[0]
        
#         # Aplicar difuminado a la región detectada
#         imagen[y:y+h, x:x+w] = cv2.GaussianBlur(imagen[y:y+h, x:x+w], (25, 25), 30)
    
#     # Guardar imagen procesada
#     #cv2.imwrite(ruta_salida, imagen)
#     cv2.imshow("Patente encontrada", imagen)
#     cv2.waitKey(0)
#     cv2.destroyAllWindows()
#     print(f"Imagen procesada guardada en: {ruta_salida}")

# # Rutas de entrada y salida
# ruta_imagen = "/Users/caoyarzom/my_bucket/digitala/suzuki/src/images/ext_1.jpeg"
# ruta_salida = "/Users/caoyarzom/my_bucket/digitala/suzuki/src/images/imagen_difuminada.jpg"

# detectar_y_difuminar_patente(ruta_imagen, ruta_salida)

import cv2
import numpy as np

def detectar_patente(ruta_imagen, ruta_salida):
    # Cargar la imagen
    imagen = cv2.imread(ruta_imagen)
    if imagen is None:
        print("Error: No se pudo cargar la imagen.")
        return
    
    # Convertir a escala de grises
    gris = cv2.cvtColor(imagen, cv2.COLOR_BGR2GRAY)
    
    # Aplicar filtro bilateral para reducir ruido y preservar bordes
    gris = cv2.bilateralFilter(gris, 11, 17, 17)
    
    # Aplicar detección de bordes con Canny
    bordes = cv2.Canny(gris, 30, 200)
    
    # Encontrar contornos
    contornos, _ = cv2.findContours(bordes, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    
    regiones_patente = []
    
    for contorno in contornos:
        x, y, w, h = cv2.boundingRect(contorno)
        
        # Filtrar por proporciones típicas de una patente
        # aspect_ratio = w / float(h)
        # if 2.5 < aspect_ratio < 5.5 and 50 < w < 500 and 15 < h < 150:
        #     regiones_patente.append((x, y, w, h))
        
        # Filtrar por proporciones típicas de una patente y área mínima
        # Una patente chilena debe tener un aspecto entre 2 y 5 de ratio
        aspect_ratio = w / float(h)
        area = w * h
        #if 2.5 < aspect_ratio < 5.5 and 2000 < area < 25000:
        if 2.5 < aspect_ratio < 5.5 and 50 < w < 500 and 15 < h < 150:
            regiones_patente.append((x, y, w, h))
    
    # Dibujar rectángulos en las regiones detectadas
    regiones_patente = sorted(regiones_patente, key=lambda r: r[2] * r[3], reverse=True)
    for x, y, w, h in regiones_patente:
        cv2.rectangle(imagen, (x, y), (x + w, y + h), (0, 255, 0), 3)
     # Aplicar difuminado a la región detectada
        region = imagen[y:y+h, x:x+w]
        region_difuminada = cv2.GaussianBlur(region, (25, 25), 30)
        imagen[y:y+h, x:x+w] = region_difuminada
     # Aplicar criterio de detección más preciso: buscar la región con mayor certeza
    # if regiones_patente:
    #     regiones_patente = sorted(regiones_patente, key=lambda r: r[2] * r[3], reverse=True)
    #     x, y, w, h = regiones_patente[0]  # Tomar la más grande y mejor proporcionada
    #     region = imagen[y:y+h, x:x+w]
    #     region_difuminada = cv2.GaussianBlur(region, (35, 35), 50)
    #     imagen[y:y+h, x:x+w] = region_difuminada
    
    # Guardar imagen con detección
    cv2.imwrite(ruta_salida, imagen)
    cv2.imshow("Patente encontrada", imagen)
    cv2.waitKey(0)
    cv2.destroyAllWindows()

    print(f"Imagen procesada guardada en: {ruta_salida}")

# Configuración del entorno
cv2.setUseOptimized(True)
cv2.setNumThreads(4)


# Rutas de entrada y salida
ruta_imagen = "./ext_4.jpeg"
ruta_salida = "imagen_difuminada.jpg"

detectar_patente(ruta_imagen, ruta_salida)
