/* Compréhension locale (secours si le backend/LLM est indisponible, et mode simulation).
   Français + English + Derja tunisienne (arabizi et écriture arabe). */
import { state, DEVICES, SENSORS, DEVICE_KEYS } from "./state.js";
import { norm, clamp, has } from "./utils.js";
import { applyDevice, sendCommand, setMode, setTargetTemp } from "./commands.js";
import { addMsg } from "./ui.js";

const ON_WORDS  = ["allum","activ","demarr","lance","ouvr","mets","met ","enclench","en marche","marche","declench","on ",
                   "start","open","run","chaa3al","cha3al","chaa3el","cha3el","chaghel","chghel","chaghal","7el","شعل","شغل","افتح","ابدا"];
const OFF_WORDS = ["etein","arret","ferm","desactiv","coup","stop","off","interromp",
                   "shut","tfi","tfy","tfa","sakker","sakar","w9ef","wa9ef","wakef","طفي","طفى","سكر","وقف","اغلق"];
const QUERY_WORDS = ["?","etat","statut","status","combien","quel","quelle","est ce","mesure","valeur","donne","affiche","montre","dis moi","c est quoi","il fait",
                     "what","how","chnowa","chnouwa","9adech","9addech","qadech","kifech","kifeh","شنو","شنية","قداش","كيفاش","واش","؟"];

export const HELP = `Voici ce que je sais faire 🌿

• Commander : « allume la lampe », « éteins le ventilateur », « lance la pompe pendant 2 minutes »
• Consulter : « quelle est la température ? », « humidité du sol ? », « état de la serre »
• Groupé : « allume tout », « éteins tout »
• Modes : « passe en mode automatique » / « mode manuel », « règle la température à 26 »
• Analyse agronomique (IA) : « analyse mes données », « est-ce bon pour mes tomates ? », « quand arroser ? »
• Système : « backend http://IP:8000 », « simulation », « voix ar|fr|en », « nouvelle conversation »

Équipements : lampe, ventilateur (ON/OFF), pompe à eau.`;

/* ---------- helpers ---------- */
const findDevices = t => DEVICE_KEYS.filter(k => has(t, DEVICES[k].stems));

function findSensors(t){
  const found = [];
  if(has(t, SENSORS.soil.stems)) found.push("soil");
  if(has(t, SENSORS.hum.stems) && !has(t, SENSORS.soil.stems)) found.push("hum");
  if(has(t + " ", SENSORS.temp.stems)) found.push("temp");
  return found;
}

function parseDuration(t){
  const m = t.match(/(\d+)\s*(minutes?|min|secondes?|sec|s)\b/);
  return m ? parseInt(m[1], 10) * (m[2].startsWith("m") ? 60 : 1) : null;
}

function fmtSensor(k){
  const v = state.sensors[k];
  return `${SENSORS[k].icon} ${SENSORS[k].label} : ${v == null ? "—" : v.toFixed(1) + SENSORS[k].unit}`;
}

function fmtDevice(k){
  return `${DEVICES[k].icon} ${DEVICES[k].label} : ${state.devices[k].on ? "ACTIVÉE" : "éteinte"}`;
}

function advice(){
  const { temp, hum, soil } = state.sensors, tips = [];
  if(temp != null && temp > 32) tips.push("🔥 Température élevée : pense à ventiler.");
  if(temp != null && temp < 15) tips.push("❄️ Il fait froid pour les plantes.");
  if(soil != null && soil < 30) tips.push("💧 Sol sec : un arrosage est recommandé.");
  if(hum != null && hum > 80)   tips.push("💨 Air très humide : risque de moisissures, ventile.");
  return tips.length ? "\n\n⚠️ Conseils :\n" + tips.join("\n") : "\n\n✅ Les conditions sont correctes.";
}

function fullReport(){
  return "📋 Bilan de la serre\n\n" +
    Object.keys(SENSORS).map(fmtSensor).join("\n") + "\n\n" +
    DEVICE_KEYS.map(fmtDevice).join("\n") +
    `\n\n⚙️ Mode : ${state.mode === "auto" ? "automatique" : "manuel"} (consigne ${state.targetTemp}°C)` + advice();
}

