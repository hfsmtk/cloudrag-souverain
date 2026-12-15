export const MAX_UPLOAD_BYTES = 20 * 1024 * 1024;

// Validate the entire selection before sending any file. The server remains
// authoritative and performs its own checks for every upload.
export function validateUploads(files) {
  for (const file of files) {
    if (!/\.(pdf|docx|txt)$/i.test(file.name)) {
      throw new Error(
        `${file.name} : format non accepté. Utilisez PDF, DOCX ou TXT.`,
      );
    }
    if (file.size === 0) {
      throw new Error(`${file.name} : le fichier est vide.`);
    }
    if (file.size > MAX_UPLOAD_BYTES) {
      throw new Error(`${file.name} : la taille dépasse 20 Mio.`);
    }
  }
}
