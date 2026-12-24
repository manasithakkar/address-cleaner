export type Result = {
  id: number;
  original_address: string;
  method: string;
  confidence: number;
  normalized: {
    street_number: string | null;
    street_name: string | null;
    unit: string | null;
    formatted_address: string;
    warnings: string[];
  };
  geocoding: {
    status: string;
    display_name?: string;
    latitude?: number;
    longitude?: number;
  };
};

type NormalizeRequest = {
  address: string;
  city: string | null;
  method: "rules" | "ai";
};

async function call(url: string, options?: RequestInit): Promise<Response> {
  let response: Response;

  try {
    response = await fetch(url, options);
  } catch {
    throw new Error("Cannot connect to the backend. Check that it is running.");
  }

  if (!response.ok) {
    const body = await response.json().catch(() => null);

    throw new Error(
      typeof body?.detail === "string"
        ? body.detail
        : "Request failed."
    );
  }

  return response;
}

export async function clean(body: NormalizeRequest): Promise<Result> {
  const response = await call("/api/addresses/normalize", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(body),
  });

  return response.json();
}

export async function history(): Promise<Result[]> {
  const response = await call("/api/history?limit=10");

  return response.json();
}

export async function cleanFile(form: FormData): Promise<Blob> {
  const response = await call("/api/batches/clean", {
    method: "POST",
    body: form,
  });

  return response.blob();
}