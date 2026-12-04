"""Hybrid retrieval: BM25 + character n-gram TF-IDF + latent semantic analysis (LSA).

The three scorers are fused into one score in the range 0..1. The same score is used as the
confidence of the answer: if the best chunk scores below the configured threshold the system
refuses to answer instead of guessing.
"""
import math
import re
from collections import Counter
from dataclasses import dataclass

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

TOKEN_RE = re.compile(r"[a-zA-Z0-9]+")
STOPWORDS = set(
    """a an the and or of to in on at for from by with without about as is are was were be been being do does did
    i me my we our you your he she it its they their this that these those what which who whom when where why how
    can could should would will shall may might must not no yes if then than so such there here into over under
    any all some each per also please tell know need want get got have has had sdu university student students""".split()
)

# Lightweight Russian -> English lexicon so students can ask in Russian over English documents.
RU_EN_LEXICON = {
    "пересдач": "retake FX exam", "пересда": "retake FX exam", "стипенди": "scholarship grant",
    "справк": "reference certificate", "общежити": "dormitory", "оплат": "payment pay tuition",
    "платеж": "payment", "платит": "payment pay", "календар": "academic calendar dates",
    "отчисл": "expulsion", "отпуск": "academic leave", "оценк": "grade", "апелляц": "appeal",
    "диплом": "diploma", "красн": "red honors", "обмен": "exchange mobility", "парол": "password",
    "регистрац": "registration", "срок": "deadline dates", "дедлайн": "deadline dates",
    "когда": "dates", "скидк": "discount", "грант": "grant", "проезд": "travel allowance",
    "поездк": "travel allowance", "почт": "contact e-mail", "контакт": "contact e-mail",
    "режим": "working hours", "график": "working hours", "лет": "summer", "осен": "fall",
    "весн": "spring", "экзамен": "exam", "плагиат": "academic integrity", "честност": "academic integrity",
    "техническ": "technical support helpdesk", "библиотек": "library", "карьер": "career",
    "двойн": "double degree", "отказ": "withdrawal drop", "отмен": "withdrawal drop",
    "удостоверен": "ID card", "студенческ": "student", "медицинск": "medical certificate",
    "стоимост": "cost fee price", "цен": "cost fee price", "занят": "classes start",
    "начинают": "start", "начало": "start", "бухгалтер": "accounting", "пропуск": "attendance",
    "красный": "red honors", "транскрипт": "transcript", "выпускник": "graduate",
    "kaspi": "Kaspi payment", "каспи": "Kaspi payment", "курс": "course", "дисциплин": "course",
    "академ": "academic leave", "флюорограф": "fluorography", "медпункт": "medical service center",
    "кредит": "ECTS credits", "мобильност": "mobility exchange", "инклюзи": "inclusion special needs",
    "книг": "book borrow library", "забол": "medical certificate illness", "болел": "medical certificate illness",
    "ректор": "rector", "эдвайзер": "advisor", "портал": "portal my.sdu.edu.kz", "логин": "login password",
    "фамили": "name surname change", "мед": "medical", "банк": "bank payment", "халык": "Halyk payment",
    "потер": "lost replace", "билет": "ID card", "осень": "fall", "осенн": "fall", "весенн": "spring",
    "выйти": "withdraw withdrawal", "бросить": "withdraw withdrawal",
}
# Kazakh -> English lexicon (Kazakh-specific words and letters)
KK_EN_LEXICON = {
    "емтихан": "exam", "шәкіртақы": "scholarship grant", "төле": "payment pay tuition", "төлем": "payment",
    "демалыс": "academic leave", "үзіліс": "academic leave break", "анықтама": "reference certificate",
    "қайта тапсыр": "retake FX exam", "қайта": "retake", "кітапхана": "library book", "жатақхана": "dormitory",
    "алмасу": "exchange mobility", "тіркел": "registration", "баға": "grade", "күнтізбе": "academic calendar dates",
    "сабақ": "classes", "басталад": "start", "медицина": "medical certificate", "жеңілдік": "discount",
    "оқудан шығ": "expulsion", "шығар": "expulsion", "құпия": "password", "құпиясөз": "password",
    "жоғалт": "lost replace", "куәлік": "ID card", "студенттік": "student", "кредит": "ECTS credits",
    "мерзім": "deadline dates", "қашан": "dates when", "қанша": "how much cost", "бағаны": "grade",
    "апелляция": "appeal", "дипломы": "diploma", "қызыл": "red honors", "ауру": "medical certificate illness",
    "бас тарт": "withdraw withdrawal cost", "курс": "course", "күз": "fall", "көктем": "spring",
    "тұрады": "cost price", "семестр": "semester",
}
CYRILLIC_RE = re.compile(r"[а-яёА-ЯЁәғқңөұүһіӘҒҚҢӨҰҮҺІ]+")
KAZAKH_LETTERS_RE = re.compile(r"[әғқңөұүһіӘҒҚҢӨҰҮҺІ]")
KAZAKH_WORDS = {"қалай", "қандай", "бар", "керек", "ма", "ме", "па", "пе", "ба", "бе", "үшін", "бойынша", "қашан", "қанша", "сәлем"}


def detect_language(text: str) -> str:
    """Return 'kk' (Kazakh), 'ru' (Russian) or 'en'."""
    if KAZAKH_LETTERS_RE.search(text) or KAZAKH_WORDS & set(re.findall(r"[а-яёәғқңөұүһі]+", text.lower())):
        return "kk"
    return "ru" if CYRILLIC_RE.search(text) else "en"


