// src/App.tsx (Actualizado con soporte para video)
import { Switch, Route } from "wouter";
import { useState } from "react"; // 1. Importar useState
import { queryClient } from "./lib/queryClient";
import { QueryClientProvider } from "@tanstack/react-query";
import { Toaster } from "./components/ui/toaster";
import { Layout } from "./components/layout/Layout";
import Login from "./pages/login";
import MediaList from "./pages/media-list";
import UploadMedia from "./pages/upload-media";
import NotFound from "./pages/not-found";
import { BackendStatus } from "./components/BackendStatus";
import { PatentDetector } from "./components/PatentDetector";
import { VideoPatentDetector } from "./components/VideoPatentDetector";
import { PrivateRoute } from "./components/PrivateRoute";
import { AuthProvider } from "./context/auth-context";

// Página principal con navegación entre detectores
function HomePage() {
  return (
    <div className="space-y-6">
      <div className="text-center py-8">
        <h1 className="text-4xl font-bold text-gray-800 mb-4">
          🚗 Detector de Patentes MVP
        </h1>
        <p className="text-lg text-gray-600 max-w-2xl mx-auto mb-6">
          Sistema inteligente de detección y reconocimiento de placas patentes usando 
          inteligencia artificial con Firebase Functions y YOLO.
        </p>
        
        {/* Navegación entre detectores */}
        <div className="flex justify-center gap-4 mb-8">
          <a 
            href="/detector-imagen"
            className="bg-blue-600 text-white px-6 py-3 rounded-lg hover:bg-blue-700 transition-colors flex items-center"
          >
            📷 Detector de Imágenes
          </a>
          <a 
            href="/detector-video"
            className="bg-purple-600 text-white px-6 py-3 rounded-lg hover:bg-purple-700 transition-colors flex items-center"
          >
            🎬 Detector de Videos
          </a>
        </div>
      </div>
      
      {/* Mostrar detector de imágenes por defecto */}
      {/* <PatentDetector /> */}
    </div>
  );
}

function Router() {
  return (
    <Switch>
      {/* Ruta Pública */}
      <Route path="/login" component={Login} />
      
      {/* Rutas Privadas */}
      <PrivateRoute path="/">
        <HomePage />
      </PrivateRoute>
      <PrivateRoute path="/detector-imagen">
        <PatentDetector />
      </PrivateRoute>
      <PrivateRoute path="/detector-video">
        <VideoPatentDetector />
      </PrivateRoute>
      <PrivateRoute path="/media-list">
        <MediaList />
      </PrivateRoute>
      <PrivateRoute path="/upload-media">
        <UploadMedia />
      </PrivateRoute>
      
      {/* Ruta de fallback */}
      <Route component={NotFound} />
    </Switch>
  );
}

function App() {
  const [isBackendStatusVisible, setIsBackendStatusVisible] = useState(true); // 2. Estado de visibilidad

  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        {/* 3. Renderizado condicional y pasar la función onClose */}
        {isBackendStatusVisible && (
          <BackendStatus onClose={() => setIsBackendStatusVisible(false)} />
        )}
        
        <Layout>
          <Router />
        </Layout>
        
        <Toaster />
      </AuthProvider>
    </QueryClientProvider>
  );
}

export default App;