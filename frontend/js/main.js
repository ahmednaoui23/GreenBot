/* Point d'entrée : branche le formulaire, la voix, le polling et la simulation. */
import { CONFIG } from "./config.js";
import { api } from "./api.js";
import { state, applyBackendState } from "./state.js";
import { $ } from "./utils.js";
import { addMsg, setStatus, renderMetrics } from "./ui.js";
import { handleUser } from "./chat.js";
import { initVoice } from "./voice.js";
import { simulate, autoRegulation } from "./simulation.js";

async function refresh(){
  if(CONFIG.mode === "backend"){
    try{
      applyBackendState(await api.state());
      state.online ? setStatus("ok", "ESP32 en ligne") : setStatus("warn", "ESP32 hors ligne");
    }catch(e){
      setStatus("off", "Backend injoignable");
    }
  }else{
    setStatus("sim", "Simulation");
  }
  renderMetrics();
}

$("form").addEventListener("submit", e => {
  e.preventDefault();
  const value = $("input").value;
  $("input").value = "";
  handleUser(value);
});

initVoice(handleUser);

addMsg("bot",
  "Bonjour 🌱 Je suis GreenBot, ton assistant agronome.\n" +
  "Je commande la lampe, le ventilateur et la pompe, et j'analyse la température, l'humidité de l'air et celle du sol.\n\n" +
  "Essaie : « allume la lampe », « analyse mes données », « est-ce bon pour mes tomates ? »\n" +
  "🇹🇳 Ahla ! Ekteb bel derja : « chaa3al el dhaw » / « 9addech el 7ara ? »\n" +
  "🇬🇧 Or in English : « turn on the fan »");

refresh();
setInterval(refresh, CONFIG.pollMs);
setInterval(() => { simulate(); autoRegulation(); }, 2000);