def expand_query(query: str) -> str:
    """Append English equivalents for Russian and Kazakh words found in the query."""
    extra = []
    lowered = query.lower()
    for word in CYRILLIC_RE.findall(lowered):
        for stem_ru, english in RU_EN_LEXICON.items():
            if word.startswith(stem_ru):
                extra.append(english)
        for stem_kk, english in KK_EN_LEXICON.items():
            if " " not in stem_kk and word.startswith(stem_kk):
                extra.append(english)
    for phrase, english in KK_EN_LEXICON.items():
        if " " in phrase and phrase in lowered:
            extra.append(english)
    return (query + " " + " ".join(extra)).strip() if extra else query


def stem(word: str) -> str:
    w = word.lower()
    if w.endswith("ies") and len(w) > 4:
        w = w[:-3] + "y"
    elif re.search(r"(sses|xes|ches|shes|zes)$", w):
        w = w[:-2]
    elif w.endswith("s") and not w.endswith("ss") and len(w) > 3:
        w = w[:-1]
    if w.endswith("ing") and len(w) > 5:
        w = w[:-3]
    elif w.endswith("ed") and len(w) > 4:
        w = w[:-2]
    if w.endswith("e") and len(w) > 3:
        w = w[:-1]
    return w


def tokenize(text: str) -> list[str]:
    return [stem(t) for t in TOKEN_RE.findall(text.lower()) if t not in STOPWORDS and len(t) > 1]


@dataclass
class Chunk:
    id: int
    slug: str
    title: str
    category: str
    heading: str
    text: str
    source_url: str

    @property
    def index_text(self) -> str:
        # Title and heading are repeated so that they weigh more than ordinary body words.
        return f"{self.title}. {self.heading}. {self.heading}. {self.text}"


@dataclass
class Hit:
    chunk: Chunk
    score: float
    bm25: float
    char: float
    lsa: float


class BM25:
    def __init__(self, docs_tokens: list[list[str]], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.n = len(docs_tokens)
        self.dl = [len(d) for d in docs_tokens]
        self.avgdl = sum(self.dl) / max(1, self.n)
        self.tf = [Counter(d) for d in docs_tokens]
        df: Counter = Counter()
        for d in docs_tokens:
            df.update(set(d))
        self.idf = {t: math.log(1 + (self.n - c + 0.5) / (c + 0.5)) for t, c in df.items()}
        self.max_idf = math.log(1 + (self.n + 0.5) / 0.5)

    def score(self, query_tokens: list[str]) -> tuple[np.ndarray, float]:
        """Return raw BM25 scores and the theoretical upper bound for this query.
        Unknown query words count with the maximal idf, so that off-topic questions get a low ratio."""
        scores = np.zeros(self.n)
        upper = 0.0
        for term in set(query_tokens):
            idf = self.idf.get(term, self.max_idf)
            upper += idf * (self.k1 + 1)
            if term not in self.idf:
                continue
            for i, tf in enumerate(self.tf):
                f = tf.get(term, 0)
                if f:
                    denom = f + self.k1 * (1 - self.b + self.b * self.dl[i] / self.avgdl)
                    scores[i] += idf * f * (self.k1 + 1) / denom
        return scores, upper


class HybridRetriever:
    W_BM25, W_CHAR, W_LSA = 0.55, 0.25, 0.20

    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks
        texts = [c.index_text for c in chunks]
        self.bm25 = BM25([tokenize(t) for t in texts])
        self.char_vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)
        self.char_matrix = self.char_vec.fit_transform(texts)
        self.word_vec = TfidfVectorizer(tokenizer=tokenize, lowercase=False, token_pattern=None, sublinear_tf=True)
        word_matrix = self.word_vec.fit_transform(texts)
        n_comp = max(2, min(60, word_matrix.shape[1] - 1, word_matrix.shape[0] - 1))
        self.svd = TruncatedSVD(n_components=n_comp, random_state=42)
        self.lsa_matrix = normalize(self.svd.fit_transform(word_matrix))

    def search(self, query: str, top_k: int = 5, category: str | None = None) -> list[Hit]:
        q_tokens = tokenize(query)
        if not q_tokens:
            return []
        bm25_raw, upper = self.bm25.score(q_tokens)
        bm25_ratio = bm25_raw / upper if upper else bm25_raw
        char_cos = (self.char_matrix @ self.char_vec.transform([query]).T).toarray().ravel()
        q_lsa = normalize(self.svd.transform(self.word_vec.transform([query])))
        lsa_cos = np.clip(self.lsa_matrix @ q_lsa.ravel(), 0, 1)
        char_scaled = np.clip(char_cos / 0.35, 0, 1)
        fused = self.W_BM25 * np.clip(bm25_ratio, 0, 1) + self.W_CHAR * char_scaled + self.W_LSA * lsa_cos
        order = np.argsort(-fused)
        hits: list[Hit] = []
        for i in order:
            chunk = self.chunks[i]
            if category and chunk.category != category:
                continue
            hits.append(Hit(chunk, float(fused[i]), float(bm25_ratio[i]), float(char_cos[i]), float(lsa_cos[i])))
            if len(hits) == top_k:
                break
        return hits
