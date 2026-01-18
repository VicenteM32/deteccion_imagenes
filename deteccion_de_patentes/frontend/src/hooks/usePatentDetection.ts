// src/hooks/usePatentDetection.ts
import { useMutation } from "@tanstack/react-query";
import { detectPatentsAPI, detectPatentsFromURL } from "../config/firebase";

export interface Detection {
  id: number;
  bbox: {
    x: number;
    y: number;
    width: number;
    height: number;
  };
  confidence: number;
  text: string;
  is_valid_license: boolean;
  pattern_matched: string;
}

export interface PatentDetectionResponse {
  success: boolean;
  total_detections: number;
  valid_license_plates: number;
  message: string;
  filename: string;
  image_size: {
    width: number;
    height: number;
  };
  detections: Detection[];
  processed_image_base64?: string;
}

export interface PatentDetectionOptions {
  blurAll?: boolean;
  returnImage?: boolean;
}

export function usePatentDetection() {
  // Mutación para detectar desde archivo
  const detectFromFileMutation = useMutation({
    mutationFn: async ({
      file,
      options = {}
    }: {
      file: File;
      options?: PatentDetectionOptions;
    }): Promise<PatentDetectionResponse> => {
      return await detectPatentsAPI(file, options);
    },
    onSuccess: (data) => {
      console.log("✅ Detección completada:", data);
    },
    onError: (error) => {
      console.error("❌ Error en detección:", error);
    },
  });

  // Mutación para detectar desde URL
  const detectFromUrlMutation = useMutation({
    mutationFn: async ({
      imageUrl,
      options = {}
    }: {
      imageUrl: string;
      options?: PatentDetectionOptions;
    }): Promise<PatentDetectionResponse> => {
      return await detectPatentsFromURL(imageUrl, options);
    },
    onSuccess: (data) => {
      console.log("✅ Detección desde URL completada:", data);
    },
    onError: (error) => {
      console.error("❌ Error en detección desde URL:", error);
    },
  });

  return {
    // Funciones de detección
    detectFromFile: detectFromFileMutation.mutate,
    detectFromUrl: detectFromUrlMutation.mutate,
    
    // Estados
    isDetecting: detectFromFileMutation.isPending || detectFromUrlMutation.isPending,
    
    // Datos de respuesta
    detectionData: detectFromFileMutation.data || detectFromUrlMutation.data,
    
    // Errores
    error: detectFromFileMutation.error || detectFromUrlMutation.error,
    
    // Estados específicos
    fileDetection: {
      isLoading: detectFromFileMutation.isPending,
      data: detectFromFileMutation.data,
      error: detectFromFileMutation.error,
      isSuccess: detectFromFileMutation.isSuccess,
      isError: detectFromFileMutation.isError,
    },
    
    urlDetection: {
      isLoading: detectFromUrlMutation.isPending,
      data: detectFromUrlMutation.data,
      error: detectFromUrlMutation.error,
      isSuccess: detectFromUrlMutation.isSuccess,
      isError: detectFromUrlMutation.isError,
    },
    
    // Reset function
    reset: () => {
      detectFromFileMutation.reset();
      detectFromUrlMutation.reset();
    },
  };
}

// Hook para verificar el estado del backend
export function useBackendHealth() {
  return useMutation({
    mutationFn: async () => {
      const response = await fetch("https://us-central1-digitala-spa.cloudfunctions.net/health_api");
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      return await response.json();
    },
  });
}