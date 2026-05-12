# ============================================================
#  main.py  —  Point d'entrée principal du système RAG email
# ============================================================
#
#  Usage :
#    python main.py --mode seed       # Charge la knowledge base initiale
#    python main.py --mode run        # Traite les emails non lus (auto-envoi désactivé)
#    python main.py --mode run --send # Traite ET envoie les réponses
#    python main.py --mode demo       # Test sans Gmail (emails fictifs)
# ============================================================

import argparse
import json
import sys
from datetime import datetime

from gmail_connector import GmailConnector
from vector_store     import VectorStore
from rag_pipeline     import RAGPipeline


# ============================================================
#  Knowledge base initiale (exemples de référence)
# ============================================================
KNOWLEDGE_BASE = [

    # --- Inscription & Admission ---
    {
        "id":       "kb_aui_001",
        "category": "inscription_admission",
        "question": "Comment m'inscrire à Al Akhawayn University pour la prochaine rentrée ?",
        "answer":   (
            "Bonjour, pour vous inscrire à Al Akhawayn University (AUI), "
            "rendez-vous sur le portail admissions : https://www.aui.ma/admissions. "
            "Les étapes sont : 1) Créez un compte sur le portail, "
            "2) Remplissez le dossier en ligne et joignez vos documents (relevés de notes, CIN/passeport, photo), "
            "3) Payez les frais de dossier, "
            "4) Attendez la décision du comité d'admission (délai : 2 à 4 semaines). "
            "N'hésitez pas à contacter admissions@aui.ma pour toute question spécifique. "
            "Cordialement, le Bureau des Admissions AUI."
        ),
    },
    {
        "id":       "kb_aui_002",
        "category": "inscription_admission",
        "question": "Je voudrais me réinscrire pour le semestre prochain, quelle est la procédure ?",
        "answer":   (
            "Bonjour, la réinscription pour le semestre prochain se fait via le portail MyAUI. "
            "Connectez-vous sur my.aui.ma, allez dans la section 'Registration', "
            "et suivez les étapes indiquées. "
            "Assurez-vous que votre solde financier est à zéro avant la période de réinscription, "
            "car un solde impayé bloque l'accès. "
            "Les dates de réinscription sont publiées dans le calendrier académique disponible sur aui.ma. "
            "Pour toute difficulté, contactez le Registrar's Office : registrar@aui.ma."
        ),
    },

    # --- Scolarité & Frais ---
    {
        "id":       "kb_aui_003",
        "category": "scolarite_frais",
        "question": "Comment payer mes frais de scolarité à AUI ?",
        "answer":   (
            "Bonjour, les frais de scolarité à Al Akhawayn peuvent être réglés de plusieurs façons : "
            "1) Virement bancaire sur le compte AUI (coordonnées disponibles à la Finance Office), "
            "2) Paiement en ligne via le portail MyAUI (section 'Student Account'), "
            "3) En espèces ou chèque directement au guichet Finance, bâtiment A. "
            "Les échéances sont fixées en début de chaque semestre. "
            "Un retard entraîne des pénalités et le blocage de l'inscription. "
            "Pour toute question : finance@aui.ma ou +212 535 86 2000."
        ),
    },
    {
        "id":       "kb_aui_004",
        "category": "scolarite_frais",
        "question": "Comment faire une demande de bourse ou d'aide financière ?",
        "answer":   (
            "Bonjour, AUI propose plusieurs types d'aides financières : bourses mérite, "
            "bourses besoin, et aides spécifiques. "
            "Pour soumettre une demande : 1) Rendez-vous sur aui.ma/financial-aid, "
            "2) Téléchargez et remplissez le formulaire de demande, "
            "3) Joignez les justificatifs requis (revenus familiaux, relevés de notes), "
            "4) Déposez le dossier complet au Financial Aid Office avant la date limite. "
            "Les décisions sont communiquées 3 à 4 semaines avant la rentrée. "
            "Contact : financialaid@aui.ma."
        ),
    },

    # --- Cours & Académique ---
    {
        "id":       "kb_aui_005",
        "category": "cours_academique",
        "question": "Comment consulter mes notes et mon relevé de notes officiel ?",
        "answer":   (
            "Bonjour, vos notes sont accessibles directement sur MyAUI (my.aui.ma) "
            "dans la section 'Academic Records'. "
            "Pour un relevé de notes officiel (transcript) : "
            "1) Faites la demande au Registrar's Office (bâtiment Admin, RDC), "
            "2) Prévoyez un délai de 3 à 5 jours ouvrés, "
            "3) Des frais administratifs peuvent s'appliquer selon le nombre d'exemplaires. "
            "Les transcripts non officiels sont téléchargeables gratuitement depuis MyAUI. "
            "Contact : registrar@aui.ma."
        ),
    },
    {
        "id":       "kb_aui_006",
        "category": "cours_academique",
        "question": "Je veux ajouter ou abandonner un cours, comment faire ?",
        "answer":   (
            "Bonjour, les modifications de cours (Add/Drop) sont possibles uniquement "
            "pendant la période officielle indiquée dans le calendrier académique. "
            "Procédure : 1) Connectez-vous sur MyAUI, section 'Registration', "
            "2) Ajoutez ou supprimez le cours souhaité, "
            "3) Obtenez la signature de votre Academic Advisor si requis. "
            "Après la période Add/Drop, un abandon (Withdrawal) affecte votre GPA. "
            "Renseignez-vous auprès de votre School (SBA, SHSS, SSE) pour les règles spécifiques."
        ),
    },

    # --- IT & Portail ---
    {
        "id":       "kb_aui_007",
        "category": "it_portail",
        "question": "Je n'arrive pas à me connecter au portail MyAUI, que faire ?",
        "answer":   (
            "Bonjour, si vous ne pouvez pas vous connecter à MyAUI (my.aui.ma), "
            "voici les étapes à suivre : "
            "1) Vérifiez que vous utilisez bien votre identifiant AUI (ex: p.nom@aui.ma), "
            "2) Essayez de réinitialiser votre mot de passe via 'Forgot Password', "
            "3) Videz le cache de votre navigateur et réessayez, "
            "4) Si le problème persiste, contactez le IT Help Desk : "
            "helpdesk@aui.ma ou passez au bureau IT (bâtiment C, salle 101). "
            "Le support IT est disponible de 8h à 17h du lundi au vendredi."
        ),
    },
    {
        "id":       "kb_aui_008",
        "category": "it_portail",
        "question": "Le Wi-Fi du campus ne fonctionne pas sur mon ordinateur",
        "answer":   (
            "Bonjour, pour résoudre un problème de Wi-Fi sur le campus AUI : "
            "1) Assurez-vous d'utiliser le réseau 'AUI-Students' avec vos identifiants AUI, "
            "2) Oubliez le réseau et reconnectez-vous, "
            "3) Vérifiez que votre appareil est bien enregistré (certains appareils nécessitent "
            "une inscription MAC address au IT Help Desk), "
            "4) Si le problème concerne un bâtiment spécifique, signalez-le à helpdesk@aui.ma "
            "en précisant le lieu et votre type d'appareil."
        ),
    },

    # --- Vie campus ---
    {
        "id":       "kb_aui_009",
        "category": "vie_campus",
        "question": "Comment faire une demande de logement sur le campus (résidence) ?",
        "answer":   (
            "Bonjour, les demandes de logement en résidence universitaire AUI se font "
            "via le portail MyAUI, section 'Housing'. "
            "Les résidences sont attribuées selon les disponibilités et l'ordre des demandes. "
            "Il est conseillé de faire votre demande dès la confirmation d'admission. "
            "Joignez les documents requis (copie admission, formulaire signé). "
            "Pour les tarifs et les règlements des résidences, consultez aui.ma/student-life "
            "ou contactez studentlife@aui.ma."
        ),
    },

    # --- Bibliothèque ---
    {
        "id":       "kb_aui_010",
        "category": "bibliotheque",
        "question": "Comment accéder aux ressources numériques de la bibliothèque AUI ?",
        "answer":   (
            "Bonjour, la bibliothèque Al Akhawayn donne accès à de nombreuses bases de données "
            "académiques (JSTOR, Springer, IEEE, etc.). "
            "Accès depuis le campus : automatique avec votre connexion AUI. "
            "Accès hors campus : utilisez le VPN AUI ou le proxy disponible sur "
            "library.aui.ma (connexion avec vos identifiants universitaires). "
            "Pour toute aide : library@aui.ma ou passez au Learning Resource Center (LRC)."
        ),
    },

    # --- Stage & Carrière ---
    {
        "id":       "kb_aui_011",
        "category": "stage_carriere",
        "question": "Comment obtenir une lettre de recommandation d'un professeur ?",
        "answer":   (
            "Bonjour, pour obtenir une lettre de recommandation à AUI : "
            "1) Contactez le professeur par email au moins 3 semaines avant la deadline, "
            "2) Joignez votre CV, votre relevé de notes, et une description du poste/programme visé, "
            "3) Rappelez-lui le cours que vous avez suivi avec lui et votre performance. "
            "Le Career Center (career@aui.ma) peut également vous aider à préparer "
            "vos documents de candidature et à identifier des offres de stage."
        ),
    },

    # --- Général ---
    {
        "id":       "kb_aui_012",
        "category": "general",
        "question": "Quels sont les horaires des services administratifs d'AUI ?",
        "answer":   (
            "Bonjour, les bureaux administratifs d'Al Akhawayn University sont ouverts "
            "du lundi au vendredi de 8h30 à 17h00 (heure du Maroc). "
            "Pendant les périodes d'examens, certains bureaux peuvent avoir des horaires étendus. "
            "Vous pouvez également soumettre vos demandes par email à tout moment — "
            "une réponse vous sera apportée dans les 48h ouvrées. "
            "Consultez aui.ma pour les contacts de chaque département."
        ),
    },
]


