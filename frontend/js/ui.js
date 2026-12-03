/* Tout ce qui touche au DOM : bulles de chat, statut, bandeau de mesures. */
import { $, hhmm } from "./utils.js";
import { state, DEVICES, SENSORS, DEVICE_KEYS } from "./state.js";

export function addMsg(who, text){
  const wrap = document.createElement("div");
  wrap.className = "msg " + who;

  const avatar = document.createElement("div");
  avatar.className = "avatar";
  avatar.textContent = who === "bot" ? "🤖" : "👨‍🌾";

  const col = document.createElement("div");
  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.dir = "auto";
  bubble.textContent = text;           // textContent : jamais d'injection HTML
  const time = document.createElement("div");
  time.className = "time";
  time.textContent = hhmm();

  col.append(bubble, time);
  wrap.append(avatar, col);
  $("messages").appendChild(wrap);
  $("messages").scrollTop = $("messages").scrollHeight;
  return wrap;
}

export function showTyping(){
  const wrap = addMsg("bot", "");
  const dots = document.createElement("span");
  dots.className = "typing";
  dots.innerHTML = "<span></span><span></span><span></span>";
  wrap.querySelector(".bubble").appendChild(dots);
  return wrap;                          // .remove() pour l'enlever
}

export function setStatus(kind, text){  // kind : ok | warn | off | sim
  const el = $("status");
  el.className = "status " + kind;
  el.textContent = text;
}

function chip(text, cls){
  const c = document.createElement("span");
  c.className = "chip " + cls;
  c.textContent = text;
  return c;
}

export function renderMetrics(){
  const box = $("metrics");
  box.replaceChildren();
  for(const [k, s] of Object.entries(SENSORS)){
    const v = state.sensors[k];
    box.append(chip(`${s.icon} ${v == null ? "—" : v.toFixed(1) + s.unit}`, "sensor"));
  }
  for(const k of DEVICE_KEYS){
    const on = state.devices[k].on;
    box.append(chip(`${DEVICES[k].icon} ${DEVICES[k].label} : ${on ? "ON" : "OFF"}`, on ? "on" : "off"));
  }
  box.append(chip(state.mode === "auto" ? "🤖 Auto" : "🖐️ Manuel", "off"));
}
