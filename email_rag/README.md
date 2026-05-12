# 📧 AUI Email Support — Système RAG

Système de support email intelligent pour **Al Akhawayn University (AUI), Ifrane**.  
Catégorise automatiquement les emails étudiants/parents et génère des réponses personnalisées.  
Stack : **Python + ChromaDB + Ollama + Gmail API** — 100% local, 100% gratuit.

---

## 🗂 Structure du projet

```
email_rag/
├── main.py               ← Point d'entrée principal
├── gmail_connector.py    ← Lecture/envoi d'emails via Gmail API
├── vector_store.py       ← Base vectorielle ChromaDB
├── rag_pipeline.py       ← Catégorisation + génération de réponse
├── requirements.txt      ← Dépendances Python
├── config/
│   └── settings.py       ← Configuration (modèles, chemins, catégories)
├── credentials/
│   ├── credentials.json  ← À télécharger depuis Google Cloud Console
│   └── token.json        ← Généré automatiquement au premier lancement
└── data/
    ├── chroma_db/        ← Base vectorielle persistante (auto-créée)
    └── report.json       ← Rapport de traitement (auto-créé)
```

---

## ⚙️ Installation — Étape par étape

### 1. Python et dépendances

```bash
# Crée un environnement virtuel (recommandé)
python -m venv venv
source venv/bin/activate        # Linux/Mac
venv\Scripts\activate           # Windows

# Installe les dépendances
pip install -r requirements.txt
```

### 2. Ollama (LLM local)

```bash
# Installe Ollama : https://ollama.com/download
# Puis télécharge les modèles nécessaires :

ollama pull mistral              # LLM pour générer les réponses (~4GB)
ollama pull nomic-embed-text     # Modèle d'embeddings (~270MB)

# Vérifie qu'Ollama tourne :
ollama serve                     # Lance le serveur local (port 11434)
```

### 3. Gmail API — Credentials Google

1. Va sur [Google Cloud Console](https://console.cloud.google.com/)
2. **Crée un projet** (ex: "email-rag-support")
3. Menu gauche → **APIs & Services** → **Library**
4. Cherche **Gmail API** → **Enable**
5. Menu gauche → **APIs & Services** → **Credentials**
6. **+ Create Credentials** → **OAuth 2.0 Client ID**
7. Application type : **Desktop App** → donne un nom → **Create**
8. **Download JSON** → renomme-le `credentials.json`
9. Place-le dans le dossier `credentials/`

> ⚠️ La première fois que tu lances `python main.py --mode run`, une fenêtre de navigateur s'ouvre pour autoriser l'accès. C'est normal. Le token est ensuite sauvegardé automatiquement.

### 4. Configuration (optionnel)

Édite `config/settings.py` si tu veux :
- Changer le modèle Ollama (`OLLAMA_MODEL = "llama3"`)
- Ajouter des catégories (`CATEGORIES`)
- Modifier le nombre de résultats RAG (`TOP_K_RESULTS`)

---

## 🚀 Utilisation

### Mode démo (sans Gmail — idéal pour tester)

```bash
python main.py --mode demo
```

Lance le pipeline sur 3 emails fictifs. Parfait pour tester sans configurer Gmail.

### Charger la base de connaissances initiale

```bash
python main.py --mode seed
```

Indexe les 6 exemples de réponses types dans ChromaDB. À faire **une seule fois** au démarrage.

### Traiter les vrais emails Gmail (lecture seule)

```bash
python main.py --mode run
```

Récupère les emails non lus, les catégorise et génère des réponses.  
**Les réponses ne sont PAS envoyées** — tu peux les relire dans `data/report.json`.

### Traiter ET envoyer les réponses automatiquement

```bash
python main.py --mode run --send
```

> ⚠️ Les réponses sont envoyées uniquement si la confiance RAG dépasse 50%.  
> Les emails avec faible confiance sont signalés mais non envoyés.

---

## 📊 Catégories AUI supportées

| Clé                    | Description                                              |
|------------------------|----------------------------------------------------------|
| `inscription_admission`| Candidature, admission, réinscription, transfert         |
| `scolarite_frais`      | Frais de scolarité, paiement, bourse, aide financière    |
| `cours_academique`     | Notes, relevés, emploi du temps, crédits, programmes     |
| `it_portail`           | MyAUI, email AUI, Wi-Fi campus, accès informatique       |
| `vie_campus`           | Résidence, cantine, sport, associations, événements      |
| `bibliotheque`         | LRC, bases de données, réservation salle, ressources     |
| `stage_carriere`       | Stage, offres emploi, lettre de recommandation, Career Center |
| `general`              | Autres demandes, informations générales                  |

Ajoute tes propres catégories dans `config/settings.py` → `CATEGORIES`.

---

## 🔄 Fonctionnement du pipeline RAG

```
Email reçu
    │
    ▼
Embedding (nomic-embed-text)
    │
    ▼
Recherche similarité dans ChromaDB
    │
    ├─── Emails similaires trouvés → contexte enrichi
    │
    ▼
Catégorisation (Ollama Mistral)
    │
    ▼
Génération réponse (Ollama Mistral + contexte RAG)
    │
    ▼
Envoi Gmail (si --send) + Indexation dans ChromaDB
```

Plus tu traites d'emails, plus la base s'enrichit et les réponses s'améliorent.

---

## 🛠 Dépannage

| Problème | Solution |
|----------|----------|
| `Connection refused` Ollama | Lance `ollama serve` dans un terminal séparé |
| `credentials.json not found` | Vérifie que le fichier est dans `./credentials/` |
| Réponses en anglais | Vérifie le prompt dans `rag_pipeline.py` — précise "en français" |
| ChromaDB erreur dimension | Supprime `data/chroma_db/` et relance `--mode seed` |
| Quota Gmail API dépassé | Attends 24h ou augmente les quotas dans Google Cloud Console |

---

## 📚 Ressources pour approfondir

- [LangChain RAG Tutorial](https://python.langchain.com/docs/tutorials/rag/)
- [ChromaDB Documentation](https://docs.trychroma.com/)
- [Ollama Model Library](https://ollama.com/library)
- [Gmail API Python Quickstart](https://developers.google.com/gmail/api/quickstart/python)
- [Anthropic API Docs](https://docs.anthropic.com/)
