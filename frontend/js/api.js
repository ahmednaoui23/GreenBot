/* Client HTTP du backend FastAPI. Aucune clé secrète côté navigateur. */
import { CONFIG } from "./config.js";

const SESSION_ID = localStorage.getItem("greenbot_sid") || (() => {
  const id = crypto.randomUUID ? crypto.randomUUID() : String(Date.now());
  try{ localStorage.setItem("greenbot_sid", id); }catch(e){}
  return id;
})();

async function request(path, { method = "GET", body, timeoutMs = 15000 } = {}){
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  try{
    const r = await fetch(CONFIG.backendUrl + path, {
      method,
      headers: body ? { "Content-Type":"application/json" } : undefined,
      body: body ? JSON.stringify(body) : undefined,
      signal: ctrl.signal,
    });
    if(!r.ok){
      let detail = "";
      try{ detail = (await r.json()).detail; }catch(e){}
      throw new Error(`HTTP ${r.status} ${typeof detail === "string" ? detail : ""}`.trim());
    }
    return await r.json();
  }finally{
    clearTimeout(timer);
  }
}

export const api = {
  health:       () => request("/api/health", { timeoutMs: 4000 }),
  state:        () => request("/api/state",  { timeoutMs: 4000 }),
  chat:         message => request("/api/chat", { method:"POST", body:{ message, session_id:SESSION_ID }, timeoutMs: 45000 }),
  cmd:          (device, on, duration_seconds) => request("/api/cmd", { method:"POST", body:{ device, on, duration_seconds } }),
  config:       cfg => request("/api/config", { method:"POST", body:cfg }),
  resetSession: () => request(`/api/chat/${SESSION_ID}`, { method:"DELETE" }),
};
