import { useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Upload, X, FileVideo2, FileImage, CheckCircle2, AlertCircle, Loader2 } from "lucide-react";
import { cn } from "@/lib/utils";

const MAX_FILE_SIZE = 50 * 1024 * 1024; // 50MB
const ACCEPTED_TYPES = [
  "image/png", "image/jpeg", "image/jpg", "image/webp", "image/gif",
  "video/mp4", "video/quicktime", "video/x-msvideo", "video/mpeg", "video/webm"
];
const ACCEPTED_LABEL = ".png, .jpg, .jpeg, .webp, .gif, .mp4, .mov, .avi, .mpeg, .webm";

const uploadSchema = z.object({
  files: z
    .instanceof(FileList)
    .refine((files) => files.length > 0, "Debes subir al menos un archivo")
    .refine(
      (files) => Array.from(files).every(f => ACCEPTED_TYPES.includes(f.type)),
      "Solo se permiten imágenes y videos soportados"
    )
    .refine(
      (files) => Array.from(files).every(f => f.size <= MAX_FILE_SIZE),
      `Cada archivo debe pesar máximo ${MAX_FILE_SIZE / (1024 * 1024)}MB`
    ),
});

type UploadFormValues = z.infer<typeof uploadSchema>;

type PreviewFile = {
  type: "image" | "video";
  url: string;
  name: string;
  size: number;
};

