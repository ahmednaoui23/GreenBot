/* Mode démo sans matériel : physique simplifiée + régulation automatique locale. */
import { CONFIG } from "./config.js";
import { state, DEVICES } from "./state.js";
import { clamp } from "./utils.js";
import { sendCommand } from "./commands.js";
import { addMsg } from "./ui.js";

export function simulate(){
  if(CONFIG.mode !== "sim") return;
  const s = state.sensors, d = state.devices;
  if(s.temp == null){ s.temp = 24.5; s.hum = 62; s.soil = 48; }

  const outside = 22 + 5 * Math.sin(Date.now() / 60000);
  s.temp += (outside - s.temp) * 0.01;
  if(d.light.on) s.temp += 0.06;
  if(d.fan.on)   s.temp -= 0.15;

  s.hum += (55 - s.hum) * 0.01;
  if(d.fan.on)  s.hum -= 0.25;
  if(d.pump.on) s.hum += 0.2;

  s.soil -= 0.04;
  if(d.pump.on) s.soil += 0.9;

  s.temp = clamp(s.temp, 8, 45);
  s.hum  = clamp(s.hum, 20, 99);
  s.soil = clamp(s.soil, 5, 100);
}

/* En mode backend, la régulation tourne côté serveur (auto_service.py). */
export async function autoRegulation(){
  if(CONFIG.mode !== "sim" || state.mode !== "auto") return;
  const { temp, hum, soil } = state.sensors, d = state.devices, T = state.targetTemp;
  if(temp == null) return;

  const act = async (dev, on) => {
    if(d[dev].on !== on && (await sendCommand(dev, on)).ok)
      addMsg("bot", `🤖 Mode auto : ${DEVICES[dev].label.toLowerCase()} ${on ? "activé(e)" : "désactivé(e)"}.`);
  };
  if(temp > T + 2 || hum > 80) await act("fan", true);
  else if(temp < T && hum < 70) await act("fan", false);
  if(soil < 35) await act("pump", true); else if(soil > 60) await act("pump", false);
}
