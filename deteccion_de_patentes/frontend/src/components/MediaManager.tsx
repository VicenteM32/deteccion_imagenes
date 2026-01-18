import { useState, useEffect } from 'react';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
  DropdownMenuSeparator,
} from "@/components/ui/dropdown-menu";
import { 
    MoreHorizontal, 
    Video, 
    Image as ImageIcon, 
    Trash2, 
    Eye, 
    RefreshCw,
    FileText,
    Loader2,
    AlertCircle,
    CheckCircle,
    Upload
} from 'lucide-react';
import { Link } from 'wouter';
import { format } from 'date-fns';
import { es } from 'date-fns/locale';

export type MediaFile = {
  id: string;
  name: string;
  type: 'video' | 'image';
  uploadDate: string;
  status: 'completed' | 'processing' | 'failed' | 'pending';
  thumbnailUrl?: string;
  duration?: string;
  detections?: number;
  error?: string;
};

// Nota: Estos son datos de ejemplo. Deberás reemplazarlos con una llamada a tu backend.
const mockMediaFiles: MediaFile[] = [
  {
    id: '1',
    name: 'video_patentes_01.mp4',
    type: 'video',
    uploadDate: '2025-09-28T10:00:00Z',
    status: 'completed',
    thumbnailUrl: 'https://placehold.co/100x60/E2E8F0/4A5568?text=Video',
    duration: '02:35',
    detections: 15,
  },
  {
    id: '2',
    name: 'imagen_frontal_auto.jpg',
    type: 'image',
    uploadDate: '2025-09-28T09:30:00Z',
    status: 'completed',
    thumbnailUrl: 'https://placehold.co/100x60/E2E8F0/4A5568?text=Imagen',
    detections: 1,
  },
  {
    id: '3',
    name: 'trafico_ciudad.mov',
    type: 'video',
    uploadDate: '2025-09-27T15:00:00Z',
    status: 'processing',
    thumbnailUrl: 'https://placehold.co/100x60/E2E8F0/4A5568?text=Video',
  },
  {
    id: '4',
    name: 'error_de_carga.webm',
    type: 'video',
    uploadDate: '2025-09-27T14:00:00Z',
    status: 'failed',
    thumbnailUrl: 'https://placehold.co/100x60/E2E8F0/4A5568?text=Video',
    error: 'El formato de video no es compatible.',
  },
  {
    id: '5',
    name: 'foto_patente_cerca.png',
    type: 'image',
    uploadDate: '2025-09-26T11:00:00Z',
    status: 'completed',
    thumbnailUrl: 'https://placehold.co/100x60/E2E8F0/4A5568?text=Imagen',
    detections: 1,
  },
  {
    id: '6',
    name: 'video_largo_procesando.mp4',
    type: 'video',
    uploadDate: '2025-09-26T10:00:00Z',
    status: 'pending',
    thumbnailUrl: 'https://placehold.co/100x60/E2E8F0/4A5568?text=Video',
  },
];

const StatusBadge = ({ status }: { status: MediaFile['status'] }) => {
  switch (status) {
    case 'completed':
      return <Badge variant="default" className="bg-green-100 text-green-800"><CheckCircle className="mr-1 h-3 w-3" />Completado</Badge>;
    case 'processing':
      return <Badge variant="secondary" className="bg-blue-100 text-blue-800"><Loader2 className="mr-1 h-3 w-3 animate-spin" />Procesando</Badge>;
    case 'failed':
      return <Badge variant="destructive"><AlertCircle className="mr-1 h-3 w-3" />Fallido</Badge>;
    case 'pending':
      return <Badge variant="outline">Pendiente</Badge>;
    default:
      return <Badge variant="outline">Desconocido</Badge>;
  }
};

const FileIcon = ({ type }: { type: MediaFile['type'] }) => {
  if (type === 'video') {
    return <Video className="h-5 w-5 text-gray-500" />;
  }
  return <ImageIcon className="h-5 w-5 text-gray-500" />;
};

