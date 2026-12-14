# 🌱 GreenBot – Serre intelligente (ESP32 · MQTT · FastAPI · Groq)

Serre connectée pilotée par un chatbot : on consulte les mesures et on commande les équipements par texte ou par la voix. Le backend FastAPI communique avec l'ESP32 via MQTT et utilise un LLM (Groq) avec function calling.

## Démo






https://github.com/user-attachments/assets/47c4e0e3-7670-4ed4-91bf-1ea287efadeb






## Fonctionnalités

- Chatbot agronome (derja) avec function calling
- Commande des équipements, avec sécurité pompe et confirmation de l'ESP32
- Statistiques, tendances et alertes par culture
- Régulation automatique en tâche de fond
- Reconnaissance vocale
- Compréhension locale en secours
- Mode simulation, sans matériel

## Structure

```
greenbot/
├── backend/
│   ├── requirements.txt
│   ├── .env.example              # copier en .env (clé Groq, MQTT)
│   └── app/
│       ├── main.py               # assemble l'app (routes, MQTT, tâche auto, frontend)
│       ├── config.py             # variables d'environnement
│       ├── constants.py          # topics MQTT, équipements, limites, cultures
│       ├── store.py              # état en mémoire + historique
│       ├── services/             # logique métier (sans HTTP ni LLM)
│       │   ├── mqtt_service.py   #   connexion Mosquitto, publish/subscribe
│       │   ├── device_service.py #   commandes, sécurité pompe, confirmation ESP32
│       │   ├── analysis_service.py # stats, tendances, alertes par culture
│       │   └── auto_service.py   #   régulation automatique (tâche de fond)
│       ├── llm/                  # tout ce qui touche à l'IA
│       │   ├── prompts.py        #   persona agronome, derja, règles
│       │   ├── tools.py          #   function calling (schémas + handlers)
│       │   └── agent.py          #   boucle Groq + historique par session
│       └── api/                  # couche HTTP
│           ├── schemas.py
│           ├── routes_chat.py    #   POST /api/chat
│           ├── routes_devices.py #   /api/state /cmd /config /analysis
│           └── routes_system.py  #   /api/health
└── frontend/
    ├── index.html
    ├── css/styles.css
    └── js/
        ├── main.js        # point d'entrée, polling
        ├── config.js      # configuration (localStorage)
        ├── state.js       # état + dictionnaires équipements/capteurs
        ├── api.js         # client HTTP du backend
        ├── commands.js    # envoi de commandes (backend ou simulation)
        ├── chat.js        # orchestration d'un message
        ├── local-nlu.js   # compréhension locale (secours / démo)
        ├── simulation.js  # mode démo
        ├── ui.js          # DOM : bulles, statut, mesures
        ├── voice.js       # reconnaissance vocale
        └── utils.js
```

## Lancer

**Linux / macOS**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # puis renseigner GROQ_API_KEY
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Windows (PowerShell)**

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env      # puis renseigner GROQ_API_KEY
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Ouvrir http://localhost:8000 (le frontend est servi par FastAPI). Documentation de l'API : http://localhost:8000/docs

Dans le chat, `backend` teste la connexion et `simulation` passe en démo sans matériel.

## Étendre

| Je veux… | Je modifie |
|---|---|
| ajouter un équipement | `constants.py` (DEVICES) + firmware ESP32 + `frontend/js/state.js` |
| ajouter une culture | `constants.py` (CROPS) |
| ajouter un outil IA | `llm/tools.py` (schéma + handler) |
| changer le comportement / ton du bot | `llm/prompts.py` |
| changer de modèle | `GROQ_MODEL` dans `.env` |
| stocker l'historique en base | remplacer `store.py` (SQLite / InfluxDB) |
| changer de LLM | `llm/agent.py` uniquement |
