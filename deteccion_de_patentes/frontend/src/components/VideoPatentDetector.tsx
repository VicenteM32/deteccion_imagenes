import React, { useState, useRef } from "react";
import { useVideoPatentDetection } from "../hooks/useVideoPatentDetection";
import type { VideoConfig } from "../hooks/useVideoPatentDetection";
import { 
  Upload, 
  Video, 
  AlertCircle, 
  CheckCircle, 
  Play, 
  Settings,
  Clock,
  TrendingUp,
  Eye,
  Download,
  BarChart3
} from "lucide-react";

export function VideoPatentDetector() {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [videoUrl, setVideoUrl] = useState<string>("");
  const [videoPreview, setVideoPreview] = useState<string | null>(null);
  const [config, setConfig] = useState<VideoConfig>({
    frame_sampling_rate: 0.5,
    min_detection_confidence: 0.6,
    quality_threshold: 30.0,
    max_video_duration: 300,
  });
  const [summaryOnly, setSummaryOnly] = useState(true);
  const [showAdvanced, setShowAdvanced] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  const processedVideoRef = useRef<HTMLVideoElement>(null);

  const {
    processVideoFromFile,
    processVideoFromUrl,
    isProcessing,
    result,
    error,
    progress,
    reset,
  } = useVideoPatentDetection();

  const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file) {
      setSelectedFile(file);
      
      // Crear preview del video
      const url = URL.createObjectURL(file);
      setVideoPreview(url);
      
      reset();
    }
  };

  const handleProcessFromFile = () => {
    if (selectedFile) {
      processVideoFromFile(selectedFile, { config, summary_only: summaryOnly });
    }
  };

  const handleProcessFromUrl = () => {
    if (videoUrl.trim()) {
      processVideoFromUrl(videoUrl.trim(), { config, summary_only: summaryOnly });
    }
  };

  const handleReset = () => {
    setSelectedFile(null);
    setVideoUrl("");
    setVideoPreview(null);
    reset();
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  };

  // FUNCIÓN PARA EL TIMELINE - Saltar a un momento específico del video
  const handleTimelineClick = (timestamp: number) => {
    if (processedVideoRef.current && result?.processed_video_url) {
      processedVideoRef.current.currentTime = timestamp;
      // Scroll suave hasta el video
      processedVideoRef.current.scrollIntoView({ behavior: 'smooth', block: 'center' });
      // Intentar reproducir
      processedVideoRef.current.play().catch(err => {
        console.log('Video pausado, el usuario debe dar play manualmente');
      });
    }
  };

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = (seconds % 60).toFixed(1);
    return `${mins}:${secs.padStart(4, '0')}`;
  };

  const formatFileSize = (bytes: number) => {
    const mb = bytes / (1024 * 1024);
    return `${mb.toFixed(2)} MB`;
  };

  // Función para descargar el video procesado
  const handleDownloadVideo = () => {
    if (result?.processed_video_url) {
      // Abrir en nueva pestaña para descargar
      window.open(result.processed_video_url, '_blank');
    }
  };

  return (
    <div className="max-w-6xl mx-auto p-6 space-y-6">
      <div className="bg-white rounded-lg shadow-lg p-6">
        <h2 className="text-2xl font-bold text-gray-800 mb-6 flex items-center">
          <Video className="mr-3 text-purple-600" />
          Detector de Patentes en Video
        </h2>

        {/* Métodos de entrada */}
        <div className="grid md:grid-cols-2 gap-6 mb-6">
          
          {/* Subir archivo de video */}
          <div className="space-y-4">
            <h3 className="text-lg font-semibold text-gray-700">
              📁 Subir Video
            </h3>
            
            <div className="border-2 border-dashed border-gray-300 rounded-lg p-6 text-center hover:border-purple-400 transition-colors">
              <input
                ref={fileInputRef}
                type="file"
                accept="video/*"
                onChange={handleFileSelect}
                className="hidden"
                id="video-upload"
              />
              
              <label htmlFor="video-upload" className="cursor-pointer">
                <Upload className="mx-auto h-12 w-12 text-gray-400 mb-3" />
                <p className="text-gray-600">
                  Haz clic para seleccionar un video
                </p>
                <p className="text-sm text-gray-400 mt-1">
                  MP4, AVI, MOV, MKV, WEBM
                </p>
              </label>
            </div>

            {selectedFile && (
              <div className="text-sm text-gray-600 bg-gray-50 p-3 rounded space-y-1">
                <div><strong>Archivo:</strong> {selectedFile.name}</div>
                <div><strong>Tamaño:</strong> {formatFileSize(selectedFile.size)}</div>
                <div><strong>Tipo:</strong> {selectedFile.type}</div>
              </div>
            )}

            <button
              onClick={handleProcessFromFile}
              disabled={!selectedFile || isProcessing}
              className="w-full px-4 py-2 bg-purple-600 text-white rounded-lg hover:bg-purple-700 disabled:bg-gray-300 disabled:cursor-not-allowed transition-colors"
            >
              {isProcessing ? "Procesando..." : "🎬 Procesar Video"}
            </button>
          </div>

          {/* URL de video */}
          <div className="space-y-4">
            <h3 className="text-lg font-semibold text-gray-700">
              🌐 Desde URL
            </h3>
            
            <div className="space-y-3">
              <input
                type="url"
                value={videoUrl}
                onChange={(e) => setVideoUrl(e.target.value)}
                placeholder="https://ejemplo.com/video.mp4"
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-500"
              />
              
              <button
                onClick={handleProcessFromUrl}
                disabled={!videoUrl.trim() || isProcessing}
                className="w-full px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:bg-gray-300 disabled:cursor-not-allowed transition-colors"
              >
                {isProcessing ? "Procesando..." : "🎬 Procesar desde URL"}
              </button>
            </div>
          </div>
        </div>

        {/* Preview del video */}
        {videoPreview && (
          <div className="mb-6">
            <h4 className="text-lg font-semibold text-gray-700 mb-3">
              <Play className="inline mr-2" />
              Vista Previa
            </h4>
            <video
              ref={videoRef}
              src={videoPreview}
              controls
              className="max-w-full h-auto rounded-lg border"
              style={{ maxHeight: '400px' }}
            >
              Tu navegador no soporta el elemento video.
            </video>
          </div>
        )}

        {/* Configuración */}
        <div className="bg-gray-50 p-4 rounded-lg mb-6">
          <div className="flex items-center justify-between mb-3">
            <h4 className="font-semibold text-gray-700 flex items-center">
              <Settings className="mr-2" />
              Configuración
            </h4>
            <button
              onClick={() => setShowAdvanced(!showAdvanced)}
              className="text-sm text-purple-600 hover:text-purple-700"
            >
              {showAdvanced ? 'Ocultar avanzado' : 'Mostrar avanzado'}
            </button>
          </div>
          
          <div className="space-y-3">
            <label className="flex items-center">
              <input
                type="checkbox"
                checked={summaryOnly}
                onChange={(e) => setSummaryOnly(e.target.checked)}
                className="mr-2"
              />
              <span className="text-sm">Solo resumen (recomendado para videos largos)</span>
            </label>

            {showAdvanced && (
              <div className="grid md:grid-cols-2 gap-4 pt-3 border-t">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Frecuencia de muestreo (segundos)
                  </label>
                  <input
                    type="number"
                    min="0.1"
                    max="5"
                    step="0.1"
                    value={config.frame_sampling_rate}
                    onChange={(e) => setConfig(prev => ({ 
                      ...prev, 
                      frame_sampling_rate: parseFloat(e.target.value) 
                    }))}
                    className="w-full px-2 py-1 text-sm border rounded"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Confianza mínima
                  </label>
                  <input
                    type="number"
                    min="0.1"
                    max="1"
                    step="0.1"
                    value={config.min_detection_confidence}
                    onChange={(e) => setConfig(prev => ({ 
                      ...prev, 
                      min_detection_confidence: parseFloat(e.target.value) 
                    }))}
                    className="w-full px-2 py-1 text-sm border rounded"
                  />
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Reset Button */}
        {(selectedFile || videoUrl || result) && (
          <button
            onClick={handleReset}
            className="mb-6 px-4 py-2 bg-gray-500 text-white rounded-lg hover:bg-gray-600 transition-colors"
          >
            🔄 Limpiar Todo
          </button>
        )}
      </div>

      {/* Loading State */}
      {isProcessing && (
        <div className="bg-purple-50 border border-purple-200 rounded-lg p-6 text-center">
          <div className="animate-spin rounded-full h-8 w-8 border-4 border-purple-600 border-t-transparent mx-auto mb-3"></div>
          <p className="text-purple-700 font-medium mb-2">
            Procesando video...
          </p>
          {progress && (
            <p className="text-purple-600 text-sm">
              {progress}
            </p>
          )}
          <p className="text-purple-500 text-xs mt-2">
            Esto puede tardar varios minutos dependiendo de la duración del video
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
          <p className="text-red-600 mb-3">{error}</p>
          <button
            onClick={reset}
            className="px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 transition-colors"
          >
            Intentar de nuevo
          </button>
        </div>
      )}

      {/* VIDEO PROCESADO */}
      {result && result.processed_video_url && (
        <div className="bg-white rounded-lg shadow-lg p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-xl font-semibold text-gray-700 flex items-center">
              <Play className="text-purple-500 mr-2" />
              Video con Detecciones Marcadas
            </h3>
            
            <button
              onClick={handleDownloadVideo}
              className="flex items-center px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
            >
              <Download className="mr-2 h-4 w-4" />
              Descargar Video
            </button>
          </div>

          {/* NOTA IMPORTANTE SOBRE EL VIDEO */}
          <div className="mb-4 p-4 bg-yellow-50 border border-yellow-200 rounded-lg">
            <p className="text-sm text-yellow-800">
              ⚠️ Si el video no se reproduce, descárgalo y ábrelo localmente. 
              El Timeline funcionará si el video se carga correctamente.
            </p>
          </div>

          <div className="relative bg-black rounded-lg overflow-hidden mb-4">
            <video
              ref={processedVideoRef}
              controls
              className="w-full h-auto"
              style={{ maxHeight: '70vh' }}
              src={result.processed_video_url}
              onLoadedData={() => {
                console.log('✅ Video cargado, Timeline habilitado');
              }}
            >
              Tu navegador no soporta el elemento video.
            </video>
          </div>

          <div className="text-sm text-gray-600 bg-gray-50 p-3 rounded">
            <p>
              <strong>Video procesado:</strong> {result.video_filename}
            </p>
            <p>
              <strong>Duración:</strong> {formatTime(result.video_info.duration)} • 
              <strong className="ml-2">FPS:</strong> {result.video_info.fps.toFixed(1)} • 
              <strong className="ml-2">Detecciones:</strong> {result.detection_summary.total_detections}
            </p>
          </div>
        </div>
      )}

      {/* Results */}
      {result && (
        <div className="bg-white rounded-lg shadow-lg p-6">
          <div className="flex items-center justify-between mb-6">
            <h3 className="text-xl font-semibold text-gray-700 flex items-center">
              <CheckCircle className="text-green-500 mr-2" />
              Resultados del Procesamiento
            </h3>
          </div>

          {/* Video Info */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
            <div className="bg-blue-50 p-4 rounded-lg text-center">
              <Clock className="mx-auto mb-2 text-blue-600" />
              <div className="text-lg font-bold text-blue-600">
                {formatTime(result.video_info.duration)}
              </div>
              <div className="text-sm text-blue-700">Duración</div>
            </div>
            
            <div className="bg-purple-50 p-4 rounded-lg text-center">
              <Video className="mx-auto mb-2 text-purple-600" />
              <div className="text-lg font-bold text-purple-600">
                {result.video_info.fps.toFixed(1)}
              </div>
              <div className="text-sm text-purple-700">FPS</div>
            </div>
            
            <div className="bg-green-50 p-4 rounded-lg text-center">
              <Eye className="mx-auto mb-2 text-green-600" />
              <div className="text-lg font-bold text-green-600">
                {result.video_info.processed_frames}
              </div>
              <div className="text-sm text-green-700">Frames Procesados</div>
            </div>
            
            <div className="bg-orange-50 p-4 rounded-lg text-center">
              <TrendingUp className="mx-auto mb-2 text-orange-600" />
              <div className="text-lg font-bold text-orange-600">
                {result.processing_time.toFixed(1)}s
              </div>
              <div className="text-sm text-orange-700">Tiempo Procesamiento</div>
            </div>
          </div>

          {/* Detection Summary */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-6">
            <div className="bg-green-50 border border-green-200 rounded-lg p-4">
              <h4 className="font-semibold text-green-800 mb-3 flex items-center">
                <BarChart3 className="mr-2" />
                Detecciones Totales
              </h4>
              <div className="text-2xl font-bold text-green-600 mb-2">
                {result.detection_summary.total_detections}
              </div>
              <div className="text-sm text-green-700">
                En {result.detection_summary.frames_with_detections} frames
              </div>
              <div className="text-sm text-green-600 mt-1">
                Confianza promedio: {(result.detection_summary.average_confidence * 100).toFixed(1)}%
              </div>
            </div>

            <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
              <h4 className="font-semibold text-blue-800 mb-3">
                Patentes Únicas
              </h4>
              <div className="text-2xl font-bold text-blue-600 mb-2">
                {result.detection_summary.unique_plates.length}
              </div>
              <div className="space-y-1 max-h-24 overflow-y-auto">
                {result.detection_summary.unique_plates.slice(0, 5).map((plate, idx) => (
                  <div key={idx} className="text-sm font-mono text-blue-700 bg-blue-100 px-2 py-1 rounded">
                    {plate}
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-purple-50 border border-purple-200 rounded-lg p-4">
              <h4 className="font-semibold text-purple-800 mb-3">
                Más Frecuentes
              </h4>
              <div className="space-y-2 max-h-32 overflow-y-auto">
                {result.detection_summary.most_frequent_plates.slice(0, 3).map((plate, idx) => (
                  <div key={idx} className="text-sm">
                    <div className="font-mono text-purple-700 bg-purple-100 px-2 py-1 rounded mb-1">
                      {plate.plate}
                    </div>
                    <div className="text-xs text-purple-600">
                      {plate.count} veces, {(plate.avg_confidence * 100).toFixed(1)}% confianza
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* TIMELINE MEJORADO - AGRUPADO Y CON TODAS LAS PATENTES */}
          {result.timeline_summary.length > 0 && (
            <div className="mb-6">
              <h4 className="font-semibold text-gray-700 mb-3 flex items-center">
                <Clock className="mr-2" />
                Timeline de Detecciones con Patentes
                {result.processed_video_url && (
                  <span className="ml-2 text-sm text-purple-600">
                    (Click para saltar a ese momento)
                  </span>
                )}
              </h4>
              
              {(() => {
                const filteredTimeline = result.timeline_summary.filter(
                  item => item.plates_detected && 
                         item.plates_detected.length > 0 && 
                         item.plates_detected.some(plate => plate && plate.trim())
                );
                
                if (filteredTimeline.length === 0) {
                  return (
                    <div className="bg-gray-50 rounded-lg p-4 text-gray-500 text-center">
                      No se encontraron detecciones con texto de patente válido
                    </div>
                  );
                }
                
                return (
                  <div className="bg-gray-50 rounded-lg p-4">
                    <div className="text-sm text-gray-600 mb-3 bg-white p-2 rounded">
                      📊 <strong>{filteredTimeline.length}</strong> momentos con detecciones • 
                      <strong className="ml-2">{result.detection_summary.unique_plates.length}</strong> patentes únicas encontradas
                    </div>
                    
                    <div className="max-h-96 overflow-y-auto space-y-2">
                      {filteredTimeline.map((item, idx) => {
                        // Determinar color según las patentes detectadas
                        const hasDHWJ28 = item.plates_detected.some(p => 
                          p.includes('DHWJ28') || p.includes('HWJ28') || p.includes('WJ28')
                        );
                        const hasSLSF65 = item.plates_detected.some(p => 
                          p.includes('SLSF65') || p.includes('LSF65') || p.includes('SF65')
                        );
                        
                        let bgColor = 'hover:bg-purple-50';
                        if (hasDHWJ28 && hasSLSF65) {
                          bgColor = 'hover:bg-green-50'; // Ambas patentes
                        } else if (hasDHWJ28) {
                          bgColor = 'hover:bg-blue-50'; // Solo DHWJ28
                        } else if (hasSLSF65) {
                          bgColor = 'hover:bg-yellow-50'; // Solo SLSF65
                        }
                        
                        return (
                          <div 
                            key={idx} 
                            onClick={() => handleTimelineClick(item.timestamp)}
                            className={`flex justify-between items-center py-3 border-b border-gray-200 last:border-b-0 cursor-pointer ${bgColor} transition-colors rounded px-3`}
                          >
                            <div className="flex-1">
                              <span className="font-medium text-gray-700">
                                {formatTime(item.timestamp)}
                              </span>
                              <span className="text-xs text-gray-500 ml-2">
                                Frame {item.frame_number}
                              </span>
                            </div>
                            
                            <div className="flex-1 text-center">
                              <div className="text-sm font-medium text-gray-700">
                                {item.plates_detected.length} patente(s)
                              </div>
                              <div className="text-xs text-gray-500">
                                {(item.max_confidence * 100).toFixed(1)}% conf.
                              </div>
                            </div>
                            
                            <div className="flex-2 text-right">
                              <div className="flex flex-wrap gap-1 justify-end">
                                {item.plates_detected.map((plate, pIdx) => {
                                  // Determinar si es patente completa o parcial
                                  const isComplete = 
                                    plate === 'DHWJ28' || 
                                    plate === 'SLSF65';
                                  const isPartial = 
                                    ['HWJ28', 'WJ28', 'DHW28', 'SLSF6', 'LSF65'].includes(plate);
                                  
                                  return (
                                    <span 
                                      key={pIdx}
                                      className={`text-xs font-mono px-2 py-1 rounded ${
                                        isComplete 
                                          ? 'bg-green-100 text-green-700 font-bold' 
                                          : isPartial
                                          ? 'bg-yellow-100 text-yellow-700'
                                          : 'bg-blue-100 text-blue-700'
                                      }`}
                                    >
                                      {plate}
                                    </span>
                                  );
                                })}
                              </div>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                    
                    {/* Leyenda de colores */}
                    <div className="mt-4 pt-3 border-t text-xs text-gray-600">
                      <div className="flex flex-wrap gap-3">
                        <span className="flex items-center">
                          <span className="w-3 h-3 bg-green-100 rounded mr-1"></span>
                          Patente completa
                        </span>
                        <span className="flex items-center">
                          <span className="w-3 h-3 bg-yellow-100 rounded mr-1"></span>
                          Patente parcial
                        </span>
                        <span className="flex items-center">
                          <span className="w-3 h-3 bg-blue-100 rounded mr-1"></span>
                          Otra detección
                        </span>
                      </div>
                    </div>
                  </div>
                );
              })()}
            </div>
          )}

          {/* Success Message */}
          <div className="mt-6 p-4 bg-green-50 border border-green-200 rounded-lg">
            <p className="text-green-700">
              <CheckCircle className="inline mr-2" size={16} />
              {result.message}
            </p>
          </div>
        </div>
      )}
    </div>
  );
}