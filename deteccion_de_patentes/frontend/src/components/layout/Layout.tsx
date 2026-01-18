import { ReactNode } from "react";
import { Header } from "./Header";
import { Sidebar } from "./Sidebar";
import { Footer } from "./Footer"; // 1. Importar el nuevo Footer
import { useLocation } from "wouter";

interface LayoutProps {
  children: ReactNode;
}

export function Layout({ children }: LayoutProps) {
  const [location] = useLocation();

  // La página de login no usa el layout principal (Header/Sidebar)
  if (location === "/login") {
    return <>{children}</>;
  }

  // Layout para usuarios autenticados
  return (
    <div className="h-screen w-full flex flex-col bg-gray-50">
      <Header />
      <div className="flex flex-1 overflow-hidden">
        <Sidebar />
        <main className="flex-1 flex flex-col overflow-y-auto">
          <div className="p-4 sm:p-6 lg:p-8 flex-grow">{children}</div>
          <Footer />
        </main>
      </div>
    </div>
  );
}