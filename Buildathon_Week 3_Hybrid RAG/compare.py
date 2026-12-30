from engine import Index
from scrape import FILE
from semantic import Semantic

QUESTIONS = [
    "Production incentive for hybrid rice seeds",
    "What financial support is available for growers who produce crossbred paddy planting material?",
    "What financial support is available for growers who produce hybrid rice seeds?",
]
if __name__ == "__main__":
    db = Index(FILE.read_text(encoding="utf8"))
    sem = Semantic(db.docs)
    for q in QUESTIONS + ["capital of France"]:
        print(q)
        print("BM25", db.search(q, False, False, 5, True)[2])
        print("FAISS", sem.search(q, db.names, 5))