export default function UploadMedia() {
  const [previews, setPreviews] = useState<PreviewFile[]>([]);
  const [uploadSuccess, setUploadSuccess] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [dragActive, setDragActive] = useState(false);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
    watch,
    clearErrors
  } = useForm<UploadFormValues>({
    resolver: zodResolver(uploadSchema),
    mode: "onChange"
  });

  const watchFiles = watch("files");

  // Formato de tamaño de archivo
  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
  };

  // Previsualización múltiple mejorada
  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (!files || !files.length) {
      setPreviews([]);
      return;
    }
    const arr: PreviewFile[] = [];
    Array.from(files).forEach(file => {
      if (file.type.startsWith("image/")) {
        const reader = new FileReader();
        reader.onload = () => {
          arr.push({ 
            type: "image", 
            url: reader.result as string, 
            name: file.name,
            size: file.size 
          });
          if (arr.length === files.length) setPreviews([...arr]);
        };
        reader.readAsDataURL(file);
      } else if (file.type.startsWith("video/")) {
        arr.push({ 
          type: "video", 
          url: URL.createObjectURL(file), 
          name: file.name,
          size: file.size 
        });
        if (arr.length === files.length) setPreviews([...arr]);
      }
    });
    if (!Array.from(files).some(f => f.type.startsWith("image/"))) setPreviews([...arr]);
  };

  // Drag and drop handlers
  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const input = document.getElementById('file-upload') as HTMLInputElement;
      input.files = e.dataTransfer.files;
      const event = new Event('change', { bubbles: true });
      input.dispatchEvent(event);
    }
  };

  const clearAllFiles = () => {
    reset({ files: undefined });
    setPreviews([]);
    clearErrors();
    setUploadSuccess(false);
    setUploadError(null);
  };

  const clearSingleFile = (idx: number) => {
    const newPreviews = previews.filter((_, i) => i !== idx);
    setPreviews(newPreviews);
    const dt = new DataTransfer();
    if (watchFiles) {
      Array.from(watchFiles).forEach((file, i) => {
        if (i !== idx) dt.items.add(file);
      });
    }
    reset({ files: dt.files });
  };

  const onSubmit = async (data: UploadFormValues) => {
    setUploadSuccess(false);
    setUploadError(null);
    setIsUploading(true);

    try {
      const formData = new FormData();
      Array.from(data.files).forEach(file => formData.append("files", file));

      const res = await fetch("http://127.0.0.1:5000/upload_media", {
        method: "POST",
        body: formData,
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.message || "Error subiendo archivos");
      }

      setUploadSuccess(true);
      reset();
      setPreviews([]);
      clearErrors();
      
      // Auto-limpiar mensaje de éxito después de 5 segundos
      setTimeout(() => setUploadSuccess(false), 5000);
    } catch (err: any) {
      setUploadError(err.message || "Error subiendo archivos");
    }
    setIsUploading(false);
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6 p-6">
      {/* Header mejorado */}
      <div className="space-y-2">
        <h1 className="text-3xl font-bold bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent">
          Subir Archivos Multimedia
        </h1>
        <p className="text-gray-600">
          Sube imágenes y videos para detectar patentes. Máximo 50MB por archivo.
        </p>
      </div>

      <Card className="shadow-xl border-0 bg-white/95 backdrop-blur">
        <CardHeader className="bg-gradient-to-r from-blue-50 to-purple-50 border-b">
          <CardTitle className="flex items-center gap-2">
            <Upload className="h-5 w-5 text-blue-600" />
            Zona de carga
          </CardTitle>
          <CardDescription>
            Arrastra y suelta tus archivos o haz clic para seleccionar
          </CardDescription>
        </CardHeader>
        
        <CardContent className="p-6">
          <form className="space-y-6" onSubmit={handleSubmit(onSubmit)}>
            <div>
              <div 
                className={cn(
                  "relative flex flex-col items-center px-6 py-8 border-2 border-dashed rounded-xl transition-all duration-200",
                  dragActive ? "border-blue-400 bg-blue-50 scale-[1.02]" : 
                  errors.files ? "border-red-300 bg-red-50/50" : 
                  "border-gray-300 hover:border-gray-400 bg-gray-50/50",
                  "group cursor-pointer"
                )}
                onDragEnter={handleDrag}
                onDragLeave={handleDrag}
                onDragOver={handleDrag}
                onDrop={handleDrop}
              >
                <div className="w-full">
                  {previews.length > 0 ? (
                    <div className="space-y-4">
                      <div className="text-center mb-4">
                        <span className="inline-flex items-center gap-2 px-3 py-1 bg-blue-100 text-blue-700 rounded-full text-sm font-medium">
                          <CheckCircle2 className="h-4 w-4" />
                          {previews.length} {previews.length === 1 ? 'archivo seleccionado' : 'archivos seleccionados'}
                        </span>
                      </div>
                      
                      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
                        {previews.map((file, idx) => (
                          <div key={idx} className="relative group animate-fadeIn">
                            <div className="relative overflow-hidden rounded-lg shadow-md hover:shadow-xl transition-shadow bg-white">
                              {file.type === "image" ? (
                                <img
                                  src={file.url}
                                  alt={file.name}
                                  className="w-full h-32 object-cover"
                                />
                              ) : (
                                <div className="relative h-32 bg-gray-900 flex items-center justify-center">
                                  <FileVideo2 className="h-12 w-12 text-white/50" />
                                  <video
                                    src={file.url}
                                    className="absolute inset-0 w-full h-full object-cover opacity-30"
                                  />
                                </div>
                              )}
                              
                              <button
                                type="button"
                                title="Eliminar archivo"
                                onClick={() => clearSingleFile(idx)}
                                className="absolute top-2 right-2 bg-red-500 hover:bg-red-600 text-white rounded-full p-1.5 opacity-0 group-hover:opacity-100 transition-all duration-200 shadow-lg"
                              >
                                <X className="h-3 w-3" />
                              </button>
                              
                              <div className="absolute bottom-0 left-0 right-0 bg-gradient-to-t from-black/60 to-transparent p-2">
                                <div className="text-xs text-white font-medium truncate">
                                  {file.name}
                                </div>
                                <div className="text-xs text-white/70">
                                  {formatFileSize(file.size)}
                                </div>
                              </div>
                            </div>
                          </div>
                        ))}
                      </div>
                      
                      <label
                        htmlFor="file-upload"
                        className="block text-center mt-4"
                      >
                        <span className="text-sm text-gray-600 hover:text-blue-600 cursor-pointer underline">
                          Agregar más archivos
                        </span>
                        <input
                          id="file-upload"
                          type="file"
                          className="sr-only"
                          accept={ACCEPTED_LABEL}
                          multiple
                          {...register("files")}
                          onChange={(e) => {
                            register("files").onChange(e);
                            handleFileChange(e);
                          }}
                        />
                      </label>
                    </div>
                  ) : (
                    <div className="flex flex-col items-center gap-4 py-8">
                      <div className="flex flex-row justify-center gap-4 mb-2">
                        <FileImage className="h-12 w-12 text-blue-400 group-hover:scale-110 transition-transform" />
                        <FileVideo2 className="h-12 w-12 text-purple-400 group-hover:scale-110 transition-transform" />
                      </div>
                      
                      <div className="text-center space-y-2">
                        <label
                          htmlFor="file-upload"
                          className="relative cursor-pointer"
                        >
                          <span className="text-lg font-medium text-gray-700">
                            {dragActive ? "Suelta los archivos aquí" : "Arrastra archivos aquí"}
                          </span>
                          <input
                            id="file-upload"
                            type="file"
                            className="sr-only"
                            accept={ACCEPTED_LABEL}
                            multiple
                            {...register("files")}
                            onChange={(e) => {
                              register("files").onChange(e);
                              handleFileChange(e);
                            }}
                          />
                        </label>
                        
                        <div className="text-sm text-gray-500">
                          o{" "}
                          <label htmlFor="file-upload" className="text-blue-600 hover:text-blue-700 font-medium cursor-pointer">
                            busca en tu computadora
                          </label>
                        </div>
                      </div>
                      
                      <div className="flex flex-wrap justify-center gap-2 text-xs text-gray-400">
                        <span className="px-2 py-1 bg-gray-100 rounded">PNG</span>
                        <span className="px-2 py-1 bg-gray-100 rounded">JPG</span>
                        <span className="px-2 py-1 bg-gray-100 rounded">GIF</span>
                        <span className="px-2 py-1 bg-gray-100 rounded">MP4</span>
                        <span className="px-2 py-1 bg-gray-100 rounded">MOV</span>
                        <span className="px-2 py-1 bg-gray-100 rounded">Max 50MB</span>
                      </div>
                    </div>
                  )}
                </div>
              </div>
              
              {errors.files && (
                <div className="mt-3 flex items-center gap-2 text-sm text-red-600 bg-red-50 p-3 rounded-lg">
                  <AlertCircle className="h-4 w-4 flex-shrink-0" />
                  <span>{errors.files.message}</span>
                </div>
              )}
            </div>

            {/* Mensajes de estado */}
            {uploadSuccess && (
              <div className="flex items-center gap-2 text-green-600 bg-green-50 p-4 rounded-lg animate-fadeIn">
                <CheckCircle2 className="h-5 w-5 flex-shrink-0" />
                <span className="font-medium">¡Archivos subidos correctamente!</span>
              </div>
            )}
            
            {uploadError && (
              <div className="flex items-center gap-2 text-red-600 bg-red-50 p-4 rounded-lg animate-fadeIn">
                <AlertCircle className="h-5 w-5 flex-shrink-0" />
                <span className="font-medium">{uploadError}</span>
              </div>
            )}

            {/* Botones de acción */}
            <div className="flex justify-end gap-3 pt-4 border-t">
              <Button
                type="button"
                variant="outline"
                onClick={clearAllFiles}
                disabled={isUploading || (!watchFiles?.length && previews.length === 0)}
                className="min-w-[100px]"
              >
                Limpiar
              </Button>
              
              <Button
                type="submit"
                disabled={isUploading || !watchFiles?.length}
                className="min-w-[140px] bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 text-white shadow-lg"
              >
                {isUploading ? (
                  <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    Subiendo...
                  </>
                ) : (
                  <>
                    <Upload className="mr-2 h-4 w-4" />
                    Subir archivos
                  </>
                )}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {/* Información adicional */}
      <Card className="bg-blue-50/50 border-blue-200">
        <CardContent className="p-4">
          <div className="flex items-start gap-3">
            <AlertCircle className="h-5 w-5 text-blue-600 flex-shrink-0 mt-0.5" />
            <div className="text-sm text-blue-800 space-y-1">
              <p className="font-medium">Formatos soportados:</p>
              <p>Imágenes: PNG, JPG, JPEG, WEBP, GIF</p>
              <p>Videos: MP4, MOV, AVI, MPEG, WEBM</p>
              <p className="text-xs mt-2">Los archivos se procesarán para detectar patentes automáticamente.</p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}