# ============================================================
#  Emails de démonstration (mode --mode demo)
# ============================================================
DEMO_EMAILS = [
    {
        "id":        "demo_aui_001",
        "subject":   "Problème connexion MyAUI — impossible de me réinscrire",
        "sender":    "student1@aui.ma",
        "date":      datetime.now().isoformat(),
        "body":      "Bonjour, je n'arrive pas à me connecter au portail MyAUI depuis 2 jours. J'ai essayé de réinitialiser mon mot de passe mais je ne reçois aucun email. La période de réinscription se termine bientôt et je suis bloqué. Merci de m'aider.",
        "full_text": "Objet: Problème connexion MyAUI — impossible de me réinscrire\n\nBonjour, je n'arrive pas à me connecter au portail MyAUI depuis 2 jours. J'ai essayé de réinitialiser mon mot de passe mais je ne reçois aucun email. La période de réinscription se termine bientôt et je suis bloqué. Merci de m'aider.",
    },
    {
        "id":        "demo_aui_002",
        "subject":   "Demande de relevé de notes officiel pour candidature master",
        "sender":    "student2@aui.ma",
        "date":      datetime.now().isoformat(),
        "body":      "Bonjour, j'ai besoin d'un relevé de notes officiel pour ma candidature à un master à l'étranger. La deadline est dans 10 jours. Comment puis-je obtenir ce document rapidement ? Y a-t-il des frais ?",
        "full_text": "Objet: Demande de relevé de notes officiel pour candidature master\n\nBonjour, j'ai besoin d'un relevé de notes officiel pour ma candidature à un master à l'étranger. La deadline est dans 10 jours. Comment puis-je obtenir ce document rapidement ? Y a-t-il des frais ?",
    },
    {
        "id":        "demo_aui_003",
        "subject":   "Question sur les frais de scolarité et possibilité de bourse",
        "sender":    "parent_etudiant@gmail.com",
        "date":      datetime.now().isoformat(),
        "body":      "Bonjour, je suis parent d'un futur étudiant admis à AUI. Pourriez-vous m'informer sur les modalités de paiement des frais de scolarité et si mon fils peut bénéficier d'une aide financière ? Nous venons d'Agadir. Merci.",
        "full_text": "Objet: Question sur les frais de scolarité et possibilité de bourse\n\nBonjour, je suis parent d'un futur étudiant admis à AUI. Pourriez-vous m'informer sur les modalités de paiement des frais de scolarité et si mon fils peut bénéficier d'une aide financière ? Nous venons d'Agadir. Merci.",
    },
    {
        "id":        "demo_aui_004",
        "subject":   "Accès aux ressources numériques de la bibliothèque depuis chez moi",
        "sender":    "student3@aui.ma",
        "date":      datetime.now().isoformat(),
        "body":      "Salam, je suis en vacances à Casablanca et j'essaie d'accéder à JSTOR depuis la bibliothèque AUI mais ça ne fonctionne pas hors campus. Comment configurer l'accès distant ? Merci.",
        "full_text": "Objet: Accès aux ressources numériques de la bibliothèque depuis chez moi\n\nSalam, je suis en vacances à Casablanca et j'essaie d'accéder à JSTOR depuis la bibliothèque AUI mais ça ne fonctionne pas hors campus. Comment configurer l'accès distant ? Merci.",
    },
]


