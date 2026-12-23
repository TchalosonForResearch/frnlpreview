# ============================================================
# RECHERCHE COMPLEMENTAIRE HAL
# Legal NLP francophone
#
# Stratégies :
# HAL-S1 = NLP AND juridique AND français
# HAL-S2 = NLP AND juridique AND juridictions francophones
# HAL-S3 = NLP AND juridique AND multilingue/cross-lingual
#
# Champs retenus pour la décision finale :
# TITLE + ABSTRACT + KEYWORDS
#
# Période : <= 31 décembre 2025
#
# Les thèses/HDR/mémoires sont récupérés mais placés
# dans un fichier supplémentaire, hors corpus principal.
# ============================================================

import requests
import pandas as pd
import re
import unicodedata
import time
from collections import defaultdict


# ============================================================
# 1. CONFIGURATION
# ============================================================

API_URL = "https://api.archives-ouvertes.fr/search/"

MAX_YEAR = 2025

ROWS = 500

DEGREE_TYPES = {
    "THESE",
    "HDR",
    "MEM"
}


# ============================================================
# 2. VOCABULAIRE NLP
# ============================================================

NLP_TERMS = [

    "natural language processing",
    "traitement automatique du langage",
    "NLP",
    "TAL",
    "computational linguistics",
    "linguistique computationnelle",

    "language model",
    "language models",
    "modèle de langue",
    "modèles de langue",

    "large language model",
    "large language models",
    "LLM",
    "LLMs",

    "BERT",
    "CamemBERT",
    "transformer",
    "transformers",

    "information extraction",
    "extraction d'information",

    "named entity recognition",
    "reconnaissance d'entités",
    "NER",

    "text classification",
    "classification de texte",
    "classification de textes",

    "information retrieval",
    "recherche d'information",

    "question answering",
    "question-réponse",

    "summarization",
    "automatic summarization",
    "résumé automatique",

    "machine translation",
    "traduction automatique",

    "anonymization",
    "anonymisation",
    "pseudonymization",
    "pseudonymisation",

    "semantic search",
    "recherche sémantique",

    "text mining",
    "textual entailment",

    "retrieval augmented generation",
    "RAG",
]


# ============================================================
# 3. VOCABULAIRE JURIDIQUE
# ============================================================

LEGAL_TERMS = [

    "legal",
    "law",
    "laws",

    "juridique",
    "juridiques",
    "droit",

    "judicial",
    "judiciary",
    "judiciaire",

    "court",
    "courts",
    "tribunal",
    "tribunaux",

    "case law",
    "jurisprudence",

    "judgment",
    "judgments",
    "judgement",
    "judgements",
    "jugement",
    "jugements",

    "ruling",
    "rulings",

    "legislation",
    "législation",

    "statute",
    "statutes",
    "statutory",

    "regulation",
    "regulations",
    "réglementation",

    "contract",
    "contracts",
    "contrat",
    "contrats",

    "legal text",
    "legal texts",
    "texte juridique",
    "textes juridiques",

    "judicial decision",
    "judicial decisions",
    "décision judiciaire",
    "décisions judiciaires",

    "criminal law",
    "droit pénal",

    "civil law",
    "droit civil",

    "penal code",
    "code pénal",

    "civil code",
    "code civil",

    "constitution",
    "constitutional",

    "treaty",
    "treaties",

    "directive",
    "directives"
]


# ============================================================
# 4. HAL-S1 : FRANÇAIS EXPLICITE
# ============================================================

FRENCH_TERMS = [
    "French",
    "français",
    "française",
    "françaises",
    "francophone",
    "francophones"
]


# ============================================================
# 5. HAL-S2 : JURIDICTIONS FRANCOPHONES
# ============================================================

JURISDICTION_TERMS = [

    "France",

    "Québec",
    "Quebec",

    "Canada",
    "Canadian",

    "Belgique",
    "Belgium",
    "Belgian",

    "Suisse",
    "Switzerland",
    "Swiss",

    "Luxembourg",

    "Maroc",
    "Morocco",
    "Moroccan",

    "Algérie",
    "Algeria",
    "Algerian",

    "Tunisie",
    "Tunisia",
    "Tunisian",

    "Sénégal",
    "Senegal",
    "Senegalese"
]


