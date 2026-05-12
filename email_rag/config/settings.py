# ============================================================
#  config/settings.py  —  Configuration centrale du projet
# ============================================================

# --- Ollama ---
OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_MODEL    = "mistral"          # ou llama3, gemma, etc.
OLLAMA_EMBED_MODEL = "nomic-embed-text"  # modèle d'embeddings local

# --- ChromaDB ---
CHROMA_PERSIST_DIR = "./data/chroma_db"  # dossier de stockage local
CHROMA_COLLECTION  = "email_support"

# --- Gmail ---
GMAIL_CREDENTIALS_FILE = "./credentials/credentials.json"
GMAIL_TOKEN_FILE       = "./credentials/token.json"
GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.modify",
]
GMAIL_MAX_RESULTS = 20   # nombre max d'emails à récupérer par batch
GMAIL_LABEL_FILTER = "INBOX"

# --- Catégories supportées — Al Akhawayn University ---
CATEGORIES = {
    "inscription_admission":  "Candidature, admission, inscription, réinscription, transfert",
    "scolarite_frais":        "Frais de scolarité, paiement, bourse, aide financière, reçus",
    "cours_academique":       "Emploi du temps, notes, relevés de notes, crédits, programme",
    "it_portail":             "Problèmes portail étudiant (MyAUI), email universitaire, Wi-Fi, accès",
    "vie_campus":             "Résidence, cantine, sport, associations, événements campus",
    "bibliotheque":           "Accès bibliothèque, réservation salle, ressources numériques, retard livre",
    "stage_carriere":         "Stage, offres d'emploi, lettre de recommandation, Career Center",
    "general":                "Autres demandes, informations générales",
}

# --- RAG ---
TOP_K_RESULTS = 3   # nombre de résultats similaires à récupérer
