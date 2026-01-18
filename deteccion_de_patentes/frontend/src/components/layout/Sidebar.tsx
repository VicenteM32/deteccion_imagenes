import { Link, useLocation } from "wouter";
import { FileText, Upload, Menu, Car, Scan } from "lucide-react";
import { cn } from "@/lib/utils";
import { useState } from "react";

const isMobile = false;

interface SidebarProps {
  className?: string;
}

export function Sidebar({ className }: SidebarProps) {
  const [location] = useLocation();
  const [isOpen, setIsOpen] = useState(false);

  const toggleSidebar = () => setIsOpen(!isOpen);
  const closeSidebar = () => { if (isMobile) setIsOpen(false); };

  const sidebarClassName = cn(
    "w-64 bg-white shadow-md flex-shrink-0 transition-transform duration-300 h-full flex flex-col",
    isMobile && !isOpen && "-translate-x-full fixed z-40",
    isMobile && isOpen && "fixed z-40",
    !isMobile && "relative",
    className
  );

  return (
    <>
      {isMobile && (
        <button
          onClick={toggleSidebar}
          className="md:hidden fixed z-50 top-4 left-4 p-2 rounded-md bg-white shadow-md text-gray-700"
          aria-label="Toggle sidebar"
        >
          <Menu size={24} />
        </button>
      )}

      <aside className={sidebarClassName}>
        <div className="h-full flex flex-col">
          {/* Logo/Header */}
          {/* <div className="px-4 py-6 border-b border-gray-200">
            <div className="flex items-center">
              <Car className="h-8 w-8 text-blue-600 mr-3" />
              <div>
                <h2 className="text-lg font-bold text-gray-900">PatentDetector</h2>
                <p className="text-xs text-gray-500">MVP v2.0</p>
              </div>
            </div>
          </div> */}
          

          <nav className="flex-1 px-2 py-4">
            <div className="space-y-1">
              {/* Página principal - Detector */}
              
              <Link
                href="/"
                onClick={closeSidebar}
                className={cn(
                  "group flex items-center px-2 py-2 text-sm font-medium rounded-md",
                  location === "/" || location === "/detector"
                    ? "bg-blue-50 text-blue-700 border-r-2 border-blue-700"
                    : "text-gray-700 hover:bg-gray-50 hover:text-gray-900"
                )}
              >
                <Scan className="mr-3 h-5 w-5" />
                Detector de Patentes
              </Link>

              {/* Separador */}
              <div className="py-2">
                <div className="border-t border-gray-200"></div>
              </div>
              
              {/* Otras páginas - temporalmente deshabilitadas pero accesibles */}
              <Link
                href="/media-list"
                onClick={closeSidebar}
                className={cn(
                  "group flex items-center px-2 py-2 text-sm font-medium rounded-md",
                  location === "/media-list"
                    ? "bg-blue-50 text-blue-700 border-r-2 border-blue-700"
                    : "text-gray-600 hover:bg-gray-50 hover:text-gray-800"
                )}
              >
                <FileText className="mr-3 h-5 w-5" />
                <div className="flex-1">
                  <span>Gestión de Archivos</span>
                  <div className="text-xs text-gray-400">En desarrollo</div>
                </div>
              </Link>

              <Link
                href="/upload-media"
                onClick={closeSidebar}
                className={cn(
                  "group flex items-center px-2 py-2 text-sm font-medium rounded-md",
                  location === "/upload-media"
                    ? "bg-blue-50 text-blue-700 border-r-2 border-blue-700"
                    : "text-gray-600 hover:bg-gray-50 hover:text-gray-800"
                )}
              >
                <Upload className="mr-3 h-5 w-5" />
                <div className="flex-1">
                  <span>Subir Archivos</span>
                  <div className="text-xs text-gray-400">En desarrollo</div>
                </div>
              </Link>
            </div>
          </nav>

        </div>
      </aside>

      {isMobile && isOpen && (
        <div
          className="fixed inset-0 bg-black bg-opacity-50 z-30"
          onClick={closeSidebar}
        />
      )}
    </>
  );
}