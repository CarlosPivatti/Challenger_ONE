import re
import unicodedata


SAFETY_TERMS = {
    "acidente",
    "acidentes",
    "agente quimico",
    "agentes quimicos",
    "brigada",
    "cat",
    "cipa",
    "combate a incendio",
    "emergencia",
    "epi",
    "ergonomia",
    "incendio",
    "insalubridade",
    "nr",
    "norma regulamentadora",
    "periculosidade",
    "prevencao",
    "protecao coletiva",
    "protecao individual",
    "risco ocupacional",
    "riscos ocupacionais",
    "seguranca",
    "seguranca do trabalho",
    "seguranca ocupacional",
    "trabalho em altura",
    "treinamento de seguranca",
}


def normalize_query(query):
    normalized = unicodedata.normalize("NFKD", query.lower())
    return "".join(
        character
        for character in normalized
        if not unicodedata.combining(character)
    )


def is_safety_query(query):
    normalized = normalize_query(query)
    words = set(re.findall(r"[a-z0-9]+", normalized))
    return any(
        term in normalized or term in words
        for term in SAFETY_TERMS
    )