# ============================================================
# 6. HAL-S3 : MULTILINGUE
# ============================================================

MULTILINGUAL_TERMS = [

    "multilingual",
    "multi-lingual",
    "multilingue",
    "multilingues",

    "cross-lingual",
    "crosslingual",

    "cross-language",

    "plurilingual",
    "plurilingue"
]


# ============================================================
# 7. NORMALISATION
# ============================================================

def normalize(text):

    if text is None:
        return ""

    if isinstance(text, list):
        text = " ".join(str(x) for x in text)

    text = str(text).lower()

    # Suppression des accents
    text = unicodedata.normalize("NFKD", text)

    text = "".join(
        char for char in text
        if not unicodedata.combining(char)
    )

    # Ponctuation -> espaces
    text = re.sub(
        r"[^a-z0-9]+",
        " ",
        text
    )

    text = re.sub(
        r"\s+",
        " ",
        text
    ).strip()

    return text


def contains_term(text, term):

    text = normalize(text)
    term = normalize(term)

    pattern = (
        r"(?<!\w)"
        + re.escape(term)
        + r"(?!\w)"
    )

    return (
        re.search(pattern, text)
        is not None
    )


def get_matches(text, terms):

    return [
        term
        for term in terms
        if contains_term(text, term)
    ]


# ============================================================
# 8. GESTION DES CHAMPS HAL
# ============================================================

def value_to_text(value):

    if value is None:
        return ""

    if isinstance(value, list):
        return "; ".join(
            str(x)
            for x in value
        )

    return str(value)


def get_field(doc, field):

    return value_to_text(
        doc.get(field, "")
    )


# ============================================================
# 9. CONSTRUCTION DES BLOCS SOLR
# ============================================================

def solr_group(terms):

    # On met les expressions entre guillemets.
    safe_terms = []

    for term in terms:

        term = str(term).replace(
            '"',
            '\\"'
        )

        safe_terms.append(
            f'"{term}"'
        )

    return (
        "("
        + " OR ".join(safe_terms)
        + ")"
    )


NLP_SOLR = solr_group(NLP_TERMS)
LEGAL_SOLR = solr_group(LEGAL_TERMS)

FRENCH_SOLR = solr_group(FRENCH_TERMS)
JURIS_SOLR = solr_group(JURISDICTION_TERMS)
MULTI_SOLR = solr_group(MULTILINGUAL_TERMS)


SEARCHES = {

    "HAL-S1_French":
        f"text:{NLP_SOLR} "
        f"AND text:{LEGAL_SOLR} "
        f"AND text:{FRENCH_SOLR}",

    "HAL-S2_Jurisdiction":
        f"text:{NLP_SOLR} "
        f"AND text:{LEGAL_SOLR} "
        f"AND text:{JURIS_SOLR}",

    "HAL-S3_Multilingual":
        f"text:{NLP_SOLR} "
        f"AND text:{LEGAL_SOLR} "
        f"AND text:{MULTI_SOLR}"
}


# ============================================================
# 10. REQUETE API AVEC CURSEUR
# ============================================================

def fetch_hal(query):

    documents = []

    cursor = "*"

    while True:

        params = {

            "q": query,

            # Année de publication
            "fq":
                f"producedDateY_i:[* TO {MAX_YEAR}]",

            "rows": ROWS,

            "wt": "json",

            # On récupère les métadonnées disponibles
            "fl": "*",

            # nécessaire pour cursorMark
            "sort": "docid asc",

            "cursorMark": cursor
        }

        response = requests.get(
            API_URL,
            params=params,
            timeout=90
        )

        response.raise_for_status()

        data = response.json()

        batch = (
            data
            .get("response", {})
            .get("docs", [])
        )

        documents.extend(batch)

        next_cursor = data.get(
            "nextCursorMark"
        )

        print(
            f"  + {len(batch)} résultats "
            f"(total récupéré : {len(documents)})"
        )

        if (
            not batch
            or next_cursor is None
            or next_cursor == cursor
        ):
            break

        cursor = next_cursor

        # Petite pause respectueuse de l'API
        time.sleep(0.2)

    return documents


# ============================================================
# 11. RECHERCHE DES TROIS FAMILLES
# ============================================================

raw_by_family = {}