export function MediaManager() {
  const [files, setFiles] = useState<MediaFile[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Simula la carga de datos desde una API
    setLoading(true);
    const timer = setTimeout(() => {
      setFiles(mockMediaFiles);
      setLoading(false);
    }, 1000);
    return () => clearTimeout(timer);
  }, []);

  const handleDelete = (id: string) => {
    // Lógica para eliminar un archivo
    setFiles(files.filter(file => file.id !== id));
    // Aquí iría la llamada a la API para eliminar el archivo
  };

  const handleReprocess = (id: string) => {
    // Lógica para reprocesar un archivo
    console.log(`Reprocesando archivo ${id}`);
    // Aquí iría la llamada a la API
  };

  return (
    <div className="max-w-7xl mx-auto p-4 sm:p-6 space-y-6">
      <div className="bg-white rounded-lg shadow-lg p-6">
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center mb-6">
          <h2 className="text-2xl font-bold text-gray-800 mb-4 sm:mb-0 flex items-center">
            <FileText className="mr-3 text-blue-600" />
            Gestión de Archivos
          </h2>
          <Link href="/upload-media">
            <Button>
              <Upload className="mr-2 h-4 w-4" />
              Subir Nuevo Archivo
            </Button>
          </Link>
        </div>

        {loading ? (
          <div className="flex justify-center items-center h-64">
            <Loader2 className="h-8 w-8 animate-spin text-blue-600" />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead className="w-[120px]">Preview</TableHead>
                  <TableHead>Nombre</TableHead>
                  <TableHead>Estado</TableHead>
                  <TableHead>Detecciones</TableHead>
                  <TableHead>Fecha de Subida</TableHead>
                  <TableHead className="text-right">Acciones</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {files.map((file) => (
                  <TableRow key={file.id}>
                    <TableCell>
                      <div className="w-24 h-14 bg-gray-100 rounded-md flex items-center justify-center">
                        {file.thumbnailUrl ? (
                          <img src={file.thumbnailUrl} alt={file.name} className="w-full h-full object-cover rounded-md" />
                        ) : (
                          <FileIcon type={file.type} />
                        )}
                      </div>
                    </TableCell>
                    <TableCell className="font-medium">
                      <div className="flex items-center">
                        <FileIcon type={file.type} />
                        <span className="ml-2">{file.name}</span>
                      </div>
                      {file.duration && <div className="text-xs text-gray-500 ml-7">Duración: {file.duration}</div>}
                    </TableCell>
                    <TableCell>
                      <StatusBadge status={file.status} />
                      {file.status === 'failed' && file.error && (
                        <p className="text-xs text-red-500 mt-1 max-w-xs" title={file.error}>
                          {file.error}
                        </p>
                      )}
                    </TableCell>
                    <TableCell className="text-center">
                      {file.detections ?? '-'}
                    </TableCell>
                    <TableCell>
                      {/* Si no tienes date-fns instalado, ejecuta: npm install date-fns */}
                      {format(new Date(file.uploadDate), "d 'de' LLLL 'de' yyyy, HH:mm", { locale: es })}
                    </TableCell>
                    <TableCell className="text-right">
                      <DropdownMenu>
                        <DropdownMenuTrigger asChild>
                          <Button variant="ghost" className="h-8 w-8 p-0">
                            <span className="sr-only">Abrir menú</span>
                            <MoreHorizontal className="h-4 w-4" />
                          </Button>
                        </DropdownMenuTrigger>
                        <DropdownMenuContent align="end">
                          <DropdownMenuItem disabled={file.status !== 'completed'}>
                            <Eye className="mr-2 h-4 w-4" />
                            Ver Resultados
                          </DropdownMenuItem>
                          <DropdownMenuItem onClick={() => handleReprocess(file.id)} disabled={file.status === 'processing'}>
                            <RefreshCw className="mr-2 h-4 w-4" />
                            Reprocesar
                          </DropdownMenuItem>
                          <DropdownMenuSeparator />
                          <DropdownMenuItem className="text-red-600" onClick={() => handleDelete(file.id)}>
                            <Trash2 className="mr-2 h-4 w-4" />
                            Eliminar
                          </DropdownMenuItem>
                        </DropdownMenuContent>
                      </DropdownMenu>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        )}
        {files.length === 0 && !loading && (
            <div className="text-center py-16">
                <FileText className="mx-auto h-12 w-12 text-gray-400" />
                <h3 className="mt-2 text-sm font-medium text-gray-900">No hay archivos</h3>
                <p className="mt-1 text-sm text-gray-500">Sube tu primer archivo para empezar a detectar patentes.</p>
            </div>
        )}
      </div>
    </div>
  );
}
