# 🌱 GreenBot – Serre intelligente (ESP32 · MQTT · FastAPI · Groq)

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
```bash
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows : .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                     # puis éditer GROQ_API_KEY
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
Ouvrir **http://localhost:8000** (le frontend est servi par FastAPI) ; docs API : `/docs`.
Dans le chat : `backend` teste la connexion, `simulation` passe en démo sans matériel.

## Étendre
| Je veux… | Je modifie |
|---|---|
| ajouter un équipement | `constants.py` (DEVICES) + firmware ESP32 + `frontend/js/state.js` |
| ajouter une culture | `constants.py` (CROPS) |
| ajouter un outil IA | `llm/tools.py` (schéma + handler) |
| changer le comportement/ton du bot | `llm/prompts.py` |
| changer de modèle | `GROQ_MODEL` dans `.env` |
| stocker l'historique en base | remplacer `store.py` (SQLite / InfluxDB) |
| changer de LLM | `llm/agent.py` uniquement |
