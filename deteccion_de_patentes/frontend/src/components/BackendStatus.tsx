// src/components/BackendStatus.tsx
import { useEffect, useState } from "react";
import { API_ENDPOINTS, BASE_URL } from "../config/firebase";
import { X } from "lucide-react"; // 1. Importar el ícono de cierre

interface BackendStatusData {
  message?: string;
  detector_status?: string;
  timestamp?: number;
  error?: string;
}

interface BackendStatusProps {
  onClose: () => void; // 2. Añadir la prop onClose
}

export function BackendStatus({ onClose }: BackendStatusProps) {
  const [status, setStatus] = useState<string>("Conectando...");
  const [isError, setIsError] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [detectorStatus, setDetectorStatus] = useState<string>("");

  useEffect(() => {
    const checkBackendStatus = async () => {
      setIsLoading(true);
      try {
        console.log("🔍 Verificando estado del backend en:", API_ENDPOINTS.ping);
        
        const response = await fetch(API_ENDPOINTS.ping, {
          method: 'GET',
          headers: {
            'Accept': 'application/json',
          },
        });

        if (!response.ok) {
          throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }

        const data: BackendStatusData = await response.json();
        
        console.log("✅ Respuesta del backend:", data);
        
        setStatus(data.message || "Backend activo");
        setDetectorStatus(data.detector_status || "");
        setIsError(false);
        
      } catch (error) {
        console.error("❌ Error conectando al backend:", error);
        setStatus(`Error: ${error instanceof Error ? error.message : 'Desconocido'}`);
        setDetectorStatus("");
        setIsError(true);
      } finally {
        setIsLoading(false);
      }
    };

    checkBackendStatus();
    
    // Verificar cada 30 segundos
    const interval = setInterval(checkBackendStatus, 30000);
    
    return () => clearInterval(interval);
  }, []);

  // No renderizar nada si está en estado de carga inicial
  if (isLoading) {
    return null;
  }

  return (
    <div className={`
      relative mx-4 my-4 p-3 rounded-lg border-2 font-medium shadow-sm transition-all duration-200
      ${isError 
        ? 'bg-red-50 border-red-300 text-red-800' 
        : 'bg-green-50 border-green-300 text-green-800'
      }
    `}>
      {/* 3. Botón de cierre */}
      <button
        onClick={onClose}
        className="absolute top-2 right-2 p-1 rounded-full text-gray-500 hover:bg-gray-200 transition-colors"
        aria-label="Cerrar"
      >
        <X size={16} />
      </button>

      <div className="flex items-center space-x-2">
        <div className={`w-2 h-2 rounded-full ${isError ? 'bg-red-500' : 'bg-green-500'}`}></div>
        <span className="font-bold">Backend:</span>
        <span className={isError ? 'text-red-600' : 'text-green-600'}>
          {status}
        </span>
      </div>
      
      {detectorStatus && (
        <div className="text-sm mt-1 text-green-700">
          <span className="font-medium">Detector:</span> {detectorStatus}
        </div>
      )}
      
      <div className="text-xs text-gray-600 mt-1">
        <span className="font-medium">Endpoint:</span> {BASE_URL}
      </div>
      
      {isError && (
        <div className="text-xs text-red-600 mt-2">
          <details>
            <summary className="cursor-pointer hover:text-red-700">
              💡 Posibles soluciones
            </summary>
            <ul className="mt-1 ml-4 space-y-1">
              <li>• Verifica que Firebase Functions esté ejecutándose</li>
              <li>• Para desarrollo: <code>firebase emulators:start</code></li>
              <li>• Revisa la configuración en firebase.json</li>
              <li>• Verifica que el proyecto Firebase sea el correcto</li>
            </ul>
          </details>
        </div>
      )}
    </div>
  );
}