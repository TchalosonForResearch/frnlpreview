# ============================================================
# RECHERCHE COMPLEMENTAIRE ACL ANTHOLOGY
# Legal NLP francophone
# Champs : titre + résumé
# Période : jusqu'au 31 décembre 2025
# ============================================================

# Installation :
# pip install acl-anthology
#
# Python >= 3.11 recommandé
# Git doit être installé pour Anthology.from_repo()

from acl_anthology import Anthology
import csv
import re
import unicodedata
from collections import Counter


# ============================================================
# 1. NORMALISATION DU TEXTE
# ============================================================

def normalize(text):
    """Minuscule, enlève les accents et normalise la ponctuation."""
    if text is None:
        return ""

    text = str(text).lower()

    text = unicodedata.normalize("NFKD", text)
    text = "".join(
        char for char in text
        if not unicodedata.combining(char)
    )

    # tirets et ponctuation -> espaces
    text = re.sub(r"[^a-z0-9]+", " ", text)

    # espaces multiples
    text = re.sub(r"\s+", " ", text).strip()

    return text


def contains_term(text, term):
    """Recherche un terme ou une expression avec limites de mots."""
    term = normalize(term)

    pattern = r"(?<!\w)" + re.escape(term) + r"(?!\w)"

    return re.search(pattern, text) is not None


def matched_terms(text, terms):
    return [
        term for term in terms
        if contains_term(text, term)
    ]


# ============================================================
# 2. VOCABULAIRE JURIDIQUE
# ============================================================

LEGAL_TERMS = [

    # Général
    "legal",
    "law",
    "laws",
    "juridical",
    "juridique",
    "juridiques",
    "droit",

    # Législation
    "legislation",
    "legislative",
    "statute",
    "statutes",
    "statutory",
    "regulation",
    "regulations",
    "regulatory",
    "ordinance",
    "directive",

    # Justice / jurisprudence
    "court",
    "courts",
    "judicial",
    "judiciary",
    "judgment",
    "judgments",
    "judgement",
    "judgements",
    "ruling",
    "rulings",
    "jurisprudence",
    "case law",

    # Autres objets juridiques
    "contract",
    "contracts",
    "constitution",
    "constitutional",
    "treaty",
    "tribunal",
    "parliamentary",

    # Codes
    "criminal code",
    "civil code",
    "penal code",
    "code penal",
    "code civil",
]


# ============================================================
# 3. ACL-S1 : FRANÇAIS EXPLICITE
# ============================================================

FRENCH_TERMS = [
    "french",
    "francais",
    "francophone",
    "francophones",
]


# ============================================================
# 4. ACL-S2 : JURIDICTIONS FRANCOPHONES
# ============================================================

FRANCOPHONE_JURISDICTIONS = [

    # France
    "france",

    # Canada / Québec
    "quebec",
    "canada",
    "canadian",

    # Europe francophone
    "belgium",
    "belgian",
    "switzerland",
    "swiss",
    "luxembourg",

    # Afrique francophone ciblée
    "morocco",
    "moroccan",
    "algeria",
    "algerian",
    "tunisia",
    "tunisian",
    "senegal",
    "senegalese",
]


# ============================================================
# 5. ACL-S3 : MULTILINGUE JURIDIQUE
# ============================================================

MULTILINGUAL_TERMS = [
    "multilingual",
    "multi lingual",
    "cross lingual",
    "crosslingual",
    "multilingualism",
]


# ============================================================
# 6. CHARGEMENT OFFICIEL ACL
# ============================================================

print("Chargement de ACL Anthology...")

anthology = Anthology.from_repo()

# Accélère l'itération complète
anthology.load_all()

print("Métadonnées ACL chargées.")


# ============================================================
# 7. RECHERCHE
# ============================================================

results = {}

