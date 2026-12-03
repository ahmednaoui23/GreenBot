/* Configuration persistée dans localStorage. */
const guessBackend = () =>
  `${location.protocol.startsWith("http") ? location.protocol : "http:"}//${location.hostname || "localhost"}:8000`;

export const CONFIG = {
  mode: "backend",          // "backend" (réel) | "sim" (démo sans matériel)
  backendUrl: location.port === "8000" ? "" : guessBackend(),   // "" = même origine (servi par FastAPI)
  pollMs: 3000,
  voiceLang: "fr-FR",
};

try{
  Object.assign(CONFIG, JSON.parse(localStorage.getItem("greenbot_cfg") || "null") || {});
}catch(e){ /* config corrompue : valeurs par défaut */ }

export function saveConfig(){
  try{ localStorage.setItem("greenbot_cfg", JSON.stringify(CONFIG)); }catch(e){}
}
