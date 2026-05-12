# ============================================================
#  rag_pipeline.py  —  Catégorisation + génération de réponse
# ============================================================
#
#  Prérequis :
#    ollama pull mistral   (ou le modèle de ton choix)
# ============================================================

import requests
import json
from config.settings import (
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    CATEGORIES,
    TOP_K_RESULTS,
)


class RAGPipeline:
    """
    Orchestre le pipeline RAG :
      1. Recherche les emails similaires dans ChromaDB
      2. Catégorise l'email entrant
      3. Génère une réponse personnalisée via Ollama
    """

    def __init__(self, vector_store):
        self.vs = vector_store

    # ----------------------------------------------------------
    # Appel Ollama (génération texte)
    # ----------------------------------------------------------
    def _call_ollama(self, prompt: str, system: str = "") -> str:
        """Appelle l'API Ollama locale et retourne le texte généré."""
        payload = {
            "model":  y,
            "stream": False,
            "messages": [
                {"role": "system",  "content": system},
                {"role": "user",    "content": prompt},
            ],
        }
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json=payload,
            timeout=300,
        )
        response.raise_for_status()
        return response.json()["message"]["content"].strip()

    # ----------------------------------------------------------
    # Étape 1 : Catégorisation
    # ----------------------------------------------------------
    def categorize(self, email: dict, similar_docs: list[dict]) -> str:
        """
        Catégorise l'email en utilisant le contexte RAG.
        Retourne le nom de la catégorie (clé de CATEGORIES).
        """
        categories_desc = "\n".join(
            f"- {key}: {desc}" for key, desc in CATEGORIES.items()
        )

        # Contexte des emails similaires déjà catégorisés
        context = ""
        for doc in similar_docs[:2]:
            meta = doc["metadata"]
            if "category" in meta:
                context += (
                    f"\n--- Exemple similaire (similarité: {doc['similarity']}) ---\n"
                    f"Catégorie: {meta['category']}\n"
                    f"Texte: {doc['document'][:200]}...\n"
                )

        prompt = f"""Tu es un assistant de support client. Analyse cet email et retourne UNIQUEMENT 
la clé de catégorie correspondante (sans explication).

Catégories disponibles :
{categories_desc}

{f"Contexte d'emails similaires :{context}" if context else ""}

Email à catégoriser :
Objet: {email['subject']}
De: {email['sender']}
Corps: {email['body'][:500]}

Réponds avec une seule des clés suivantes : {', '.join(CATEGORIES.keys())}"""

        system = "Tu es un classifieur pour le support universitaire AUI. Tu retournes uniquement la clé de catégorie, rien d'autre."

        result = self._call_ollama(prompt, system)

        # Valide la réponse
        result_clean = result.strip().lower().replace(" ", "_")
        for key in CATEGORIES:
            if key in result_clean:
                return key

        return "general"  # fallback

    # ----------------------------------------------------------
    # Étape 2 : Génération de réponse
    # ----------------------------------------------------------
    def generate_response(self, email: dict, category: str, similar_docs: list[dict]) -> str:
        """
        Génère une réponse personnalisée basée sur :
        - le contenu de l'email
        - sa catégorie
        - les réponses similaires trouvées dans la base vectorielle
        """
        # Récupère les meilleures réponses types du contexte RAG
        rag_context = ""
        for doc in similar_docs:
            meta = doc.get("metadata", {})
            if meta.get("response_draft") and meta.get("category") == category:
                rag_context += (
                    f"\n--- Réponse type utilisée précédemment ---\n"
                    f"{meta['response_draft'][:300]}\n"
                )

        category_desc = CATEGORIES.get(category, "demande générale")

        prompt = f"""Tu es un agent du support universitaire d'Al Akhawayn University (AUI), Ifrane, Maroc.

Catégorie de l'email : {category} ({category_desc})

Email reçu :
De: {email['sender']}
Objet: {email['subject']}
Corps: {email['body'][:800]}

{f"Exemples de réponses similaires pour t'inspirer :{rag_context}" if rag_context else ""}

Rédige une réponse professionnelle et bienveillante qui :
1. Salue l'étudiant/parent par son email
2. Répond précisément à sa demande selon la catégorie universitaire
3. Donne les étapes concrètes ou oriente vers le bon service AUI (Registrar, Finance, IT, etc.)
4. Reste concise (6-9 lignes maximum)
5. Se termine par une formule de politesse signée "Le Bureau des Services aux Étudiants — AUI"

Réponds dans la même langue que l'email (français ou anglais). Texte brut uniquement, sans balises HTML."""

        system = (
            "Tu es un assistant de support de l'université Al Akhawayn (AUI), Ifrane, Maroc. "
            "Tu rédiges des réponses claires, empathiques et professionnelles en français "
            "(ou en anglais si l'email est en anglais). "
            "Tu représentes AUI avec sérieux et bienveillance."
        )

        return self._call_ollama(prompt, system)

    # ----------------------------------------------------------
    # Pipeline complet
    # ----------------------------------------------------------
    def process_email(self, email: dict) -> dict:
        """
        Traite un email de bout en bout :
        1. Recherche RAG
        2. Catégorisation
        3. Génération de réponse

        Retourne un dict avec tous les résultats.
        """
        print(f"\n[RAG] Traitement de : {email['subject']}")

        # 1. Recherche sémantique dans ChromaDB
        similar_docs = self.vs.search_similar(email["full_text"], n_results=TOP_K_RESULTS)
        print(f"[RAG] {len(similar_docs)} document(s) similaire(s) trouvé(s)")

        # 2. Catégorisation
        category = self.categorize(email, similar_docs)
        print(f"[RAG] Catégorie détectée : {category}")

        # 3. Génération de réponse
        response = self.generate_response(email, category, similar_docs)
        print(f"[RAG] Réponse générée ({len(response)} caractères)")

        return {
            "email":        email,
            "category":     category,
            "response":     response,
            "similar_docs": similar_docs,
            "confidence":   similar_docs[0]["similarity"] if similar_docs else 0.0,
        }