for paper in anthology.papers():

    # Retirer front matter
    if paper.is_frontmatter:
        continue

    # Retirer les documents supprimés/rétractés
    if paper.is_deleted:
        continue

    # ----------------------------
    # Date
    # ----------------------------

    try:
        year = int(paper.year)
    except (TypeError, ValueError):
        continue

    if year > 2025:
        continue

    # ----------------------------
    # Titre
    # ----------------------------

    title = str(paper.title) if paper.title else ""

    # ----------------------------
    # Résumé
    # ----------------------------

    abstract = str(paper.abstract) if paper.abstract else ""

    # Recherche Title + Abstract
    searchable = normalize(title + " " + abstract)

    # ----------------------------
    # Correspondances
    # ----------------------------

    legal_matches = matched_terms(
        searchable,
        LEGAL_TERMS
    )

    # Sans composante juridique -> hors recherche
    if not legal_matches:
        continue

    french_matches = matched_terms(
        searchable,
        FRENCH_TERMS
    )

    jurisdiction_matches = matched_terms(
        searchable,
        FRANCOPHONE_JURISDICTIONS
    )

    multilingual_matches = matched_terms(
        searchable,
        MULTILINGUAL_TERMS
    )

    families = []

    # ACL-S1
    if french_matches:
        families.append("ACL-S1_French")

    # ACL-S2
    if jurisdiction_matches:
        families.append("ACL-S2_Jurisdiction")

    # ACL-S3
    if multilingual_matches:
        families.append("ACL-S3_Multilingual")

    # Aucune de nos trois stratégies
    if not families:
        continue

    # ----------------------------
    # Auteurs
    # ----------------------------

    authors = []

    for author in paper.authors:
        try:
            authors.append(author.name.as_full())
        except Exception:
            authors.append(str(author.name))

    # ----------------------------
    # Sauvegarde UNIQUE par ACL ID
    # ----------------------------

    results[paper.full_id] = {

        "paper": paper,

        "acl_id": paper.full_id,

        "title": title,

        "authors": "; ".join(authors),

        "year": year,

        "doi": paper.doi or "",

        "url": str(paper.web_url),

        "abstract": abstract,

        "abstract_available":
            "Oui" if abstract.strip() else "Non",

        "families": families,

        "legal_matches": legal_matches,

        "french_matches": french_matches,

        "jurisdiction_matches":
            jurisdiction_matches,

        "multilingual_matches":
            multilingual_matches,
    }


# ============================================================
# 8. STATISTIQUES
# ============================================================

print("\n======================================")
print("RESULTATS")
print("======================================")

print(
    "Publications ACL uniques :",
    len(results)
)


family_counts = Counter()

for item in results.values():
    for family in item["families"]:
        family_counts[family] += 1


print("\nRésultats par stratégie :")

for family in [
    "ACL-S1_French",
    "ACL-S2_Jurisdiction",
    "ACL-S3_Multilingual"
]:
    print(
        family,
        ":",
        family_counts[family]
    )


# ============================================================
# 9. EXPORT CSV
# ============================================================

csv_filename = "ACL_candidates_legal_french_2025.csv"


with open(
    csv_filename,
    "w",
    newline="",
    encoding="utf-8-sig"
) as f:

    writer = csv.writer(f)

    writer.writerow([
        "ACL_ID",
        "Title",
        "Authors",
        "Year",
        "DOI",
        "URL",
        "Abstract_available",
        "Search_family",
        "Legal_matches",
        "French_matches",
        "Jurisdiction_matches",
        "Multilingual_matches",
        "Abstract"
    ])

    for item in results.values():

        writer.writerow([

            item["acl_id"],

            item["title"],

            item["authors"],

            item["year"],

            item["doi"],

            item["url"],

            item["abstract_available"],

            "; ".join(item["families"]),

            "; ".join(item["legal_matches"]),

            "; ".join(item["french_matches"]),

            "; ".join(
                item["jurisdiction_matches"]
            ),

            "; ".join(
                item["multilingual_matches"]
            ),

            item["abstract"]
        ])


# ============================================================
# 10. EXPORT BIBTEX
# ============================================================

bib_filename = "ACL_candidates_legal_french_2025.bib"


with open(
    bib_filename,
    "w",
    encoding="utf-8"
) as f:

    for item in results.values():

        try:

            f.write(
                item["paper"].to_bibtex(
                    with_abstract=True
                )
            )

            f.write("\n\n")

        except Exception as e:

            print(
                "Erreur BibTeX :",
                item["acl_id"],
                e
            )


# ============================================================
# 11. JOURNAL DE RECHERCHE
# ============================================================

log_filename = "ACL_search_summary.csv"


with open(
    log_filename,
    "w",
    newline="",
    encoding="utf-8-sig"
) as f:

    writer = csv.writer(f)

    writer.writerow([
        "Search_ID",
        "Description",
        "Records"
    ])

    writer.writerow([
        "ACL-S1",
        "Legal AND French/francophone",
        family_counts["ACL-S1_French"]
    ])

    writer.writerow([
        "ACL-S2",
        "Legal AND francophone jurisdiction",
        family_counts["ACL-S2_Jurisdiction"]
    ])

    writer.writerow([
        "ACL-S3",
        "Legal AND multilingual/cross-lingual",
        family_counts["ACL-S3_Multilingual"]
    ])

    writer.writerow([
        "UNION",
        "Unique ACL publications <= 2025",
        len(results)
    ])


print("\n======================================")
print("EXPORT TERMINE")
print("======================================")

print(csv_filename)
print(bib_filename)
print(log_filename)