import { apiClient } from "../../../shared/api/client";


export type LoginPayload = {
    email: string;
    password: string;
};

export type RegisterPayload = {
   first_name: string;
   last_name: string;
   email: string;
   password: string; 
};

export async function loginUser(payload: LoginPayload){
    const response = await apiClient.post("/api/auth/login", payload);
    return response.data
}

export async function registerUser(payload:RegisterPayload) {
    const response = await apiClient.post("/api/auth/ergister", payload)
    return response.data
}