// src/hooks/useVideoPatentDetection.ts
import { useState } from 'react';
import { API_ENDPOINTS } from '../config/firebase';

export interface VideoDetection {
  timestamp: number;
  frame_number: number;
  frame_quality: number;
  detections: Array<{
    bbox: { x: number; y: number; width: number; height: number };
    confidence: number;
    text: string;
    is_valid_license: boolean;
    pattern_matched: string;
  }>;
}

export interface VideoProcessingResult {
  success: boolean;
  video_filename: string;
  processing_time: number;
  video_info: {
    duration: number;
    fps: number;
    total_frames: number;
    processed_frames: number;
  };
  detection_summary: {
    total_detections: number;
    unique_plates: string[];
    frames_with_detections: number;
    most_frequent_plates: Array<{
      plate: string;
      count: number;
      avg_confidence: number;
    }>;
    average_confidence: number;
  };
  timeline_summary: Array<{
    timestamp: number;
    frame_number: number;
    detection_count: number;
    plates_detected: string[];
    max_confidence: number;
  }>;
  detailed_detections?: VideoDetection[];
  processed_video_url?: string;
  message: string;
  error?: string;
}

export interface VideoConfig {
  frame_sampling_rate: number;
  min_detection_confidence: number;
  quality_threshold: number;
  max_video_duration: number;
}

interface UseVideoPatentDetectionOptions {
  config?: Partial<VideoConfig>;
  summary_only?: boolean;
}

export function useVideoPatentDetection() {
  const [isProcessing, setIsProcessing] = useState(false);
  const [result, setResult] = useState<VideoProcessingResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [progress, setProgress] = useState<string>('');

  const processVideoFromFile = async (
    file: File, 
    options: UseVideoPatentDetectionOptions = {}
  ) => {
    setIsProcessing(true);
    setError(null);
    setResult(null);
    setProgress('Preparando archivo...');

    try {
      setProgress('Enviando video al servidor...');

      // Construir URL con parámetros de configuración
      const url = new URL(API_ENDPOINTS.detectVideo);
      
      // Agregar configuración como query parameters
      if (options.config) {
        if (options.config.frame_sampling_rate !== undefined) {
          url.searchParams.append('frame_sampling_rate', options.config.frame_sampling_rate.toString());
        }
        if (options.config.min_detection_confidence !== undefined) {
          url.searchParams.append('min_detection_confidence', options.config.min_detection_confidence.toString());
        }
        if (options.config.quality_threshold !== undefined) {
          url.searchParams.append('quality_threshold', options.config.quality_threshold.toString());
        }
        if (options.config.max_video_duration !== undefined) {
          url.searchParams.append('max_video_duration', options.config.max_video_duration.toString());
        }
      }
      
      // Agregar summary_only
      if (options.summary_only !== undefined) {
        url.searchParams.append('summary_only', options.summary_only.toString());
      }

      console.log('🎬 Enviando video con configuración:', {
        filename: file.name,
        size: file.size,
        type: file.type,
        config: options.config,
        summary_only: options.summary_only,
        url: url.toString()
      });

      // Enviar archivo binario con parámetros en la URL
      const response = await fetch(url.toString(), {
        method: 'POST',
        headers: {
          'Content-Type': file.type,
        },
        body: file,
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || `HTTP error! status: ${response.status}`);
      }

      if (!data.success) {
        throw new Error(data.error || 'Error en el procesamiento');
      }

      console.log('✅ Video procesado exitosamente:', data);
      setResult(data);
      setProgress('');
      
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Error desconocido';
      console.error('❌ Error procesando video:', err);
      setError(errorMessage);
      setProgress('');
    } finally {
      setIsProcessing(false);
    }
  };

  const processVideoFromUrl = async (
    videoUrl: string,
    options: UseVideoPatentDetectionOptions = {}
  ) => {
    setIsProcessing(true);
    setError(null);
    setResult(null);
    setProgress('Preparando URL...');

    try {
      const requestBody = {
        video_url: videoUrl,
        summary_only: options.summary_only ?? true,
        config: options.config || {}
      };

      console.log('🎬 Procesando video desde URL con configuración:', requestBody);

      setProgress('Procesando video...');

      const response = await fetch(API_ENDPOINTS.detectVideo, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(requestBody),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || `HTTP error! status: ${response.status}`);
      }

      if (!data.success) {
        throw new Error(data.error || 'Error en el procesamiento');
      }

      console.log('✅ Video procesado exitosamente:', data);
      setResult(data);
      setProgress('');
      
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Error desconocido';
      console.error('❌ Error procesando video:', err);
      setError(errorMessage);
      setProgress('');
    } finally {
      setIsProcessing(false);
    }
  };

  const getVideoInfo = async (videoUrl: string) => {
    try {
      const response = await fetch(API_ENDPOINTS.videoInfo, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ video_url: videoUrl }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || `HTTP error! status: ${response.status}`);
      }

      return data;
    } catch (err) {
      throw new Error(err instanceof Error ? err.message : 'Error obteniendo info del video');
    }
  };

  const reset = () => {
    setResult(null);
    setError(null);
    setProgress('');
    setIsProcessing(false);
  };

  return {
    processVideoFromFile,
    processVideoFromUrl,
    getVideoInfo,
    isProcessing,
    result,
    error,
    progress,
    reset,
  };
}