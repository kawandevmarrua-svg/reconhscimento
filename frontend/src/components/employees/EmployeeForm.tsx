"use client";

import { useCallback, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Upload, X } from "lucide-react";
import toast from "react-hot-toast";
import { Input } from "@/components/ui/Input";
import { Button } from "@/components/ui/Button";
import { employeesApi } from "@/lib/api";

const schema = z.object({
  name: z.string().min(2, "Nome obrigatório"),
  email: z.string().email("Email inválido").optional().or(z.literal("")),
  badge_number: z.string().optional(),
  department: z.string().optional(),
  position: z.string().optional(),
});

type FormData = z.infer<typeof schema>;

interface EmployeeFormProps {
  onSuccess?: () => void;
}

export function EmployeeForm({ onSuccess }: EmployeeFormProps) {
  const [photos, setPhotos] = useState<File[]>([]);
  const [loading, setLoading] = useState(false);

  const { register, handleSubmit, formState: { errors }, reset } = useForm<FormData>({
    resolver: zodResolver(schema),
  });

  const handlePhotoChange = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files || []).slice(0, 10);
    setPhotos((prev) => [...prev, ...files].slice(0, 10));
  }, []);

  const removePhoto = useCallback((index: number) => {
    setPhotos((prev) => prev.filter((_, i) => i !== index));
  }, []);

  const onSubmit = async (data: FormData) => {
    setLoading(true);
    try {
      // Create employee
      const { data: employee } = await employeesApi.create({
        ...data,
        email: data.email || undefined,
      });

      // Upload photos if any
      if (photos.length > 0) {
        const uploadResult = await employeesApi.uploadPhotos(employee.id, photos);
        const results = uploadResult.data.results as Array<{ status: string; reason?: string }>;
        const ok = results.filter((r) => r.status === "ok").length;
        const failed = results.filter((r) => r.status === "failed").length;

        if (ok > 0) {
          toast.success(`Funcionário cadastrado com ${ok} foto(s) processada(s).`);
        }
        if (failed > 0) {
          toast.error(`${failed} foto(s) falharam — nenhum rosto detectado.`);
        }
      } else {
        toast.success("Funcionário cadastrado. Adicione fotos para ativar o reconhecimento.");
      }

      reset();
      setPhotos([]);
      onSuccess?.();
    } catch (err: unknown) {
      const msg = (err as any)?.response?.data?.detail || "Erro ao cadastrar funcionário";
      toast.error(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <Input label="Nome completo *" error={errors.name?.message} {...register("name")} placeholder="João da Silva" />
        <Input label="Email" error={errors.email?.message} {...register("email")} type="email" placeholder="joao@empresa.com" />
        <Input label="Matrícula" {...register("badge_number")} placeholder="001" />
        <Input label="Departamento" {...register("department")} placeholder="TI" />
        <Input label="Cargo" {...register("position")} className="sm:col-span-2" placeholder="Analista de Sistemas" />
      </div>

      {/* Photo upload */}
      <div>
        <label className="text-sm font-medium text-surface-200 block mb-2">
          Fotos para reconhecimento facial
          <span className="text-surface-400 font-normal ml-1">(máx. 10 fotos, JPG/PNG)</span>
        </label>

        <label className="border-2 border-dashed border-surface-600 rounded-xl p-6 flex flex-col items-center justify-center cursor-pointer hover:border-brand-500 transition-colors">
          <Upload className="w-8 h-8 text-surface-400 mb-2" />
          <p className="text-sm text-surface-400">Clique para selecionar fotos</p>
          <p className="text-xs text-surface-600 mt-1">Recomendado: 3–5 fotos com iluminação e ângulos variados</p>
          <input type="file" accept="image/*" multiple onChange={handlePhotoChange} className="hidden" />
        </label>

        {photos.length > 0 && (
          <div className="flex flex-wrap gap-2 mt-3">
            {photos.map((file, i) => (
              <div key={i} className="relative group">
                <img
                  src={URL.createObjectURL(file)}
                  alt={file.name}
                  className="w-16 h-16 object-cover rounded-lg border border-surface-600"
                />
                <button
                  type="button"
                  onClick={() => removePhoto(i)}
                  className="absolute -top-1.5 -right-1.5 w-5 h-5 bg-red-500 rounded-full flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity"
                >
                  <X className="w-3 h-3 text-white" />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      <Button type="submit" loading={loading} size="lg" className="w-full">
        Cadastrar Funcionário
      </Button>
    </form>
  );
}
