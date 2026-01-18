const ENV_URL = import.meta.env.VITE_MEDIA_BACKEND_URL;

export const MEDIA_BACKEND_BASE_URL = ENV_URL && ENV_URL.trim().length > 0
  ? ENV_URL.replace(/\/$/, '')
  : 'http://127.0.0.1:5000';

export const MEDIA_ENDPOINTS = {
  list: `${MEDIA_BACKEND_BASE_URL}/media`,
  file: (filename: string) => `${MEDIA_BACKEND_BASE_URL}/media/${encodeURIComponent(filename)}`,
  detectFromMedia: (filename: string) => `${MEDIA_BACKEND_BASE_URL}/detect_from_media/${encodeURIComponent(filename)}`,
  processedResult: (path: string) => `${MEDIA_BACKEND_BASE_URL}${path}`,
};
