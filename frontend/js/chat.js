/* Orchestration d'un message utilisateur : commandes système -> LLM backend -> secours local. */
import { CONFIG, saveConfig } from "./config.js";
import { api } from "./api.js";
import { applyBackendState } from "./state.js";
import { addMsg, showTyping, renderMetrics } from "./ui.js";
import { interpret } from "./local-nlu.js";
import { setVoiceLang } from "./voice.js";
import { norm, sleep } from "./utils.js";

/* Commandes de configuration traitées sans LLM. Retourne true si le message est consommé. */
async function handleSystemCommand(text){
  const t = norm(text);

  if(/^(mode )?simulation$/.test(t)){
    CONFIG.mode = "sim"; saveConfig();
    addMsg("bot", "🧪 Mode simulation activé (aucune connexion au backend).");
    return true;
  }

  const bm = text.trim().match(/^(backend|serveur)(?:\s+(\S+))?$/i);
  if(bm){
    if(bm[2]) CONFIG.backendUrl = (/^https?:\/\//.test(bm[2]) ? bm[2] : "http://" + bm[2]).replace(/\/$/, "");
    CONFIG.mode = "backend"; saveConfig();
    try{
      const h = await api.health();
      addMsg("bot", `🔌 Backend connecté (${CONFIG.backendUrl || "même origine"}).\n` +
        `MQTT : ${h.mqtt_connected ? "OK" : "KO"} · ESP32 : ${h.esp32_online ? "en ligne" : "hors ligne"} · IA : ${h.llm_ready ? h.model : "non configurée"}`);
    }catch(e){
      addMsg("bot", `❌ Backend injoignable (${CONFIG.backendUrl || "même origine"}) : ${e.message}`);
    }
    return true;
  }

  const vm = text.match(/^(voix|voice)\s+(fr|en|ar)\b/i);
  if(vm){
    const lang = { fr:"fr-FR", en:"en-US", ar:"ar-TN" }[vm[2].toLowerCase()];
    setVoiceLang(lang); saveConfig();
    addMsg("bot", "🎤 Langue de la voix : " + lang);
    return true;
  }

  if(/^(nouvelle conversation|reset|oublie tout)$/.test(t)){
    try{ await api.resetSession(); }catch(e){}
    addMsg("bot", "🧹 Conversation réinitialisée.");
    return true;
  }
  return false;
}

export async function handleUser(raw){
  const text = raw.trim();
  if(!text) return;
  addMsg("user", text);
  if(await handleSystemCommand(text)) return;

  const typing = showTyping();
  let reply;
  try{
    if(CONFIG.mode === "backend"){
      try{
        const r = await api.chat(text);
        applyBackendState(r.state);
        reply = r.reply;
      }catch(err){
        reply = `⚠️ IA indisponible (${err.message}). Mode local :\n` + (await interpret(text));
      }
    }else{
      const [r] = await Promise.all([interpret(text), sleep(450)]);
      reply = r;
    }
  }finally{
    typing.remove();
  }
  if(reply) addMsg("bot", reply);
  renderMetrics();
}
