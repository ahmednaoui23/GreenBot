/* Reconnaissance vocale (Web Speech API). */
import { $ } from "./utils.js";
import { CONFIG } from "./config.js";

let recognition = null;

export function initVoice(onText){
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  const btn = $("micBtn");
  if(!SR){ btn.style.display = "none"; return; }

  recognition = new SR();
  recognition.lang = CONFIG.voiceLang;
  recognition.interimResults = false;
  recognition.onresult = e => onText(e.results[0][0].transcript);
  recognition.onend = recognition.onerror = () => btn.classList.remove("rec");
  btn.onclick = () => {
    btn.classList.add("rec");
    try{ recognition.start(); }catch(e){ /* déjà en écoute */ }
  };
}

export function setVoiceLang(lang){
  CONFIG.voiceLang = lang;
  if(recognition) recognition.lang = lang;
}
