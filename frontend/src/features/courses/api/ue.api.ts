import { apiClient, extractApiError, getAuthConfig } from "../../../shared/api/client";


export interface UEItemApi {
  id: number;
  program_id: number;
  code: string;
  title: string;
  description: string | null;
  year_no: number;
  semester_no: number;
  ects: number | null;
  order_no: number;
  is_active: boolean;
  created_at?: string | null;
  updated_at?: string | null;
}


export interface UECreatePayload {
  program_id: number;
  code: string;
  title: string;
  description?: string | null;
  year_no: number;
  semester_no: number;
  ects: number;
  order_no: number;
  is_active: boolean;
}

export interface UECreateResponseApi {
  ok: boolean;
  id: number;
  program_id: number;
  code: string;
  label: string;
}

export interface UEDetailResponseApi extends UEItemApi {
  courses_count: number;
}

export interface UEListResponseApi {
  items: UEItemApi[];
  total: number;
  page: number;
  page_size: number;
}

export async function listUEs(params?: {
  page?: number;
  pageSize?: number;
  q?: string;
  programId?: number;
  yearNo?: number;
  semesterNo?: number;
  isActive?: boolean;
}): Promise<UEListResponseApi> {
  try {
    const safePageSize = Math.min(params?.pageSize ?? 50, 100);

    const response = await apiClient.get<UEListResponseApi>(
      "/api/ue",
      getAuthConfig({
        params: {
          page: params?.page ?? 1,
          page_size: safePageSize,
          q: params?.q,
          program_id: params?.programId,
          year_no: params?.yearNo,
          semester_no: params?.semesterNo,
          is_active: params?.isActive,
        },
      })
    );

    return response.data;
  } catch (error) {
    console.error("Erreur listUEs :", error);
    throw new Error(extractApiError(error, "Impossible de récupérer les UE."));
  }
}

export async function getUEDetail(ueId: number): Promise<UEDetailResponseApi> {
  try {
    const response = await apiClient.get<UEDetailResponseApi>(
      `/api/ue/${ueId}`,
      getAuthConfig()
    );

    return response.data;
  } catch (error) {
    throw new Error(
      extractApiError(error, "Impossible de récupérer le détail de l’UE.")
    );
  }
}

export async function createUE(payload: UECreatePayload): Promise<UEItemApi> {
  try {
    const response = await apiClient.post<UEItemApi>(
      "/api/ue",
      payload,
      getAuthConfig()
    );

    return response.data;
  } catch (error) {
    throw new Error(extractApiError(error, "Impossible de créer l’UE."));
  }
}