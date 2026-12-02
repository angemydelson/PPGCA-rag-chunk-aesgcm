type ApiErrorBody = {
  error?: string;
  message?: string;
  error_code?: string;
};

export function getApiErrorMessage(error: unknown, fallback: string): string {
  if (typeof error === "string" && error.trim()) {
    return error;
  }

  if (error && typeof error === "object" && "response" in error) {
    const response = (
      error as { response?: { data?: ApiErrorBody | string; status?: number } }
    ).response;
    const data = response?.data;

    if (data && typeof data === "object") {
      if (data.error) return data.error;
      if (data.message) return data.message;
    }

    if (typeof data === "string" && data.trim()) {
      return data;
    }

    if (response?.status === 503) {
      return "Serviço temporariamente indisponível. Verifique a configuração da API Gemini.";
    }

    if (response?.status === 502 || response?.status === 504) {
      return "Backend indisponível. Verifique se o serviço está rodando.";
    }
  }

  if (error instanceof Error && error.message) {
    if (error.message === "Network Error") {
      return "Não foi possível conectar ao servidor. Verifique se o backend está rodando.";
    }

    if (!error.message.startsWith("Request failed with status code")) {
      return error.message;
    }
  }

  return fallback;
}
