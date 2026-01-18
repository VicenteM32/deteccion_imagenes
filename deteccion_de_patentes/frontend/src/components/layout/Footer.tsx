// src/components/layout/Footer.tsx

export function Footer() {
  const currentYear = new Date().getFullYear();

  return (
    <footer className="bg-white border-t border-gray-200 px-4 sm:px-6 lg:px-8 mt-auto">
      <div className="py-4 text-center text-xs text-gray-500">
        <div className="flex flex-col sm:flex-row justify-center items-center gap-x-4 gap-y-2">
          <span>🔥 Firebase Functions & 🧠 YOLO + OpenCV</span>
          <span className="hidden sm:inline">|</span>
          <span>
            Una plataforma de <strong>Digitala</strong>
          </span>
          <span className="hidden sm:inline">|</span>
          <span>
            Construyendo tecnología desde la Isla Grande de Chiloé
          </span>
        </div>
        <p className="mt-3">
          &copy; {currentYear} Detector de Patentes. Todos los derechos reservados.
        </p>
      </div>
    </footer>
  );
}
