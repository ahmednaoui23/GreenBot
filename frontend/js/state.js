/* État partagé de la serre + dictionnaires équipements / capteurs (mots-clés du NLU local). */
export const state = {
  sensors: { temp:null, hum:null, soil:null },
  devices: { light:{ on:false }, fan:{ on:false }, pump:{ on:false } },
  mode: "manual",
  targetTemp: 25,
  online: false,          // ESP32 joignable (vu par le backend)
};

export const DEVICES = {
  light:{ label:"Lampe",       icon:"💡", stems:["lampe","lumiere","eclairage","luminaire","lamp","light","lamba","dhaw","dhaou","ddaw","ضو","لمبة","لمبه","نور"] },
  fan:  { label:"Ventilateur", icon:"🌀", stems:["ventilat","ventilo","extracteur","aeration","fan","marwa7","marwha","مروحة","مروحه","فنتيلاتور"] },
  pump: { label:"Pompe à eau", icon:"💧", stems:["pompe","arros","irrig","pump","water","sqi","مضخة","بومبة","سقي","اسقي"] },
};

export const SENSORS = {
  temp:{ label:"Température",       icon:"🌡️", unit:"°C", stems:["temperature","temp ","chaud","froid","hot","cold","7ara","hara","sokhn","sa5in","degre","حرارة","سخونة","درجة"] },
  hum: { label:"Humidité de l'air", icon:"💨", unit:"%",  stems:["humidite","humidity","rotouba","rtouba","رطوبة"] },
  soil:{ label:"Humidité du sol",   icon:"🌱", unit:"%",  stems:["sol","terre","substrat","soil","moisture","tourba","torba","ترابة","تربة","الارض"] },
};

export const DEVICE_KEYS = Object.keys(DEVICES);

/* Applique l'état renvoyé par le backend ({temp,hum,soil,light,fan,pump,mode,targetTemp,online}). */
export function applyBackendState(s){
  if(!s) return;
  ["temp","hum","soil"].forEach(k => { if(typeof s[k] === "number") state.sensors[k] = s[k]; });
  ["light","fan","pump"].forEach(k => { if(s[k] !== undefined) state.devices[k].on = !!s[k]; });
  if(s.mode) state.mode = s.mode;
  if(s.targetTemp) state.targetTemp = s.targetTemp;
  if(s.online !== undefined) state.online = !!s.online;
}