const onExpire = k => addMsg("bot", `⏱️ Durée écoulée : ${DEVICES[k].label.toLowerCase()} éteint(e).`);

/* ---------- interpréteur ---------- */
export async function interpret(raw){
  const t = norm(raw);
  if(!t) return null;

  const devs = findDevices(t), sens = findSensors(t);
  const isQuery = has(t, QUERY_WORDS);
  const isOff = has(" " + t + " ", OFF_WORDS);
  const isOn  = has(t + " ", ON_WORDS);
  const dur = parseDuration(t);
  const pct = t.match(/(\d{1,3})\s*(%|pour ?cent)/);

  if(/^(salut|bonjour|bonsoir|hello|hey|hi\b|coucou|ahla|aslema|3aslema|marhba|سلام|السلام|مرحبا|اهلا)/.test(t))
    return "Bonjour 👋 Je suis GreenBot, l'assistant de ta serre. Dis-moi ce que je dois faire, ou tape « aide ».";
  if(has(t, ["aide","help","que sais tu","que peux tu","commandes"])) return HELP;
  if(has(t, ["merci","thanks"])) return "Avec plaisir 🌿 !";

  if(has(t, ["mode auto","automatique","passe en auto"]) && !isQuery){
    setMode("auto");
    return "🤖 Mode automatique activé : je régule le ventilateur (température/humidité) et la pompe (humidité du sol).";
  }
  if(has(t, ["mode manuel","manuel"]) && !isQuery){
    setMode("manual");
    return "🖐️ Mode manuel activé.";
  }

  if(has(t, ["regle","fixe","consigne","cible"]) && has(t, ["temperature","temp"])){
    const m = t.match(/(\d{2})/);
    if(m) return `🎯 Consigne de température : ${setTargetTemp(parseInt(m[1], 10))}°C (mode automatique).`;
  }

  if(has(t, ["etat general","bilan","resume","rapport","etat de la serre","statut general","etat serre"])) return fullReport();

  if(has(t, ["tout","tous","toutes"]) && (isOn || isOff) && !devs.length){
    const on = !isOff;
    let failed = 0;
    for(const k of DEVICE_KEYS) if(!(await sendCommand(k, on, on && k === "pump" ? 60 : undefined)).ok) failed++;
    return failed ? `❌ ${failed} équipement(s) injoignable(s).`
                  : on ? "✅ Tous les équipements sont activés." : "✅ Tous les équipements sont éteints.";
  }

  if(sens.length && (isQuery || !devs.length))
    return sens.map(fmtSensor).join("\n") + (sens.includes("temp") ? advice() : "");

  if(devs.length){
    if(isQuery && !isOn && !isOff) return devs.map(fmtDevice).join("\n");
    if(devs.includes("fan") && pct) return "🌀 Le ventilateur fonctionne en tout ou rien : pas de réglage de vitesse.";

    let on = isOff ? false : (isOn ? true : null);
    if(on === null && has(t, ["arrose","irrigue","aere","asqi","sqi","اسقي","سقي"])) on = true;
    if(on === null) return "Je comprends l'équipement, mais pas l'action 🤔 Veux-tu l'allumer ou l'éteindre ?";

    const out = [];
    for(const k of devs){
      const r = await applyDevice(k, on, dur, onExpire);
      let line = r.ok ? `${DEVICES[k].icon} ${DEVICES[k].label} ${on ? "activé(e)" : "désactivé(e)"}.`
                      : `❌ Échec : ${DEVICES[k].label} (${r.error || "injoignable"}).`;
      if(r.ok && on && r.duration)
        line += ` Arrêt automatique dans ${r.duration >= 60 ? Math.round(r.duration / 60) + " min" : r.duration + " s"}.`;
      out.push(line);
    }
    return out.join("\n");
  }

  return "Je n'ai pas compris 😅 Essaie « allume la lampe » ou « quelle est la température ? ». Tape « aide » pour la liste des commandes.";
}
