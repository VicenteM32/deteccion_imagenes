import { User as UserIcon, LogOut, Settings, Car, Camera, Video } from "lucide-react";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Link } from "wouter";
import { useAuth } from "@/context/auth-context"; // 1. Importar el hook de autenticación

export function Header() {
  const { user, logout } = useAuth(); // 2. Usar el contexto para obtener el usuario y la función de logout

  // Si no hay usuario (aún cargando o no logueado), no mostrar nada o un loader
  if (!user) {
    return (
      <header className="bg-white shadow-sm z-10 border-b border-gray-200">
        <div className="max-w-full mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between h-16">
            {/* Aquí podrías poner un logo o un loader simple */}
          </div>
        </div>
      </header>
    );
  }

  const userInitials = user?.displayName
    ? user.displayName
      .split(" ")
      .map((name: string) => name[0])
      .join("")
      .toUpperCase()
    : user?.email
      ? user.email[0].toUpperCase()
      : "U"; // Cambiado a 'U' de Usuario por defecto

  const handleLogout = async () => {
    try {
      await logout();
      // La redirección se maneja automáticamente en el PrivateRoute
    } catch (error) {
      console.error("Error al cerrar sesión:", error);
      alert("Hubo un problema al cerrar sesión. Inténtalo de nuevo.");
    }
  };

  return (
    <header className="bg-white shadow-sm z-10 border-b border-gray-200">
      <div className="max-w-full mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between h-16">
          {/* Logo/Título */}
          <div className="flex items-center gap-6">
            <Link href="/" className="flex items-center gap-2 hover:opacity-80 transition-opacity">
              <Car className="text-blue-600 h-8 w-8" />
              <div>
                <h1 className="text-xl font-bold text-gray-900">Detector de Patentes</h1>
                <div className="text-xs text-gray-500 -mt-1">MVP v3.0 - Imagen y Videos</div>
              </div>
            </Link>

            {/* Navegación principal */}
            {/* <nav className="hidden md:flex items-center space-x-1">
              <Link href="/detector-imagen">
                <button 
                  className={`flex items-center px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                    isActive('/detector-imagen') || location === '/'
                      ? 'bg-blue-100 text-blue-700 border border-blue-200' 
                      : 'text-gray-600 hover:text-gray-900 hover:bg-gray-50'
                  }`}
                >
                  <Camera className="mr-2 h-4 w-4" />
                  Imágenes
                </button>
              </Link>
              
              <Link href="/detector-video">
                <button 
                  className={`flex items-center px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                    isActive('/detector-video')
                      ? 'bg-purple-100 text-purple-700 border border-purple-200' 
                      : 'text-gray-600 hover:text-gray-900 hover:bg-gray-50'
                  }`}
                >
                  <Video className="mr-2 h-4 w-4" />
                  Videos
                </button>
              </Link>
            </nav> */}
          </div>

          {/* Usuario */}
          <div className="ml-4 flex items-center md:ml-6">
            {/* Navegación móvil */}
            <div className="md:hidden mr-4">
              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <button className="p-2 rounded-lg text-gray-600 hover:text-gray-900 hover:bg-gray-50">
                    <Car className="h-5 w-5" />
                  </button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end" className="w-48">
                  <DropdownMenuItem asChild>
                    <Link href="/detector-imagen" className="cursor-pointer w-full">
                      <Camera className="mr-2 h-4 w-4" />
                      <span>Detector de Imágenes</span>
                    </Link>
                  </DropdownMenuItem>
                  <DropdownMenuItem asChild>
                    <Link href="/detector-video" className="cursor-pointer w-full">
                      <Video className="mr-2 h-4 w-4" />
                      <span>Detector de Videos</span>
                    </Link>
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>
            </div>

            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <button className="max-w-xs bg-white flex items-center text-sm rounded-full focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 border border-gray-200 hover:border-gray-300 transition-colors p-1">
                  <span className="sr-only">Abrir menú de usuario</span>
                  <Avatar className="h-8 w-8">
                    <AvatarImage src={user.photoURL || undefined} alt="User" />
                    <AvatarFallback className="bg-blue-600 text-white">{userInitials}</AvatarFallback>
                  </Avatar>
                  <span className="ml-3 mr-2 text-gray-700 font-medium hidden sm:block">
                    {user.displayName || user.email?.split("@")[0] || "Usuario"}
                  </span>
                </button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-48">
                <div className="px-3 py-2 border-b border-gray-100">
                  <p className="text-sm font-medium text-gray-900">
                    {user.displayName || "Usuario"}
                  </p>
                  <p className="text-xs text-gray-500">{user.email}</p>
                </div>
                
                <DropdownMenuItem className="cursor-pointer">
                  <UserIcon className="mr-2 h-4 w-4" />
                  <span>Mi perfil</span>
                </DropdownMenuItem>
                <DropdownMenuItem className="cursor-pointer">
                  <Settings className="mr-2 h-4 w-4" />
                  <span>Configuración</span>
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                <DropdownMenuItem
                  className="cursor-pointer text-red-600 hover:text-red-700 hover:bg-red-50"
                  onClick={handleLogout} // 3. Llamar a la función handleLogout
                >
                  <LogOut className="mr-2 h-4 w-4" />
                  <span>Cerrar sesión</span>
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </div>
      </div>
    </header>
  );
}