# ============================================================
#  Fonctions principales
# ============================================================

def seed_knowledge_base(vs: VectorStore):
    """Charge la knowledge base initiale dans ChromaDB."""
    print("\n=== Chargement de la knowledge base ===")
    vs.add_knowledge_base(KNOWLEDGE_BASE)
    stats = vs.get_stats()
    print(f"[OK] Base vectorielle : {stats['total_documents']} documents")


def run_pipeline(send_replies: bool = False):
    """Lance le pipeline complet sur les emails Gmail non lus."""
    
    print("\n=== Démarrage du pipeline RAG Email ===")

    vs       = VectorStore()
    pipeline = RAGPipeline(vs)
    gmail    = GmailConnector()

    emails = gmail.fetch_emails()

    if not emails:
        print("[INFO] Aucun email non lu trouvé.")
        return

    results = []
    for email in emails:
        result = pipeline.process_email(email)
        results.append(result)

        # Affiche le résultat
        _print_result(result)

        # Indexe l'email traité pour enrichir la base
        vs.add_email(email, result["category"], result["response"])

        # Envoie la réponse si demandé ET confiance suffisante
        if send_replies and result["confidence"] > 0.5:
            sent = gmail.send_reply(email, result["response"])
            if sent:
                gmail.mark_as_read(email["id"])
        elif send_replies:
            print(f"[INFO] Réponse non envoyée — confiance trop faible ({result['confidence']:.2f})")

    # Sauvegarde un rapport JSON
    _save_report(results)
    print(f"\n[OK] {len(results)} email(s) traité(s). Rapport sauvegardé dans data/report.json")