for family, query in SEARCHES.items():

    print("\n================================")
    print(f"RECHERCHE : {family}")
    print("================================")

    docs = fetch_hal(query)

    raw_by_family[family] = docs

    print(
        f"{family} brut API : {len(docs)}"
    )


# ============================================================
# 12. VALIDATION LOCALE
#
# IMPORTANT :
# L'API nous donne un ensemble candidat.
#
# Ici nous imposons réellement :
#
# TITLE + ABSTRACT + KEYWORDS
#
# Les autres métadonnées HAL ne peuvent donc pas
# créer artificiellement un résultat.
# ============================================================

union = {}


for family, docs in raw_by_family.items():

    for doc in docs:

        title = get_field(
            doc,
            "title_s"
        )

        abstract = get_field(
            doc,
            "abstract_s"
        )

        keywords = get_field(
            doc,
            "keyword_s"
        )

        searchable = (
            title
            + " "
            + abstract
            + " "
            + keywords
        )

        # ----------------------------
        # NLP
        # ----------------------------

        nlp_matches = get_matches(
            searchable,
            NLP_TERMS
        )

        if not nlp_matches:
            continue

        # ----------------------------
        # JURIDIQUE
        # ----------------------------

        legal_matches = get_matches(
            searchable,
            LEGAL_TERMS
        )

        if not legal_matches:
            continue

        # ----------------------------
        # TROISIEME DIMENSION
        # ----------------------------

        if family == "HAL-S1_French":

            dimension_matches = get_matches(
                searchable,
                FRENCH_TERMS
            )

        elif family == "HAL-S2_Jurisdiction":

            dimension_matches = get_matches(
                searchable,
                JURISDICTION_TERMS
            )

        elif family == "HAL-S3_Multilingual":

            dimension_matches = get_matches(
                searchable,
                MULTILINGUAL_TERMS
            )

        else:

            dimension_matches = []

        if not dimension_matches:
            continue


        # ----------------------------
        # IDENTIFIANT HAL
        # ----------------------------

        hal_id = get_field(
            doc,
            "halId_s"
        )

        docid = get_field(
            doc,
            "docid"
        )

        if hal_id:
            unique_key = hal_id
        else:
            unique_key = f"DOCID_{docid}"


        # ----------------------------
        # CREATION DU RECORD
        # ----------------------------

        if unique_key not in union:

            union[unique_key] = {

                "HAL_ID": hal_id,

                "HAL_docid": docid,

                "Title": title,

                "Authors": get_field(
                    doc,
                    "authFullName_s"
                ),

                "Year": get_field(
                    doc,
                    "producedDateY_i"
                ),

                "DOI": get_field(
                    doc,
                    "doiId_s"
                ),

                "URL": get_field(
                    doc,
                    "uri_s"
                ),

                "Document_type": get_field(
                    doc,
                    "docType_s"
                ),

                "Language": get_field(
                    doc,
                    "language_s"
                ),

                "Journal": get_field(
                    doc,
                    "journalTitle_s"
                ),

                "Conference": get_field(
                    doc,
                    "conferenceTitle_s"
                ),

                "Submit_type": get_field(
                    doc,
                    "submitType_s"
                ),

                "Abstract": abstract,

                "Keywords": keywords,

                "Search_family": set(),

                "NLP_matches": set(),

                "Legal_matches": set(),

                "French_matches": set(),

                "Jurisdiction_matches": set(),

                "Multilingual_matches": set()
            }


        item = union[unique_key]

        item["Search_family"].add(
            family
        )

        item["NLP_matches"].update(
            nlp_matches
        )

        item["Legal_matches"].update(
            legal_matches
        )


        if family == "HAL-S1_French":

            item["French_matches"].update(
                dimension_matches
            )


        elif family == "HAL-S2_Jurisdiction":

            item["Jurisdiction_matches"].update(
                dimension_matches
            )


        elif family == "HAL-S3_Multilingual":

            item["Multilingual_matches"].update(
                dimension_matches
            )


# ============================================================
# 13. CONVERSION EN DATAFRAME
# ============================================================

rows = []

