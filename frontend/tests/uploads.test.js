import test from "node:test";
import assert from "node:assert/strict";
import { MAX_UPLOAD_BYTES, validateUploads } from "../src/uploads.js";

for (const name of [
  "cours.pdf",
  "cours.PDF",
  "cours.docx",
  "cours.DOCX",
  "cours.txt",
  "cours.TXT",
]) {
  test(`accepts ${name}`, () =>
    assert.doesNotThrow(() => validateUploads([{ name, size: 42 }])));
}
for (const name of ["script.exe", "cours.pdf.exe", "sans-extension"]) {
  test(`rejects ${name}`, () =>
    assert.throws(
      () => validateUploads([{ name, size: 42 }]),
      (error) =>
        error.message.includes(name) &&
        error.message.includes("format non accepté"),
    ));
}
test("rejects an empty file with its name", () =>
  assert.throws(
    () => validateUploads([{ name: "vide.txt", size: 0 }]),
    /vide\.txt.*vide/,
  ));
test("accepts exactly 20 MiB", () =>
  assert.doesNotThrow(() =>
    validateUploads([{ name: "limite.pdf", size: MAX_UPLOAD_BYTES }]),
  ));
test("rejects above 20 MiB with its name", () =>
  assert.throws(
    () => validateUploads([{ name: "gros.pdf", size: MAX_UPLOAD_BYTES + 1 }]),
    /gros\.pdf.*20 Mio/,
  ));
test("checks later files in a selection", () =>
  assert.throws(
    () =>
      validateUploads([
        { name: "valide.pdf", size: 42 },
        { name: "invalide.exe", size: 42 },
      ]),
    /invalide\.exe/,
  ));
