/* Envoi des commandes : backend (réel) ou état local (simulation). */
import { CONFIG } from "./config.js";
import { state, applyBackendState } from "./state.js";
import { api } from "./api.js";
import { clamp } from "./utils.js";

const simTimers = {};

/* Durée effective : la pompe a toujours une durée (60 s par défaut, 300 s max). */
export const effectiveDuration = (device, on, dur) =>
  device === "pump" && on ? clamp(dur || 60, 1, 300) : dur;

export async function sendCommand(device, on, duration){
  if(CONFIG.mode === "backend"){
    try{
      const r = await api.cmd(device, on, duration);
      applyBackendState(r.state);
      return { ok:true };
    }catch(e){
      return { ok:false, error:e.message };
    }
  }
  state.devices[device].on = on;
  return { ok:true };
}

/* Commande + arrêt programmé (côté serveur en mode backend, côté navigateur en simulation). */
export async function applyDevice(device, on, dur, onExpire){
  const duration = effectiveDuration(device, on, dur);
  const res = await sendCommand(device, on, duration);
  clearTimeout(simTimers[device]);
  if(res.ok && on && duration && CONFIG.mode !== "backend"){
    simTimers[device] = setTimeout(async () => {
      await sendCommand(device, false);
      onExpire && onExpire(device);
    }, duration * 1000);
  }
  return { ...res, duration };
}

export function setMode(mode){
  state.mode = mode;
  if(CONFIG.mode === "backend") api.config({ mode }).catch(() => {});
}

export function setTargetTemp(celsius){
  state.targetTemp = clamp(celsius, 15, 40);
  if(CONFIG.mode === "backend") api.config({ target_temp:state.targetTemp }).catch(() => {});
  return state.targetTemp;
}
