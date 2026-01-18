// src/components/PatentDetector.tsx
import React, { useState, useRef } from "react";
import { usePatentDetection } from "../hooks/usePatentDetection";
import type { Detection } from "../hooks/usePatentDetection";
import { Upload, Image, AlertCircle, CheckCircle, Camera, Download } from "lucide-react";

export function PatentDetector() {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [imageUrl, setImageUrl] = useState<string>("");
  const [options, setOptions] = useState({
    blurAll: false,
    returnImage: true,
  });
  const fileInputRef = useRef<HTMLInputElement>(null);

  const {
    detectFromFile,
    detectFromUrl,
    isDetecting,
    detectionData,
    error,
    fileDetection,
    urlDetection,
    reset,
  } = usePatentDetection();

  const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file) {
      setSelectedFile(file);
      
      // Crear preview
      const reader = new FileReader();
      reader.onload = (e) => {
        setPreview(e.target?.result as string);
      };
      reader.readAsDataURL(file);
      
      // Reset previous results
      reset();
    }
  };

  const handleDetectFromFile = () => {
    if (selectedFile) {
      detectFromFile({ file: selectedFile, options });
    }
  };

  const handleDetectFromUrl = () => {
    if (imageUrl.trim()) {
      detectFromUrl({ imageUrl: imageUrl.trim(), options });
    }
  };

  const handleReset = () => {
    setSelectedFile(null);
    setPreview(null);
    setImageUrl("");
    reset();
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  };

  const downloadProcessedImage = () => {
    if (detectionData?.processed_image_base64) {
      const link = document.createElement("a");
      link.href = `data:image/jpeg;base64,${detectionData.processed_image_base64}`;
      link.download = `processed_${detectionData.filename || 'image.jpg'}`;
      link.click();
    }
  };

  return (
    <div className="max-w-4xl mx-auto p-6 space-y-6">
      <div className="bg-white rounded-lg shadow-lg p-6">
        <h2 className="text-2xl font-bold text-gray-800 mb-6 flex items-center">
          <Camera className="mr-3 text-blue-600" />
          Detector de Patentes
        </h2>

        {/* Métodos de entrada */}
        <div className="grid md:grid-cols-2 gap-6 mb-6">
          
          {/* Subir archivo */}
          <div className="space-y-4">
            <h3 className="text-lg font-semibold text-gray-700">
              📁 Subir Imagen
            </h3>
            
            <div className="border-2 border-dashed border-gray-300 rounded-lg p-6 text-center hover:border-blue-400 transition-colors">
              <input
                ref={fileInputRef}
                type="file"
                accept="image/*"
                onChange={handleFileSelect}
                className="hidden"
                id="file-upload"
              />
              
              <label htmlFor="file-upload" className="cursor-pointer">
                <Upload className="mx-auto h-12 w-12 text-gray-400 mb-3" />
                <p className="text-gray-600">
                  Haz clic para seleccionar una imagen
                </p>
                <p className="text-sm text-gray-400 mt-1">
                  JPG, PNG, WEBP hasta 16MB
                </p>
              </label>
            </div>

            {selectedFile && (
              <div className="text-sm text-gray-600 bg-gray-50 p-3 rounded">
                <strong>Archivo:</strong> {selectedFile.name}<br />
                <strong>Tamaño:</strong> {(selectedFile.size / 1024 / 1024).toFixed(2)} MB<br />
                <strong>Tipo:</strong> {selectedFile.type}
              </div>
            )}

            <button
              onClick={handleDetectFromFile}
              disabled={!selectedFile || isDetecting}
              className="w-full px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed transition-colors"
            >
              {fileDetection.isLoading ? "Detectando..." : "🔍 Detectar Patentes"}
            </button>
          </div>

          {/* URL de imagen */}
          <div className="space-y-4">
            <h3 className="text-lg font-semibold text-gray-700">
              🌐 Desde URL
            </h3>
            
            <div className="space-y-3">
              <input
                type="url"
                value={imageUrl}
                onChange={(e) => setImageUrl(e.target.value)}
                placeholder="https://ejemplo.com/imagen.jpg"
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
              
              <button
                onClick={handleDetectFromUrl}
                disabled={!imageUrl.trim() || isDetecting}
                className="w-full px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:bg-gray-300 disabled:cursor-not-allowed transition-colors"
              >
                {urlDetection.isLoading ? "Descargando..." : "🔍 Detectar desde URL"}
              </button>
            </div>
          </div>
        </div>

        {/* Opciones */}
        <div className="bg-gray-50 p-4 rounded-lg mb-6">
          <h4 className="font-semibold text-gray-700 mb-3">⚙️ Opciones</h4>
          <div className="space-y-2">
            <label className="flex items-center">
              <input
                type="checkbox"
                checked={options.blurAll}
                onChange={(e) => setOptions(prev => ({ ...prev, blurAll: e.target.checked }))}
                className="mr-2"
              />
              <span className="text-sm">Difuminar todas las detecciones</span>
            </label>
            
            <label className="flex items-center">
              <input
                type="checkbox"
                checked={options.returnImage}
                onChange={(e) => setOptions(prev => ({ ...prev, returnImage: e.target.checked }))}
                className="mr-2"
              />
              <span className="text-sm">Retornar imagen procesada</span>
            </label>
          </div>
        </div>

        {/* Reset Button */}
        {(selectedFile || imageUrl || detectionData) && (
          <button
            onClick={handleReset}
            className="mb-6 px-4 py-2 bg-gray-500 text-white rounded-lg hover:bg-gray-600 transition-colors"
          >
            🔄 Limpiar Todo
          </button>
        )}
      </div>

      {/* Preview de imagen original */}
      {preview && (
        <div className="bg-white rounded-lg shadow-lg p-6">
          <h3 className="text-lg font-semibold text-gray-700 mb-3">
            <Image className="inline mr-2" />
            Vista Previa
          </h3>
          <img
            src={preview}
            alt="Preview"
            className="max-w-full h-auto rounded-lg border"
          />
        </div>
      )}

      {/* Loading State */}
      {isDetecting && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-6 text-center">
          <div className="animate-spin rounded-full h-8 w-8 border-4 border-blue-600 border-t-transparent mx-auto mb-3"></div>
          <p className="text-blue-700 font-medium">
            Procesando imagen... Esto puede tardar unos segundos
          </p>
        </div>
      )}

      {/* Error State */}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-6">
          <div className="flex items-center mb-3">
            <AlertCircle className="text-red-500 mr-2" />
            <h3 className="text-lg font-semibold text-red-700">Error</h3>
          </div>
          <p className="text-red-600 mb-3">
            {error instanceof Error ? error.message : 'Error desconocido'}
          </p>
          <button
            onClick={reset}
            className="px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 transition-colors"
          >
            Intentar de nuevo
          </button>
        </div>
      )}

      {/* Results */}
      {detectionData && (
        <div className="bg-white rounded-lg shadow-lg p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold text-gray-700 flex items-center">
              <CheckCircle className="text-green-500 mr-2" />
              Resultados de Detección
            </h3>
            
            {detectionData.processed_image_base64 && (
              <button
                onClick={downloadProcessedImage}
                className="flex items-center px-3 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
              >
                <Download className="mr-2 h-4 w-4" />
                Descargar Imagen
              </button>
            )}
          </div>

          {/* Summary */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
            <div className="bg-blue-50 p-3 rounded-lg text-center">
              <div className="text-2xl font-bold text-blue-600">
                {detectionData.total_detections}
              </div>
              <div className="text-sm text-blue-700">Total Detecciones</div>
            </div>
            
            <div className="bg-green-50 p-3 rounded-lg text-center">
              <div className="text-2xl font-bold text-green-600">
                {detectionData.valid_license_plates}
              </div>
              <div className="text-sm text-green-700">Patentes Válidas</div>
            </div>
            
            <div className="bg-gray-50 p-3 rounded-lg text-center">
              <div className="text-sm font-medium text-gray-600">
                {detectionData.image_size.width} × {detectionData.image_size.height}
              </div>
              <div className="text-sm text-gray-500">Resolución</div>
            </div>
            
            <div className="bg-purple-50 p-3 rounded-lg text-center">
              <div className="text-sm font-medium text-purple-600">
                {detectionData.filename}
              </div>
              <div className="text-sm text-purple-500">Archivo</div>
            </div>
          </div>

          {/* Detections List */}
          {detectionData.detections.length > 0 && (
            <div className="space-y-3">
              <h4 className="font-semibold text-gray-700">📋 Detecciones Encontradas</h4>
              {detectionData.detections.map((detection: Detection) => (
                <div
                  key={detection.id}
                  className={`p-4 rounded-lg border-l-4 ${
                    detection.is_valid_license
                      ? 'bg-green-50 border-green-400'
                      : 'bg-yellow-50 border-yellow-400'
                  }`}
                >
                  <div className="flex justify-between items-start mb-2">
                    <div>
                      <span className="font-bold text-lg">
                        {detection.text || 'Sin texto detectado'}
                      </span>
                      {detection.is_valid_license && (
                        <span className="ml-2 px-2 py-1 bg-green-200 text-green-800 text-xs rounded-full">
                          ✅ Patente Válida
                        </span>
                      )}
                    </div>
                    <div className="text-right text-sm text-gray-600">
                      <div>Confianza: {(detection.confidence * 100).toFixed(1)}%</div>
                      <div>Patrón: {detection.pattern_matched || 'No identificado'}</div>
                    </div>
                  </div>
                  
                  <div className="text-sm text-gray-600">
                    <span className="font-medium">Ubicación:</span> x:{detection.bbox.x}, y:{detection.bbox.y}, 
                    {detection.bbox.width}×{detection.bbox.height}px
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* Processed Image */}
          {detectionData.processed_image_base64 && (
            <div className="mt-6">
              <h4 className="font-semibold text-gray-700 mb-3">🖼️ Imagen Procesada</h4>
              <img
                src={`data:image/jpeg;base64,${detectionData.processed_image_base64}`}
                alt="Imagen procesada con detecciones"
                className="max-w-full h-auto rounded-lg border"
              />
            </div>
          )}

          {/* Success Message */}
          <div className="mt-4 p-3 bg-green-50 border border-green-200 rounded-lg">
            <p className="text-green-700">
              <CheckCircle className="inline mr-2" size={16} />
              {detectionData.message}
            </p>
          </div>
        </div>
      )}
    </div>
  );
}