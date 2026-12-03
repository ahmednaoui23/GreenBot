/* Petits utilitaires sans dépendance. */
export const $ = id => document.getElementById(id);
export const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
export const sleep = ms => new Promise(r => setTimeout(r, ms));
export const has = (t, list) => list.some(w => t.includes(w));
export const hhmm = () => new Date().toLocaleTimeString("fr-FR", { hour:"2-digit", minute:"2-digit" });

/* minuscules, sans accents ni diacritiques arabes, apostrophes -> espace */
export const norm = s => s.toLowerCase().normalize("NFD")
  .replace(/[\u0300-\u036f\u064b-\u065f]/g, "")
  .replace(/[’'`]/g, " ").replace(/\s+/g, " ").trim();
