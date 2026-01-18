// src/config/firebase.ts

// URLs de Firebase Functions
export const FIREBASE_CONFIG = {
  // Para desarrollo local (Firebase Emulator)
  //LOCAL_BASE_URL: "http://127.0.0.1:5001/digitala-spa/us-central1",
  LOCAL_BASE_URL: import.meta.env.VITE_FIREBASE_FUNCTIONS_URL_LOCAL,
  
  // Para producción
  //PRODUCTION_BASE_URL: "https://us-central1-digitala-spa.cloudfunctions.net",
  PRODUCTION_BASE_URL: import.meta.env.VITE_FIREBASE_FUNCTIONS_URL_PROD,
  
  // Determinar si estamos en desarrollo o producción
  isDevelopment: import.meta.env.DEV,
};

// URL base según el entorno
export const BASE_URL = FIREBASE_CONFIG.isDevelopment 
  ? FIREBASE_CONFIG.LOCAL_BASE_URL 
  : FIREBASE_CONFIG.PRODUCTION_BASE_URL;

// Endpoints disponibles
export const API_ENDPOINTS = {
  ping: `${BASE_URL}/ping_api`,
  health: `${BASE_URL}/health_api`, 
  test: `${BASE_URL}/test_api`,
  detectPatents: `${BASE_URL}/detect_patents_api`,
  detectVideo: `${BASE_URL}/detect_patents_video_api`,
  videoInfo: `${BASE_URL}/video_info_api`,
  info: `${BASE_URL}/info_api`,
};

// Función helper para hacer peticiones a Firebase Functions
export const fetchFromFirebase = async (
  endpoint: string, 
  options?: RequestInit
): Promise<Response> => {
  const defaultOptions: RequestInit = {
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
    ...options,
  };

  try {
    const response = await fetch(endpoint, defaultOptions);
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    
    return response;
  } catch (error) {
    console.error('Error in fetchFromFirebase:', error);
    throw error;
  }
};

// Función específica para detectar patentes
export const detectPatentsAPI = async (
  imageFile: File,
  options: {
    blurAll?: boolean;
    returnImage?: boolean;
  } = {}
): Promise<any> => {
  try {
    // Modo 1: Enviar imagen como binario (más eficiente)
    const response = await fetch(API_ENDPOINTS.detectPatents, {
      method: 'POST',
      headers: {
        'Content-Type': imageFile.type,
      },
      body: imageFile,
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    return await response.json();
  } catch (error) {
    console.error('Error detecting patents:', error);
    throw error;
  }
};

// Función para detectar patentes desde URL
export const detectPatentsFromURL = async (
  imageUrl: string,
  options: {
    blurAll?: boolean;
    returnImage?: boolean;
  } = {}
): Promise<any> => {
  try {
    const response = await fetchFromFirebase(API_ENDPOINTS.detectPatents, {
      method: 'POST',
      body: JSON.stringify({
        image_url: imageUrl,
        blur_all: options.blurAll || false,
        return_image: options.returnImage || false,
      }),
    });

    return await response.json();
  } catch (error) {
    console.error('Error detecting patents from URL:', error);
    throw error;
  }
};