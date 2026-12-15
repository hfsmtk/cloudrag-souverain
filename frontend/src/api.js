export async function request(path, options = {}) {
  const headers = new Headers(options.headers);
  headers.set(
    "Authorization",
    `Bearer ${sessionStorage.getItem("cloudrag_token") || ""}`,
  );
  if (options.body && !(options.body instanceof FormData))
    headers.set("Content-Type", "application/json");
  const response = await fetch(`/api${path}`, { ...options, headers });
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(
      typeof error.detail === "string"
        ? error.detail
        : `Erreur ${response.status} : requête impossible`,
    );
  }
  if (response.status === 204) return null;
  return response.json();
}

export async function download(id, name) {
  const response = await fetch(
    `/api/documents/content?id=${encodeURIComponent(id)}`,
    {
      headers: {
        Authorization: `Bearer ${sessionStorage.getItem("cloudrag_token") || ""}`,
      },
    },
  );
  if (!response.ok) throw new Error("Téléchargement impossible");
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