def run_demo():
    """Lance le pipeline en mode démo (sans Gmail)."""
    print("\n=== Mode DÉMO — Emails fictifs ===")

    vs       = VectorStore()
    pipeline = RAGPipeline(vs)

    # Charge la knowledge base si vide
    if vs.get_stats()["total_documents"] == 0:
        seed_knowledge_base(vs)

    for email in DEMO_EMAILS:
        result = pipeline.process_email(email)
        _print_result(result)
        vs.add_email(email, result["category"], result["response"])

    print("\n[OK] Démo terminée.")


def _print_result(result: dict):
    """Affiche proprement un résultat de traitement."""
    print("\n" + "="*60)
    print(f"📧 Objet      : {result['email']['subject']}")
    print(f"📁 Catégorie  : {result['category'].upper()}")
    print(f"🎯 Confiance  : {result['confidence']:.0%}")
    print(f"\n📝 Réponse générée :\n{result['response']}")
    print("="*60)


def _save_report(results: list[dict]):
    """Sauvegarde les résultats dans un fichier JSON."""
    import os
    os.makedirs("data", exist_ok=True)
    report = []
    for r in results:
        report.append({
            "email_id":   r["email"]["id"],
            "subject":    r["email"]["subject"],
            "sender":     r["email"]["sender"],
            "category":   r["category"],
            "confidence": r["confidence"],
            "response":   r["response"],
            "timestamp":  datetime.now().isoformat(),
        })
    with open("data/report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)


# ============================================================
#  CLI
# ============================================================
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="RAG Email Support System")
    parser.add_argument(
        "--mode",
        choices=["seed", "run", "demo"],
        default="demo",
        help="seed=charge knowledge base | run=traite Gmail | demo=test local",
    )
    parser.add_argument(
        "--send",
        action="store_true",
        help="Envoie automatiquement les réponses (mode run uniquement)",
    )
    args = parser.parse_args()

    if args.mode == "seed":
        seed_knowledge_base(VectorStore())
    elif args.mode == "run":
        run_pipeline(send_replies=args.send)
    elif args.mode == "demo":
        run_demo()
