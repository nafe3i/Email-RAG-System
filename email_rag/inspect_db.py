# ============================================================
#  inspect_db.py  —  Visualiser le contenu de ChromaDB
# ============================================================

import chromadb
from chromadb.config import Settings

# Connexion à la base ChromaDB
client = chromadb.PersistentClient(
    path="./data/chroma_db",
    settings=Settings(anonymized_telemetry=False)
)

collection = client.get_collection("email_support")

# Récupère tous les documents
results = collection.get(include=["documents", "metadatas"])

print(f"\n{'='*70}")
print(f"📊 BASE CHROMADB : {collection.count()} documents")
print(f"{'='*70}\n")

# Affiche chaque document
for i, (doc_id, doc, meta) in enumerate(zip(results["ids"], results["documents"], results["metadatas"]), 1):
    print(f"[{i}] ID: {doc_id}")
    print(f"    Catégorie    : {meta.get('category', 'N/A')}")
    print(f"    Type         : {meta.get('type', 'email')}")
    print(f"    Sujet        : {meta.get('subject', 'N/A')}")
    print(f"    Expéditeur   : {meta.get('sender', 'N/A')}")
    print(f"    Texte        : {doc[:120]}...")
    
    if meta.get('response_draft'):
        print(f"    Réponse type : {meta['response_draft'][:100]}...")
    
    print(f"{'-'*70}\n")

print(f"{'='*70}")
print(f"✅ Total : {collection.count()} documents indexés")
print(f"{'='*70}")