for item in union.values():

    doctype = (
        item["Document_type"]
        .strip()
        .upper()
    )

    is_degree_work = (
        doctype in DEGREE_TYPES
    )

    row = {

        **{
            k: v
            for k, v in item.items()
            if not isinstance(v, set)
        },

        "Search_family":
            "; ".join(
                sorted(
                    item["Search_family"]
                )
            ),

        "NLP_matches":
            "; ".join(
                sorted(
                    item["NLP_matches"]
                )
            ),

        "Legal_matches":
            "; ".join(
                sorted(
                    item["Legal_matches"]
                )
            ),

        "French_matches":
            "; ".join(
                sorted(
                    item["French_matches"]
                )
            ),

        "Jurisdiction_matches":
            "; ".join(
                sorted(
                    item[
                        "Jurisdiction_matches"
                    ]
                )
            ),

        "Multilingual_matches":
            "; ".join(
                sorted(
                    item[
                        "Multilingual_matches"
                    ]
                )
            ),

        "Degree_work":
            (
                "Oui"
                if is_degree_work
                else "Non"
            ),

        "Corpus_policy":
            (
                "Supplément littérature grise"
                if is_degree_work
                else "Candidat corpus principal"
            )
    }

    rows.append(row)


df = pd.DataFrame(rows)


# ============================================================
# 14. TRI
# ============================================================

if not df.empty:

    df["Year_numeric"] = pd.to_numeric(
        df["Year"],
        errors="coerce"
    )

    df = df.sort_values(
        by=[
            "Year_numeric",
            "Title"
        ],
        ascending=[
            True,
            True
        ]
    )

    df = df.drop(
        columns=["Year_numeric"]
    )


# ============================================================
# 15. SEPARATION CORPUS PRINCIPAL / THESES
# ============================================================

main_df = df[
    df["Degree_work"] == "Non"
].copy()


degree_df = df[
    df["Degree_work"] == "Oui"
].copy()


# ============================================================
# 16. EXPORTS
# ============================================================

df.to_csv(
    "HAL_candidates_all_types_2025.csv",
    index=False,
    encoding="utf-8-sig"
)


main_df.to_csv(
    "HAL_candidates_main_legal_french_2025.csv",
    index=False,
    encoding="utf-8-sig"
)


degree_df.to_csv(
    "HAL_degree_works_supplement_2025.csv",
    index=False,
    encoding="utf-8-sig"
)


# ============================================================
# 17. RESUME
# ============================================================

summary = []


for family in SEARCHES.keys():

    raw_count = len(
        raw_by_family[family]
    )

    confirmed_count = sum(
        family in
        item["Search_family"]
        for item in union.values()
    )

    summary.append({

        "Search_ID": family,

        "API_raw_records": raw_count,

        "Confirmed_Title_Abstract_Keywords":
            confirmed_count
    })


summary.append({

    "Search_ID": "UNION_ALL_TYPES",

    "API_raw_records": "",

    "Confirmed_Title_Abstract_Keywords":
        len(df)
})


summary.append({

    "Search_ID": "MAIN_CORPUS_CANDIDATES",

    "API_raw_records": "",

    "Confirmed_Title_Abstract_Keywords":
        len(main_df)
})


summary.append({

    "Search_ID": "DEGREE_WORKS_SUPPLEMENT",

    "API_raw_records": "",

    "Confirmed_Title_Abstract_Keywords":
        len(degree_df)
})


summary_df = pd.DataFrame(summary)


summary_df.to_csv(
    "HAL_search_summary.csv",
    index=False,
    encoding="utf-8-sig"
)


# ============================================================
# 18. AFFICHAGE FINAL
# ============================================================

print("\n======================================")
print("RESULTATS HAL")
print("======================================")

for family in SEARCHES.keys():

    count = sum(
        family in item["Search_family"]
        for item in union.values()
    )

    print(
        f"{family} : {count}"
    )


print(
    "\nUnion HAL tous types :",
    len(df)
)

print(
    "Candidats corpus principal :",
    len(main_df)
)

print(
    "Thèses/HDR/mémoires séparés :",
    len(degree_df)
)


print("\n======================================")
print("FICHIERS CREES")
print("======================================")

print(
    "HAL_candidates_all_types_2025.csv"
)

print(
    "HAL_candidates_main_legal_french_2025.csv"
)

print(
    "HAL_degree_works_supplement_2025.csv"
)

print(
    "HAL_search_summary.csv"
)