# ============================================================
# RECHERCHE HAL - CORPUS SCIENTIFIQUE PRINCIPAL
# Legal NLP francophone
#
# Types documentaires autorisés :
# ART    = article de revue
# COMM   = communication / article de conférence
# COUV   = chapitre d'ouvrage
# POSTER = poster scientifique
#
# Tous les autres types sont exclus.
#
# Stratégies :
# HAL-S1 = NLP AND juridique AND français
# HAL-S2 = NLP AND juridique AND juridictions francophones
# HAL-S3 = NLP AND juridique AND multilingue/cross-lingual
#
# Champs vérifiés localement :
# TITLE + ABSTRACT + KEYWORDS
#
# Période : <= 31 décembre 2025
# ============================================================

import requests
import pandas as pd
import re
import unicodedata
import time


# ============================================================
# 1. CONFIGURATION
# ============================================================

API_URL = "https://api.archives-ouvertes.fr/search/"

MAX_YEAR = 2025
ROWS = 500


# ============================================================
# 2. TYPES DOCUMENTAIRES AUTORISÉS
# ============================================================

ALLOWED_DOC_TYPES = {
    "ART": "Article de revue",
    "COMM": "Communication / conférence",
    "COUV": "Chapitre d'ouvrage",
    "POSTER": "Poster scientifique"
}


# ============================================================
# 3. VOCABULAIRE NLP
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
    "RAG"
]


# ============================================================
# 4. VOCABULAIRE JURIDIQUE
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
# 5. HAL-S1 : FRANÇAIS EXPLICITE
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
# 6. HAL-S2 : JURIDICTIONS FRANCOPHONES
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
# 7. HAL-S3 : MULTILINGUE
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
# 8. NORMALISATION
# ============================================================

def normalize(text):

    if text is None:
        return ""

    if isinstance(text, list):
        text = " ".join(str(x) for x in text)

    text = str(text).lower()

    text = unicodedata.normalize(
        "NFKD",
        text
    )

    text = "".join(
        char
        for char in text
        if not unicodedata.combining(char)
    )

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

    return re.search(
        pattern,
        text
    ) is not None


def get_matches(text, terms):

    return [
        term
        for term in terms
        if contains_term(text, term)
    ]


# ============================================================
# 9. GESTION DES CHAMPS HAL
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
# 10. CONSTRUCTION DES BLOCS SOLR
# ============================================================

def solr_group(terms):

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
# 11. REQUÊTE API HAL
# ============================================================

def fetch_hal(query):

    documents = []

    cursor = "*"

    while True:

        params = [

            ("q", query),

            # Période
            (
                "fq",
                f"producedDateY_i:[* TO {MAX_YEAR}]"
            ),

            # TYPES DOCUMENTAIRES AUTORISÉS
            (
                "fq",
                "docType_s:(ART OR COMM OR COUV OR POSTER)"
            ),

            ("rows", ROWS),

            ("wt", "json"),

            ("fl", "*"),

            ("sort", "docid asc"),

            ("cursorMark", cursor)
        ]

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

        time.sleep(0.2)

    return documents


# ============================================================
# 12. RECHERCHE DES TROIS FAMILLES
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
# 13. VALIDATION LOCALE
#
# Vérification uniquement sur :
# TITLE + ABSTRACT + KEYWORDS
#
# + seconde vérification du type documentaire.
# ============================================================

union = {}


for family, docs in raw_by_family.items():

    for doc in docs:

        # --------------------------------------------
        # TYPE DOCUMENTAIRE
        # --------------------------------------------

        doc_type = get_field(
            doc,
            "docType_s"
        ).strip().upper()

        # Sécurité :
        # tout autre type est exclu
        if doc_type not in ALLOWED_DOC_TYPES:
            continue


        # --------------------------------------------
        # TEXTE RECHERCHABLE
        # --------------------------------------------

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


        # --------------------------------------------
        # NLP
        # --------------------------------------------

        nlp_matches = get_matches(
            searchable,
            NLP_TERMS
        )

        if not nlp_matches:
            continue


        # --------------------------------------------
        # JURIDIQUE
        # --------------------------------------------

        legal_matches = get_matches(
            searchable,
            LEGAL_TERMS
        )

        if not legal_matches:
            continue


        # --------------------------------------------
        # TROISIÈME DIMENSION
        # --------------------------------------------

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


        # --------------------------------------------
        # IDENTIFIANT
        # --------------------------------------------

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


        # --------------------------------------------
        # CRÉATION DU RECORD
        # --------------------------------------------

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

                "Document_type": doc_type,

                "Document_type_label":
                    ALLOWED_DOC_TYPES.get(
                        doc_type,
                        ""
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
# 14. CONVERSION EN DATAFRAME
# ============================================================

rows = []


for item in union.values():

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
                    item["Jurisdiction_matches"]
                )
            ),

        "Multilingual_matches":
            "; ".join(
                sorted(
                    item["Multilingual_matches"]
                )
            )
    }

    rows.append(row)


df = pd.DataFrame(rows)


# ============================================================
# 15. TRI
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
# 16. EXPORT CORPUS HAL SCIENTIFIQUE
# ============================================================

df.to_csv(

    "HAL_candidates_scientific_legal_french_2025.csv",

    index=False,

    encoding="utf-8-sig"
)


# ============================================================
# 17. DISTRIBUTION PAR TYPE DOCUMENTAIRE
# ============================================================

if not df.empty:

    type_distribution = (

        df[
            [
                "Document_type",
                "Document_type_label"
            ]
        ]

        .value_counts()

        .reset_index(
            name="Nombre"
        )
    )

else:

    type_distribution = pd.DataFrame(
        columns=[
            "Document_type",
            "Document_type_label",
            "Nombre"
        ]
    )


type_distribution.to_csv(

    "HAL_document_type_distribution.csv",

    index=False,

    encoding="utf-8-sig"
)


# ============================================================
# 18. RÉSUMÉ PAR STRATÉGIE
# ============================================================

summary = []


for family in SEARCHES.keys():

    raw_count = len(
        raw_by_family[family]
    )

    confirmed_count = sum(

        family in item["Search_family"]

        for item in union.values()
    )

    summary.append({

        "Search_ID": family,

        "API_records_allowed_types":
            raw_count,

        "Confirmed_Title_Abstract_Keywords":
            confirmed_count
    })


summary.append({

    "Search_ID":
        "UNION_HAL_SCIENTIFIC",

    "API_records_allowed_types":
        "",

    "Confirmed_Title_Abstract_Keywords":
        len(df)
})


summary_df = pd.DataFrame(
    summary
)


summary_df.to_csv(

    "HAL_search_summary_scientific.csv",

    index=False,

    encoding="utf-8-sig"
)


# ============================================================
# 19. AFFICHAGE FINAL
# ============================================================

print("\n======================================")
print("RESULTATS HAL - TYPES SCIENTIFIQUES")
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
    "\nUnion HAL scientifique :",
    len(df)
)


print("\n======================================")
print("DISTRIBUTION TYPES DOCUMENTAIRES")
print("======================================")

print(
    type_distribution.to_string(
        index=False
    )
)


print("\n======================================")
print("TYPES AUTORISES")
print("======================================")

for code, label in ALLOWED_DOC_TYPES.items():

    print(
        f"{code} = {label}"
    )


print("\n======================================")
print("FICHIERS CREES")
print("======================================")

print(
    "HAL_candidates_scientific_legal_french_2025.csv"
)

print(
    "HAL_document_type_distribution.csv"
)

print(
    "HAL_search_summary_scientific.csv"
)