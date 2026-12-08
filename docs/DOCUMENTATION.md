# Project Documentation: AI-Powered University Process Knowledge Hub

**SDU University (Suleyman Demirel University)** · ISIS course project #15 · Practice group: 11-P

### Project team

| Team member | Role in the project | Contact |
|---|---|---|
| Shynggys Khabilbol | Team leader, back-end developer (sections 1, 3, 6: REST API, retrieval, RAG) | 240103069@sdu.edu.kz |
| Ramazan Bilet | Front-end developer, UI/UX designer (section 5: interface, mock-ups, screenshots) | 240103082@sdu.edu.kz |
| Nurlykhan Kairat | QA engineer, tester (section 7: unit, integration, acceptance and browser tests) | 240103047@sdu.edu.kz |
| Orynbassar Spabek | Data and knowledge-base engineer, business analyst (sections 2, 4, 8: user stories, data model, corpus, maintenance plan) | 230103356@sdu.edu.kz |

| | |
|---|---|
| Working system | [sdu-knowledge-hub.onrender.com](https://sdu-knowledge-hub.onrender.com) |
| Source code | [github.com/imtheduckest/Project-Management-Final](https://github.com/imtheduckest/Project-Management-Final) |
| API reference (Swagger) | [sdu-knowledge-hub.onrender.com/docs](https://sdu-knowledge-hub.onrender.com/docs) |
| Figma mock-up: website | [Website design](https://www.figma.com/design/nwMqBWYJhwNXFMAXv6PlRT/Untitled?node-id=0-1&t=ITKr3BEJ5KySPJn6-1) |
| Figma mock-up: mobile | [Mobile design](https://www.figma.com/design/EtiKQeGwSt1hLDkZeyCzLj/Untitled?node-id=0-1&t=D069e2WAnhimtpCa-1) |
| Demo and usability test video | [Team video](https://youtu.be/wtLJVXpXdwE) |

The project in numbers (generated from the code and the test results when the document is built):

<!-- AUTO:stats -->
| Metric | Value |
|---|---|
| Documents in the knowledge base | 21 |
| Chunks (retrieval units) | 86 |
| Document categories | 10 |
| REST API endpoints | 17 |
| Automated tests (pytest) | 65 of 65 pass |
| Browser walkthrough tasks | 16 of 16 pass |
| Correct source cited (gold set) | 91.8% of 49 questions |
| Back-end code (Python) | 1093 lines |
| Front-end code (HTML, CSS, JS) | 1206 lines |
| Test code | 1013 lines |
| Built from commit | 6003d92 (feature/ui-redesign-gemini), 08 December 2026 |
<!-- /AUTO -->

**Contents:** 1. Requirements; 2. Main functions; 3. Architecture; 4. Data model; 5. UI design; 6. Software development; 7. Testing; 8. Maintenance; Appendices A–B.

<!-- pagebreak -->

## 1. Project Requirements Specification

### 1.1 Project overview

SDU rules are spread over dozens of web pages, PDF regulations and the student handbook. Students ask the same
questions again and again at the Student Service Center (SSC), the dean's office and the advisors: how to retake an FX
exam, which GPA keeps the scholarship, how to pay through Kaspi, when the semester starts.

The **SDU Process Knowledge Hub** is a web application where students and staff ask such questions in plain English,
Russian or Kazakh and get a short answer built **only** from official SDU documents. Every statement of the answer
carries a numbered citation [n] that opens the original passage and the link to the official page. When the
documents do not contain the answer, the system says so and points to the SSC instead of guessing.

The system is a Retrieval-Augmented Generation (RAG) service:

1. official documents are stored as Markdown files with their source link and split into chunks by section;
2. a question is detected for language, expanded with English equivalents of Russian and Kazakh words and matched
   against the chunks by a hybrid retriever (BM25 + character n-gram TF-IDF + latent semantic analysis);
3. the best chunks are given to Google Gemini, which writes a short answer with citations in the language of the
   question; without a model (or if the model fails or cites nothing) an extractive answer is assembled from the
   source sentences, so the service always works;
4. if the best chunk scores below a confidence threshold, the system refuses to answer.

Students can use the hub anonymously or sign in with their `@sdu.edu.kz` Google account to keep their history on all
devices. Administrators add documents and watch usage analytics, including the questions the hub could not answer.

### Technology implementation

| Required technology | Implementation in this project |
|---|---|
| Document retrieval | Markdown documents with front matter are split into section chunks (up to 110 words) and stored in SQLite. The hybrid retriever returns the top chunks for a question or a keyword search, optionally filtered by category. |
| Semantic search | Hybrid score of BM25 (exact words), character n-gram TF-IDF (typos and word forms) and latent semantic analysis (related words). Russian and Kazakh words are expanded with English equivalents, so questions in all three languages find the English documents. Dense multilingual embeddings are planned (section 8). |
| Retrieval-Augmented Generation | Google Gemini receives only the retrieved chunks and must cite them. If the model fails or cites nothing, an extractive answer is built from the source sentences. |
| Question answering | POST /api/ask returns the answer, the answered flag, the confidence and the citations. The language is detected automatically (English, Russian, Kazakh); up to 6 previous turns are used for follow-up questions. |
| Source-based responses | Every answer has [n] markers; each citation has the document title, section, category, original passage and the link to the official page. Below the confidence threshold (MIN_CONFIDENCE, 0.50 by default) the system refuses to answer. |

Even the official pages sometimes give two wordings for the same rule (for example, the withdrawal fee timing and the scholarship grade threshold), so every answer links to the page it came from.

### 1.2 User / stakeholder requirements (user stories)

Actors: **Student** (also applicants and any visitor), **Staff** (advisors, SSC and dean's office employees who answer
students), **Administrator** (knowledge manager who maintains the documents).

| # | Type | Definition | Related to | Status |
|---|---|---|---|---|
| 1 | User | **Work area 1: asking questions** | | |
| US1.1 | User | Ask a question in natural language and get a clear answer | Student, Staff | Implemented |
| US1.2 | User | See the sources behind every answer (document, section, passage, official link) | Student, Staff | Implemented |
| US1.3 | User | Ask in Russian | Student | Implemented |
| US1.4 | User | Search the documents by keywords with a category filter | Student, Staff | Implemented |
| US1.5 | User | Start with suggested popular questions | Student | Implemented |
| US1.6 | User | Rate an answer (helpful / not helpful) with a comment | Student, Staff | Implemented |
| US1.7 | User | Ask a follow-up question in the same conversation | Student, Staff | Implemented |
| US1.8 | User | Use the hub in Kazakh | Student | Implemented |
| US1.9 | User | Browse frequently asked questions by topic | Student | Implemented |
| US1.10 | User | Reopen previous conversations | Student | Implemented |
| US1.11 | User | Sign in with the SDU Google account so the history is kept on all devices | Student, Staff | Implemented |
| 2 | User | **Work area 2: staff answering students** | | |
| US2.1 | User | Get an honest "not found" with a contact instead of an invented answer | Staff, Student | Implemented |
| US2.2 | User | Open the full text of an official document | Staff, Student | Implemented |
| 3 | Administrator | **Work area 3: knowledge management** | | |
| US3.1 | Administrator | Add or update a document so that it is used for answers immediately | Administrator | Implemented |
| US3.2 | Administrator | See usage analytics: questions, answered rate, unanswered questions, ratings, users | Administrator | Implemented |
| US3.3 | Administrator | Admin functions are available only to administrators | Administrator | Implemented |
| US3.4 | Administrator | Keep document versions and validity dates; archive outdated documents | Administrator | Planned (release 3) |
| US3.5 | Administrator | Edit FAQ entries and roles from the admin page | Administrator | Planned (release 3) |

### 1.3 Functional system requirements

| # | Type | Definition | Related to | Verified by |
|---|---|---|---|---|
| FR1 | Functional | The system shall accept a free-text question (3-500 characters) and return an answer built only from the retrieved document chunks | US1.1 | `test_us1_1`, `test_it_2` |
| FR2 | Functional | Each answer shall cite its sources as [n]; each citation shall contain the document title, section, original passage and official link | US1.2 | `test_us1_2`, `test_ut_qa_2` |
| FR3 | Functional | If the best source scores below the confidence threshold (MIN_CONFIDENCE), the system shall not answer and shall give the SSC contact in the language of the question | US2.1 | `test_us2_1`, `test_at_lang_4` |
| FR4 | Functional | The system shall detect English, Russian and Kazakh and answer in the same language | US1.3, US1.8 | `test_ut_lang_1`, `test_us1_3`, `test_at_lang_3` |
| FR5 | Functional | The system shall provide hybrid keyword + semantic search with a category filter | US1.4 | `test_us1_4`, `test_ut_ret_7` |
| FR6 | Functional | The system shall show suggested questions and an FAQ grouped by topic in three languages | US1.5, US1.9 | `test_us1_5`, `test_api_faq_1`, `test_at_faq_2` |
| FR7 | Functional | The system shall store a rating and a comment linked to the answered question | US1.6 | `test_us1_6`, `test_it_7` |
| FR8 | Functional | The system shall use up to 6 previous turns of the conversation to understand follow-up questions | US1.7 | `test_at_followup_1`, `test_api_followup_2` |
| FR9 | Functional | The system shall keep the conversation history in the browser, and in the account for signed-in users | US1.10 | `test_at_auth_6` |
| FR10 | Functional | The system shall let users sign in with Google and accept only verified accounts of the `sdu.edu.kz` Workspace domain; sign-in shall be optional | US1.11 | `test_ut_auth_2`, `test_at_auth_3`, `test_at_auth_4`, `test_at_auth_5` |
| FR11 | Functional | The system shall show the full text of any document with its official link | US2.2 | `test_us2_2` |
| FR12 | Functional | An administrator shall add or replace a document (title, category, source link, Markdown text); it shall be split into chunks and searchable without a restart | US3.1 | `test_us3_1`, `test_it_9` |
| FR13 | Functional | The system shall log every question with language, confidence, top document, latency and user, and show analytics to administrators | US3.2 | `test_us3_2`, `test_it_10` |
| FR14 | Functional | Admin functions shall require the admin token or a signed-in account listed in ADMIN_EMAILS | US3.3 | `test_us3_3`, `test_at_auth_7` |

### 1.4 Non-functional system requirements

| # | Definition | Category | How it is met / measured | Status |
|---|---|---|---|---|
| NFR1 | Retrieval shall take under 50 ms per question | Efficiency | Measured on the gold set (section 7.4): median 2.2 ms, 95th percentile 2.6 ms | Met |
| NFR2 | A full answer (with the language model) shall come in under 5 s for 90% of questions | Efficiency | Not measured on the live site; a separate end-to-end latency study is required | Not measured yet |
| NFR3 | At least 90% of answers shall cite the correct official document | Reliability | Gold set: 91.8% (section 7.4) | Met |
| NFR4 | At least 90% of off-topic questions shall be refused instead of answered | Reliability | Gold set: 91.7% (section 7.4) | Met |
| NFR5 | Data shall be transferred over HTTPS; sessions shall use signed HttpOnly, SameSite=Lax cookies; no passwords shall be stored | Security | Render provides HTTPS; HMAC-SHA256 signed cookie; sign-in through Google only | Met |
| NFR6 | Only `@sdu.edu.kz` accounts shall be able to sign in | Security | Google OAuth client of type *Internal* plus server check of the `hd` claim | Met |
| NFR7 | One IP address shall not be able to exhaust the free model quota | Security | 20 questions per minute per IP, HTTP 429 above it (RATE_LIMIT_PER_MIN) | Met |
| NFR8 | A new user shall get the first answer without help in under 1 minute, in at most 2 actions | Usability | Browser walkthrough: 1 action (suggested question) or 2 actions (typed question), under 1 s each | Met in automated walkthrough; human study: 2/4 completed the information-finding task in under 60 seconds (section 7.1.2); action counts were not separately verified |
| NFR9 | The interface shall work on phones and desktops in current browsers and be installable | Portability | Mobile-first responsive layout, Progressive Web App (manifest + service worker), dark mode | Met |
| NFR10 | All functions shall be available through a documented REST API | Integrity | 17 JSON endpoints, OpenAPI documentation at `/docs` | Met |
| NFR11 | The service shall keep working when the language model is unavailable | Availability | Automatic fallback to the extractive answer builder (`test_ut_qa_5`) | Met |
| NFR12 | The service shall be available 24/7 | Availability | Free Render plan sleeps after 15 min without traffic (first request about 1 min) | Partly met: needs a paid plan or a university server |

### 1.5 Implementation / transition requirements

| # | Type | Definition | Status |
|---|---|---|---|
| IR1 | Implementation | The system shall run as one Docker container on any Linux server or cloud platform | Done: `Dockerfile`, `render.yaml` |
| IR2 | Implementation | All configuration and secrets shall come from environment variables, never from the repository | Done (section 6.4) |
| IR3 | Implementation | The initial knowledge base (21 SDU documents) shall be loaded automatically on start | Done: `data/docs/` is indexed at start-up |
| IR4 | Transition | A pilot group of 3-5 students shall test the system before release | Initial one-task study completed with four first-time users (section 7.1.2); broader testing remains planned |
| IR5 | Transition | Administrators shall receive a short instruction on adding documents | Done: section 8.2 |
| IR6 | Transition | Analytics and accounts shall be moved to a persistent database before university-wide use | Planned (section 8) |
| IR7 | Transition | The SSC shall review the knowledge-base documents before real use | Pending SSC review |

<!-- pagebreak -->

## 2. Project Main Functions (Annotated Task List)

Each task lists the user story, a brief definition, the problem it solves and how the system solves it.

**Work area 1: Student / Staff asking questions**

- **US1.1. As a student I want to ask a question in natural language and get a clear answer.** *Brief definition:*
  question answering. *Problem:* the rules are spread over many pages and PDFs, finding one rule takes long.
  *Solution:* the Ask screen; the answer has 2-5 sentences written only from the retrieved sources.
- **US1.2. As a user I want to see the sources of the answer.** *Brief definition:* source-based responses.
  *Problem:* people do not trust an answer without an official reference. *Solution:* numbered citations [n]; a tap
  opens the original passage, the section and the official sdu.edu.kz link.
- **US1.3. As a student I want to ask in Russian.** *Brief definition:* Russian support. *Problem:* many students
  think in Russian while most documents are in English. *Solution:* language detection and a Russian-English lexicon
  for retrieval; the model answers in Russian.
- **US1.4. As a user I want to search documents by keywords and filters.** *Brief definition:* hybrid document search.
  *Problem:* the site search does not understand word forms and typos. *Solution:* Search screen with BM25, character
  n-grams (typo tolerance) and LSA, filtered by category.
- **US1.5. As a new student I want suggested questions.** *Brief definition:* quick start. *Problem:* a new user does
  not know what to ask. *Solution:* popular questions on the home screen answer with one tap.
- **US1.6. As a user I want to rate answers.** *Brief definition:* feedback. *Problem:* nobody knows which answers
  are wrong. *Solution:* helpful / not helpful buttons and a comment, shown to administrators.
- **US1.7. As a user I want to ask follow-up questions.** *Brief definition:* conversation context. *Problem:* people
  clarify details ("and for paid students?"). *Solution:* short follow-ups are expanded with the previous question; the
  model receives the last turns.
- **US1.8. As a student I want to use the hub in Kazakh.** *Brief definition:* Kazakh support. *Problem:* Kazakh is a
  state language and many students prefer it. *Solution:* Kazakh interface, Kazakh detection and lexicon, answers in
  Kazakh.
- **US1.9. As a student I want to browse frequent questions by topic.** *Brief definition:* FAQ catalogue.
  *Problem:* the same questions reach the SSC again and again. *Solution:* FAQ screen with topics in three languages;
  a tap asks the question.
- **US1.10. As a student I want to reopen previous conversations.** *Brief definition:* history. *Problem:* students
  return to the same rule (for example before the retake period). *Solution:* History screen.
- **US1.11. As a student I want to sign in with my SDU account.** *Brief definition:* university sign-in.
  *Problem:* history stored in one browser is lost on another device. *Solution:* "Sign in with Google" limited to
  `@sdu.edu.kz`; the history moves into the account and is shown on every device; signing in stays optional.

**Work area 2: Staff answering students**

- **US2.1. As an advisor I want an honest "not found" instead of a guess.** *Brief definition:* refusal below the
  confidence threshold. *Problem:* a wrong answer about a deadline or a fee harms the student. *Solution:* the system
  refuses and gives the SSC contact.
- **US2.2. As an advisor I want to read the full document.** *Brief definition:* document viewer. *Problem:* a short
  answer is not enough for complex cases. *Solution:* full text with the official link from search results and citations.

**Work area 3: Administrator (knowledge manager)**

- **US3.1. As an administrator I want to add documents.** *Brief definition:* document management. *Problem:* rules
  change every semester. *Solution:* admin form; the document is chunked and searchable at once.
- **US3.2. As an administrator I want usage analytics.** *Brief definition:* analytics dashboard. *Problem:* the
  university does not know what students ask and what the hub cannot answer. *Solution:* totals, answered rate,
  helpful rate, users, top documents and the list of unanswered questions.
- **US3.3. As an administrator I want admin functions protected.** *Brief definition:* access control. *Problem:*
  anyone could change official answers. *Solution:* admin token or a signed-in account from ADMIN_EMAILS.

<!-- pagebreak -->

## 3. Project System Architecture

The hub is one deployable web service (a "modular monolith"): a FastAPI application serves both the REST API and the
single-page web interface, keeps its data in SQLite and calls two external services: Google Gemini for answer
generation and Google Identity for sign-in. This keeps the system free to run and easy to deploy, while each module has
one job and can later be moved to its own service.

```mermaid
%% name: architecture
flowchart TB
    user(["User<br/>student / staff / administrator"])
    subgraph client["Browser (Progressive Web App)"]
        ui["Web UI<br/>HTML + CSS + JavaScript<br/>Home · Ask · Search · FAQ · History · Account · Admin"]
        sw["Service worker<br/>offline app shell, cached FAQ"]
        ls[("localStorage<br/>anonymous history, language")]
    end
    subgraph server["SDU Process Knowledge Hub (FastAPI, Docker container on Render)"]
        api["REST API<br/>/api/ask · /api/search · /api/documents · /api/faq<br/>/api/auth/* · /api/conversations · /api/admin/*"]
        guard["Access control<br/>session cookie · admin token · ADMIN_EMAILS<br/>rate limit per IP"]
        qp["Query processor<br/>language detection EN/RU/KK<br/>RU/KK→EN lexicon · follow-up expansion"]
        ret["Hybrid retriever<br/>BM25 + char n-gram TF-IDF + LSA<br/>fused score = confidence"]
        qa["Answer builder<br/>LLM prompt with numbered sources<br/>extractive fallback · refusal"]
        ing["Ingestion<br/>Markdown → sections → chunks<br/>re-index on upload"]
        auth["Auth module<br/>Google ID token check · signed session"]
        ana["Analytics and feedback"]
        db[("SQLite<br/>documents, chunks, users,<br/>conversations, query log, feedback")]
        files[("Markdown corpus<br/>data/docs/*.md")]
    end
    gemini["Google Gemini API<br/>gemini-3.5-flash-lite"]
    gid["Google Identity Services<br/>+ tokeninfo endpoint"]
    sdu["Official SDU pages<br/>(linked from citations)"]

    user --> ui
    ui <--> sw
    ui <--> ls
    ui -- "HTTPS / JSON" --> api
    api --> guard
    api --> qp --> ret --> qa
    qa -- "HTTPS / JSON (optional)" --> gemini
    api --> auth -- "verify ID token" --> gid
    ui -- "Sign in with Google" --> gid
    api --> ana --> db
    ret -- "load chunks" --> db
    api --> ing --> files
    ing --> db
    user -. "follows source links" .-> sdu
```

| Element | Purpose |
|---|---|
| Web UI | Mobile-first single-page application in three languages: home with suggestions, chat with citations, search, FAQ, history, account and admin screens |
| Service worker | Makes the hub installable and keeps the app shell and FAQ available offline |
| REST API | The only entry point to the server; JSON over HTTPS; validated with Pydantic models |
| Access control | Rate limit per IP for questions, signed session cookie for accounts, admin token or admin e-mail for admin routes |
| Query processor | Detects the language, adds English equivalents for Russian and Kazakh words, joins a short follow-up with the previous question |
| Hybrid retriever | Scores every chunk with three methods and fuses them into one confidence score in 0..1 |
| Answer builder | Builds the prompt with numbered sources, checks that the model cited them, otherwise builds an extractive answer; refuses below the threshold |
| Ingestion | Reads Markdown with front matter (title, category, source_url), splits sections into chunks of up to 110 words |
| Auth module | Sends the Google ID token to Google's tokeninfo endpoint, checks audience, issuer, expiry, verified e-mail and the `sdu.edu.kz` domain, issues an HMAC-signed cookie |
| Analytics and feedback | Logs every question and rating; aggregates them for the admin dashboard |
| SQLite | Relational storage of all data (section 4) |
| Google Gemini API | Writes the final answer from the given sources (free tier); optional: Anthropic Claude can be used instead |
| Google Identity Services | Shows the "Sign in with Google" button and issues the ID token |

### 3.1 How a question is answered

```mermaid
%% name: sequence-ask
sequenceDiagram
    autonumber
    actor S as Student
    participant UI as Web UI
    participant API as REST API
    participant R as Hybrid retriever
    participant QA as Answer builder
    participant G as Gemini API
    participant DB as SQLite
    S->>UI: types "Как пересдать FX?"
    UI->>API: POST /api/ask {query, history}
    API->>API: rate limit check, language = ru
    API->>R: query + English expansion ("retake FX exam")
    R-->>API: top 5 chunks with confidence
    alt confidence < MIN_CONFIDENCE
        API-->>UI: answered = false, SSC contact in Russian
    else enough evidence
        API->>QA: question, chunks, language, last turns
        QA->>G: prompt with sources [1]..[4]
        G-->>QA: answer with [n] citations
        QA->>QA: no citations or error? build extractive answer
        QA-->>API: answer + citations
        API-->>UI: answer, citations, confidence, query_id
    end
    API->>DB: INSERT query_log
    UI-->>S: answer with tappable sources and rating buttons
```

### 3.2 How a student signs in

```mermaid
%% name: sequence-signin
sequenceDiagram
    autonumber
    actor S as Student
    participant UI as Web UI
    participant GIS as Google Identity
    participant API as REST API
    participant DB as SQLite
    S->>UI: Account → "Sign in with Google"
    UI->>GIS: popup (hint: sdu.edu.kz)
    GIS-->>UI: ID token (JWT)
    UI->>API: POST /api/auth/google {credential}
    API->>GIS: tokeninfo?id_token=…
    GIS-->>API: claims (aud, iss, exp, email, hd)
    API->>API: check aud = client id, hd = sdu.edu.kz, e-mail verified
    API->>DB: upsert app_user
    API-->>UI: profile + Set-Cookie hub_session (HttpOnly, 30 days)
    UI->>API: PUT /api/conversations/{id} (local history moves to the account)
```

### 3.3 Deployment

```mermaid
%% name: deployment
flowchart LR
    dev["Developer laptop<br/>pytest · e2e · evaluate"] -- "git push" --> gh["GitHub repository<br/>imtheduckest/Project-Management-Final"]
    gh -- "Manual deploy / Blueprint (render.yaml)" --> render["Render web service (free)<br/>Docker: python 3.12 + uvicorn<br/>HTTPS, $PORT"]
    render --- env[("Environment variables<br/>GEMINI_API_KEY · GOOGLE_CLIENT_ID<br/>SESSION_SECRET · ADMIN_TOKEN · ADMIN_EMAILS")]
    render --- disk[("Container disk (temporary)<br/>SQLite hub.db")]
    users["Students' phones and laptops"] -- HTTPS --> render
    render -- HTTPS --> gem["Gemini API"]
    render -- HTTPS --> gis["Google tokeninfo"]
```

Python and FastAPI were chosen because the whole retrieval stack (scikit-learn, NumPy) is available in one language and the API is documented automatically at /docs. SQLite keeps the deployment to one file. The hybrid retriever works offline without any model download, which makes the system reproducible on any laptop and cheap to host. Retrieval and answering sit behind small interfaces, so a dense-embedding retriever or another language model can be added without changing the API.

### 3.4 Main design decisions

| Decision | Why | Trade-off |
|---|---|---|
| Lexical + LSA hybrid retrieval instead of a vector database with embeddings | Free, no external service, works offline and in tests, explains its score; character n-grams tolerate typos | Weaker on paraphrases; mitigated with the RU/KK lexicon and the LLM answer step |
| The language model only writes the answer from given sources | Keeps answers grounded; every statement must cite [n]; an answer without citations is rejected | Answers are limited to what the documents say |
| Extractive fallback | The hub keeps working without a key, over the quota or when Gemini fails | Fallback answers are less fluent and, for RU/KK questions, quote the English source |
| SQLite and one container | Zero administration, one-command deploy, enough for a faculty-sized pilot | The free host has a temporary disk (section 8) |
| Optional Google sign-in limited to the university domain | No passwords to store, only real SDU accounts, anonymous use still possible | Depends on the SDU Workspace allowing the app |
| PWA instead of native apps | One code base for phones and desktops, installable, works offline for the FAQ | No push notifications on iOS yet |

<!-- pagebreak -->

## 4. Project Data Modeling

The data model has three parts: the **knowledge base** (category, document, chunk), **accounts** (app_user,
conversation) and **usage data** (query_log, feedback). The diagram and the data dictionary below are generated from
the real database schema (`app/db.py`) every time the documentation is built.

<!-- AUTO:er -->
```mermaid
%% name: datamodel
erDiagram
    CATEGORY {
        INTEGER id PK
        TEXT name
    }
    CATEGORY ||--o{ DOCUMENT : "category_id"
    DOCUMENT {
        INTEGER id PK
        TEXT slug
        TEXT title
        INTEGER category_id FK
        TEXT source_url
        TEXT source_note
        TEXT body
        TEXT updated_at
    }
    DOCUMENT ||--o{ CHUNK : "document_id"
    CHUNK {
        INTEGER id PK
        INTEGER document_id FK
        INTEGER ordinal
        TEXT heading
        TEXT text
    }
    APP_USER ||--o{ QUERY_LOG : "user_id"
    QUERY_LOG {
        INTEGER id PK
        TEXT created_at
        TEXT query
        TEXT language
        INTEGER answered
        REAL confidence
        TEXT top_doc_slug
        REAL latency_ms
        INTEGER user_id FK
    }
    APP_USER {
        INTEGER id PK
        TEXT google_sub
        TEXT email
        TEXT name
        TEXT picture
        TEXT created_at
        TEXT last_login
    }
    APP_USER ||--o{ CONVERSATION : "user_id"
    CONVERSATION {
        TEXT id PK
        INTEGER user_id PK
        TEXT title
        TEXT turns_json
        TEXT updated_at
    }
    QUERY_LOG ||--o{ FEEDBACK : "query_log_id"
    FEEDBACK {
        INTEGER id PK
        INTEGER query_log_id FK
        INTEGER helpful
        TEXT comment
        TEXT created_at
    }
```
<!-- /AUTO -->

| Entity | Meaning | Main rules |
|---|---|---|
| category | Topic of documents (Exams and grades, Scholarships and payments, …) | Name is unique; used by the search filter |
| document | One official SDU document rewritten as Markdown | `slug` is unique; `source_url` is required: every answer must link to an official page |
| chunk | Section (or part of a long section) of a document, up to 110 words; the unit of retrieval and citation | Deleted together with its document |
| app_user | Student or staff member who signed in with Google | Only `@sdu.edu.kz`; no password is stored; `google_sub` and `email` are unique |
| conversation | Saved chat of a signed-in user (title and turns as JSON) | Key is (user_id, id); at most 60 turns and 200 KB |
| query_log | Every question: language, answered flag, confidence, top document, latency, user (if signed in) | Source of the analytics; `top_doc_slug` is a logical link to document |
| feedback | Helpful / not helpful rating and comment for one logged question | Linked to query_log |

Relations: one category has many documents; one document has one or more chunks; one user has many conversations and
many logged questions; one logged question has zero or more feedback records.

**Data dictionary** (generated):

<!-- AUTO:schema -->
**category**

| Column | Type | Keys / constraints | Default |
|---|---|---|---|
| id | INTEGER | PK |  |
| name | TEXT | unique, not null |  |

**document**

| Column | Type | Keys / constraints | Default |
|---|---|---|---|
| id | INTEGER | PK |  |
| slug | TEXT | unique, not null |  |
| title | TEXT | not null |  |
| category_id | INTEGER | FK → category.id, not null |  |
| source_url | TEXT | not null |  |
| source_note | TEXT |  | '' |
| body | TEXT | not null |  |
| updated_at | TEXT | not null | datetime('now') |

**chunk**

| Column | Type | Keys / constraints | Default |
|---|---|---|---|
| id | INTEGER | PK |  |
| document_id | INTEGER | FK → document.id, not null |  |
| ordinal | INTEGER | not null |  |
| heading | TEXT | not null |  |
| text | TEXT | not null |  |

**query_log**

| Column | Type | Keys / constraints | Default |
|---|---|---|---|
| id | INTEGER | PK |  |
| created_at | TEXT | not null | datetime('now') |
| query | TEXT | not null |  |
| language | TEXT | not null |  |
| answered | INTEGER | not null |  |
| confidence | REAL | not null |  |
| top_doc_slug | TEXT |  |  |
| latency_ms | REAL | not null |  |
| user_id | INTEGER | FK → app_user.id |  |

**app_user**

| Column | Type | Keys / constraints | Default |
|---|---|---|---|
| id | INTEGER | PK |  |
| google_sub | TEXT | unique, not null |  |
| email | TEXT | unique, not null |  |
| name | TEXT | not null |  |
| picture | TEXT |  | '' |
| created_at | TEXT | not null | datetime('now') |
| last_login | TEXT | not null | datetime('now') |

**conversation**

| Column | Type | Keys / constraints | Default |
|---|---|---|---|
| id | TEXT | PK |  |
| user_id | INTEGER | PK, FK → app_user.id |  |
| title | TEXT | not null |  |
| turns_json | TEXT | not null |  |
| updated_at | TEXT | not null | datetime('now') |

**feedback**

| Column | Type | Keys / constraints | Default |
|---|---|---|---|
| id | INTEGER | PK |  |
| query_log_id | INTEGER | FK → query_log.id, not null |  |
| helpful | INTEGER | not null |  |
| comment | TEXT |  | '' |
| created_at | TEXT | not null | datetime('now') |
<!-- /AUTO -->

<!-- pagebreak -->

Index. The search index (BM25 statistics, TF-IDF matrices and LSA vectors) is not stored in the database. It is built in memory from the chunk table at start-up and after each document upload.

Sources of the knowledge base. The first documents are paraphrases of public pages of sdu.edu.kz (Students Service Center page and FAQ, academic calendar, admission and scholarships page, assessment policy at oldpms.sdu.edu.kz, FIBAA accreditation report of SDU and the public description of the university), written on 2 December 2026. The corpus now has 21 documents and every document stores its source link. The texts must be checked by the SSC before real use (IR7).

## 5. Project UI Design

### 5.1 Design process

1. **Wireframes (release 1).** Low-fidelity wireframes of the three key screens were drawn first to agree on the
   flows: asking a question, searching documents and the admin page.
2. **Mock-ups in Figma.** The team designed the [website](https://www.figma.com/design/nwMqBWYJhwNXFMAXv6PlRT/Untitled?node-id=0-1&t=ITKr3BEJ5KySPJn6-1) and [mobile version](https://www.figma.com/design/EtiKQeGwSt1hLDkZeyCzLj/Untitled?node-id=0-1&t=D069e2WAnhimtpCa-1) before implementing the interface.
3. **Implemented interface (release 2-3).** Mobile-first redesign: most students open the hub on a phone, so the main
   actions are at the bottom (tab bar with a central Ask button), answers appear as chat bubbles with tappable
   source chips, and the same layout becomes a sidebar layout on a desktop.

![Wireframe: ask a question](../docs_build/img/wf_ask.png "w=2.1") ![Wireframe: search](../docs_build/img/wf_search.png "w=2.1") ![Wireframe: admin](../docs_build/img/wf_admin.png "w=2.1")

**Design principles:** one primary action per screen; answers always show where they come from; honest empty and
"not found" states; three interface languages switched with one tap; light and dark themes; large touch targets;
SDU navy and amber colours.

### 5.2 Screens and related user tasks

| Screen | Related user stories |
|---|---|
| Home: greeting, ask field, popular questions, topics | US1.1, US1.5 |
| Chat: answer bubbles with [n] citations, source sheet, rating buttons, follow-ups | US1.1, US1.2, US1.6, US1.7 |
| Source sheet and full document | US1.2, US2.2 |
| Search with category chips | US1.4 |
| FAQ by topic | US1.9 |
| History | US1.10 |
| Account: sign in / profile / sign out | US1.11, US3.3 |
| Admin: analytics and add document | US3.1, US3.2, US3.3 |
| Language switcher (RU / KZ / EN) on every screen | US1.3, US1.8 |

Screenshots of the working system (taken automatically by the browser walkthrough, `scripts/e2e_ui.py`):

![Home](../docs_build/img/ui_home.png "w=2.1") ![Answer with sources](../docs_build/img/ui_ask_answer.png "w=2.1") ![Source passage](../docs_build/img/ui_source_sheet.png "w=2.1")

![Answer in Russian](../docs_build/img/ui_russian_answer.png "w=2.1") ![Answer in Kazakh](../docs_build/img/ui_kazakh_answer.png "w=2.1") ![Honest "not found"](../docs_build/img/ui_no_answer.png "w=2.1")

![Search with filter](../docs_build/img/ui_search.png "w=2.1") ![Full document](../docs_build/img/ui_full_document.png "w=2.1") ![History](../docs_build/img/ui_history.png "w=2.1")

![Sign in with the SDU account](../docs_build/img/ui_account_signin.png "w=2.1") ![Profile](../docs_build/img/ui_account_profile.png "w=2.1") ![Admin analytics](../docs_build/img/ui_admin_analytics.png "w=2.1")

![Desktop layout (Russian interface)](../docs_build/img/ui_desktop_home.png "w=6.3")

<!-- pagebreak -->

## 6. Project Software Development Code

### 6.1 Working system and tools

- **Working system:** [sdu-knowledge-hub.onrender.com](https://sdu-knowledge-hub.onrender.com) (free instance: the
  first request after a pause takes about a minute). Sign in with an `@sdu.edu.kz` Google account or use it anonymously.
- **Repository:** [github.com/imtheduckest/Project-Management-Final](https://github.com/imtheduckest/Project-Management-Final)
- **Back-end:** Python 3.12, FastAPI, Uvicorn, Pydantic, SQLite, NumPy and scikit-learn (TF-IDF, truncated SVD).
- **Front-end:** HTML, CSS and vanilla JavaScript without a framework (fast on cheap phones), Web App Manifest and a
  service worker, Web Speech API for voice input.
- **AI:** Google Gemini `gemini-3.5-flash-lite` over REST (free tier); Anthropic Claude as an alternative provider.
- **Sign-in:** Google Identity Services + Google tokeninfo endpoint.
- **Quality:** pytest, Playwright (browser walkthrough), own retrieval evaluation script.
- **Delivery:** Git and GitHub, Docker, Render.

### 6.2 Project structure

<!-- AUTO:tree -->
```text
├── app/
│   ├── __init__.py
│   ├── auth.py
│   ├── config.py
│   ├── db.py
│   ├── ingest.py
│   ├── main.py
│   ├── qa.py
│   └── retrieval.py
├── autopilot/
│   ├── PROGRESS.md
│   ├── PROMPT.md
│   ├── TASKS.md
│   └── runner.sh
├── data/
│   ├── docs/
│   │   └── … 21 Markdown documents
├── docs/
│   └── DOCUMENTATION.md
├── docs_build/
├── presentation/
│   └── testing.html
├── scripts/
│   ├── build_docs.py
│   ├── calibrate.py
│   ├── e2e_ui.py
│   ├── evaluate.py
│   └── fetch_sources.sh
├── static/
│   ├── icons/
│   │   ├── icon-192.png
│   │   ├── icon-512.png
│   │   └── icon.svg
│   ├── app.js
│   ├── index.html
│   ├── manifest.webmanifest
│   ├── style.css
│   └── sw.js
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_acceptance.py
│   ├── test_api.py
│   ├── test_auth.py
│   ├── test_features_v2.py
│   ├── test_ingest.py
│   ├── test_qa.py
│   └── test_retrieval.py
├── Dockerfile
├── README.md
├── render.yaml
├── requirements-dev.txt
└── requirements.txt
```
<!-- /AUTO -->

### 6.3 REST API

Generated from the application (`app/main.py`); interactive documentation is at `/docs`.

<!-- AUTO:api -->
| Method | Path | Purpose | Access |
|---|---|---|---|
| GET | `/api/health` | Service status: number of documents and chunks, LLM provider and sign-in settings. | Public |
| POST | `/api/auth/google` | Sign in with a Google ID token of an SDU account; sets the session cookie. | Public |
| POST | `/api/auth/logout` | Sign out: deletes the session cookie. | Public |
| GET | `/api/me` | The signed-in user (name, e-mail, admin flag) or null. | Public |
| GET | `/api/conversations` | Conversation history of the signed-in user, newest first. | Signed-in user |
| PUT | `/api/conversations/{conv_id}` | Create or update one conversation of the signed-in user. | Signed-in user |
| DELETE | `/api/conversations` | Delete the whole conversation history of the signed-in user. | Signed-in user |
| GET | `/api/faq` | Frequently asked questions grouped by topic, in English, Russian and Kazakh. | Public |
| GET | `/api/categories` | Document categories with the number of documents in each. | Public |
| GET | `/api/suggestions` | Ready-made example questions for the home screen. | Public |
| GET | `/api/documents` | List of all documents in the knowledge base. | Public |
| GET | `/api/documents/{slug}` | Full text of one document with its official source link. | Public |
| GET | `/api/search` | Hybrid document search with an optional category filter. | Public |
| POST | `/api/ask` | Answer a question from the documents, with numbered citations, or refuse when no source is reliable. | Public |
| POST | `/api/feedback` | Store a helpful / not helpful rating and an optional comment for an answer. | Public |
| POST | `/api/admin/documents` | Add or replace a document (admin); it is searchable immediately. | Administrator (token or admin e-mail) |
| GET | `/api/admin/analytics` | Usage analytics (admin): questions, answered rate, unanswered questions, feedback, users. | Administrator (token or admin e-mail) |
<!-- /AUTO -->

### 6.4 Configuration

All settings come from environment variables (generated from `README.md`):

<!-- AUTO:config -->
| Variable | Default | Meaning |
|---|---|---|
| ADMIN_TOKEN | dev-admin-token | token for the admin API (change it!) |
| MIN_CONFIDENCE | 0.50 | below this score the system refuses to answer |
| TOP_K | 5 | number of chunks retrieved |
| DB_PATH / DOCS_DIR | data/hub.db / data/docs | SQLite file and the folder with Markdown documents |
| GEMINI_API_KEY | unset | Google Gemini answers (preferred when set) |
| ANTHROPIC_API_KEY | unset | Claude answers (used when no Gemini key) |
| LLM_MODEL | gemini-3.5-flash-lite / claude-sonnet-5-5 | model name override |
| RATE_LIMIT_PER_MIN | 20 | questions per minute per IP address (0 = off) |
| GOOGLE_CLIENT_ID | unset | OAuth client id for "Sign in with Google"; without it the site works without accounts |
| AUTH_DOMAIN | sdu.edu.kz | only verified Google Workspace accounts of this domain can sign in |
| SESSION_SECRET | random per start | signs the session cookie; set it in production so users stay signed in |
| ADMIN_EMAILS | unset | comma separated emails that open the admin page after signing in |
<!-- /AUTO -->

Run locally:

```bash
pip install -r requirements-dev.txt
ADMIN_TOKEN=my-secret uvicorn app.main:app --port 8000   # open http://localhost:8000
```

### 6.5 Key code fragments by user story

The fragments below are copied from the current source code when the document is built.

**US3.1 Ingestion: a document is split into chunks by section, long sections by sentences.**

<!-- AUTO:code app/ingest.py chunk_body -->
`app/ingest.py` (lines 30-57)

```python
def chunk_body(body: str, max_words: int = MAX_WORDS_PER_CHUNK) -> list[tuple[str, str]]:
    """Return a list of (heading, text). One chunk per '## ' section; long sections are split by sentences."""
    sections: list[tuple[str, str]] = []
    heading, buf = "Overview", []
    for line in body.splitlines():
        if line.startswith("## "):
            if buf:
                sections.append((heading, " ".join(buf).strip()))
            heading, buf = line[3:].strip(), []
        elif line.strip():
            buf.append(line.strip())
    if buf:
        sections.append((heading, " ".join(buf).strip()))

    chunks: list[tuple[str, str]] = []
    for heading, text in sections:
        if len(text.split()) <= max_words:
            chunks.append((heading, text))
            continue
        current: list[str] = []
        for sentence in SENTENCE_SPLIT.split(text):
            if current and len(" ".join(current + [sentence]).split()) > max_words:
                chunks.append((heading, " ".join(current)))
                current = []
            current.append(sentence)
        if current:
            chunks.append((heading, " ".join(current)))
    return chunks
```
<!-- /AUTO -->

**US1.3, US1.8 Russian and Kazakh questions are expanded with English terms before retrieval.**

<!-- AUTO:code app/retrieval.py expand_query -->
`app/retrieval.py` (lines 78-92)

```python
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
```
<!-- /AUTO -->

**US1.1, US1.4 Hybrid retrieval: three scores are fused into one confidence value.**

<!-- AUTO:code app/retrieval.py HybridRetriever.search -->
`app/retrieval.py` (lines 187-207)

```python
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
```
<!-- /AUTO -->

**US1.1, US1.2, US1.7 The prompt allows only the numbered sources and includes the last turns.**

<!-- AUTO:code app/qa.py build_prompt -->
`app/qa.py` (lines 66-79)

```python
def build_prompt(query: str, hits: list[Hit], language: str = "en", history: list[dict] | None = None) -> str:
    sources = "\n\n".join(f"[{i + 1}] {h.chunk.title} - {h.chunk.heading}\n{h.chunk.text}" for i, h in enumerate(hits[:4]))
    previous = ""
    if history:
        turns = "\n".join(f"Student: {h.get('q', '')}\nAssistant: {h.get('a', '')}" for h in history[-3:])
        previous = f"EARLIER IN THIS CONVERSATION:\n{turns}\n\n"
    return (
        "You are the SDU University knowledge assistant for students and staff. Use ONLY the sources below. "
        "Cite sources as [n] right after each statement. If the question can be answered with yes or no, start "
        "the answer with that one word followed by a period. Keep the answer short (2-5 sentences) and practical. "
        "If the sources do not contain the answer, say so and suggest contacting ssc@sdu.edu.kz. "
        f"Write the whole answer in {LANGUAGE_NAMES.get(language, 'English')}.\n\n"
        f"{previous}SOURCES:\n{sources}\n\nQUESTION: {query}"
    )
```
<!-- /AUTO -->

**US1.2 Every citation carries the document, section, passage and official link.**

<!-- AUTO:code app/qa.py make_citations -->
`app/qa.py` (lines 146-162)

```python
def make_citations(hits: list[Hit], used: list[int]) -> list[dict]:
    citations = []
    for n in used:
        hit = hits[n - 1]
        citations.append(
            {
                "n": n,
                "document": hit.chunk.title,
                "slug": hit.chunk.slug,
                "section": hit.chunk.heading,
                "category": hit.chunk.category,
                "url": hit.chunk.source_url,
                "snippet": hit.chunk.text,
                "score": round(hit.score, 3),
            }
        )
    return citations
```
<!-- /AUTO -->

**US1.11 Only verified accounts of the university domain are accepted.**

<!-- AUTO:code app/auth.py check_claims -->
`app/auth.py` (lines 38-55)

```python
def check_claims(claims: dict, client_id: str, domain: str) -> dict:
    """Validate the claims of a Google ID token and return the user profile."""
    if claims.get("aud") != client_id:
        raise AuthError("This sign-in was issued for another application.")
    if claims.get("iss") not in GOOGLE_ISSUERS:
        raise AuthError("Unknown token issuer.")
    if int(claims.get("exp", 0)) < time.time():
        raise AuthError("The sign-in has expired. Please try again.")
    email = str(claims.get("email", "")).lower()
    if str(claims.get("email_verified")).lower() != "true" or not email:
        raise AuthError("The Google account has no verified email.")
    # hd is set by Google only for Workspace accounts, so a personal Gmail can not pretend to be from the domain
    if domain and (claims.get("hd") != domain or not email.endswith("@" + domain)):
        raise AuthError(f"Please sign in with your @{domain} account.", status=403)
    return {
        "google_sub": str(claims.get("sub", "")), "email": email,
        "name": claims.get("name") or email.split("@")[0], "picture": claims.get("picture") or "",
    }
```
<!-- /AUTO -->

**NFR7 Rate limit per IP protects the free model quota.**

<!-- AUTO:code app/main.py create_app.check_rate_limit -->
`app/main.py` (lines 113-128)

```python
def check_rate_limit(request: Request) -> None:
    """Sliding one-minute window per client IP; behind a proxy the first X-Forwarded-For address is used."""
    if settings.rate_limit_per_min <= 0:
        return
    forwarded = request.headers.get("x-forwarded-for", "")
    ip = forwarded.split(",")[0].strip() or (request.client.host if request.client else "unknown")
    now = time.monotonic()
    window = recent_asks[ip]
    while window and now - window[0] > 60:
        window.popleft()
    if len(window) >= settings.rate_limit_per_min:
        raise HTTPException(status_code=429, detail="Too many questions, please wait a minute")
    window.append(now)
    if len(recent_asks) > 10000:  # forget idle clients so memory stays bounded
        for key in [k for k, v in recent_asks.items() if not v or now - v[-1] > 60]:
            del recent_asks[key]
```
<!-- /AUTO -->

<!-- pagebreak -->

## 7. Project Software Testing

Testing has four levels. All automated checks run with one command each and are repeated before every deploy.

| Level | Tool | What it shows | Command |
|---|---|---|---|
| Usability testing | Playwright walkthrough + sessions with students | Every user task can be done on a phone in few actions | `python scripts/e2e_ui.py` |
| Unit tests | pytest | Each module works alone (ingestion, retrieval, answers, auth) | `python -m pytest -q` |
| Integration (API) tests | pytest + FastAPI TestClient | Endpoints, validation, access rules | `python -m pytest -q` |
| Customer acceptance tests | pytest, Given / When / Then | Each user story works from the user's point of view | `python -m pytest -q` |
| Additional: answer quality evaluation | `scripts/evaluate.py` | Correct sources and refusals on a gold set of real questions | `python scripts/evaluate.py` |

### 7.1 Usability testing

#### 7.1.1 Automated task walkthrough

A script plays every user task in a real browser on a phone-sized screen (390 × 844), counts the user actions (taps
and typed fields), measures the time and checks the success criterion. It works without the language model so the
result is repeatable. Sign-in through the Google popup cannot be automated: the walkthrough uses a signed session and
checks the profile and sign-out.

<!-- AUTO:e2e -->
**16 of 16 tasks completed**, median 2 user actions per task.

| Story | Task | Actions | Time | Success criterion | Result |
|---|---|---|---|---|---|
| US1.1 | Ask a question in natural language | 2 | 0.7 s | answer contains 3.5 and cites a document | ✅ |
| US1.2 | Check the source passage of the answer | 1 | 0.0 s | passage, section and official link are shown | ✅ |
| US1.3 | Ask a question in Russian | 2 | 0.7 s | answer mentions Kaspi and cites a payment document | ✅ |
| US1.4 | Search documents with a category filter | 3 | 1.0 s | results belong to the chosen category | ✅ |
| US1.5 | Start with a suggested question | 1 | 0.9 s | answer with at least one source appears after one tap | ✅ |
| US1.6 | Rate the answer | 1 | 0.1 s | thank-you message is shown | ✅ |
| US1.7 | Ask a follow-up question | 4 | 1.4 s | follow-up is answered from the academic-leave document | ✅ |
| US1.8 | Use the hub in Kazakh | 3 | 1.7 s | Kazakh question is answered with a scholarship source | ✅ |
| US1.9 | Ask a question from the FAQ | 3 | 1.6 s | FAQ question is answered with a source | ✅ |
| US1.10 | Reopen a previous conversation | 2 | 2.7 s | earlier questions and answers are restored | ✅ |
| US1.11 | See the profile after signing in and sign out | 2 | 6.0 s | name and e-mail are shown; after sign-out the session is gone and the home screen opens | ✅ |
| US2.1 | See an honest 'no answer' instead of a guess | 2 | 0.7 s | fallback bubble, SSC contact, no invented sources | ✅ |
| US2.2 | Open the full text of a document | 2 | 0.9 s | full original text and source link are shown | ✅ |
| US3.1 | Add a document and find it by a question | 7 | 2.7 s | new document is cited in the answer | ✅ |
| US3.2 | View analytics and unanswered questions | 2 | 0.1 s | metrics and the unanswered question are listed | ✅ |
| US3.3 | Admin functions reject a wrong token | 4 | 2.8 s | error message, no data shown | ✅ |
<!-- /AUTO -->

#### 7.1.2 Usability test with students

Four first-time users took part in a moderated usability test conducted by Nurlykhan Kairat.
Each participant received the same task: **"How to submit a medical certificate"** (US1.1).
The success criterion was finding the requested information without moderator hints. All four participants
completed the task without assistance. The results below were reported by the moderator.

| Participant | Completion time | Task completed | Moderator help | Verbal usability rating (1–5) |
|---|---|---|---|---|
| P1 | 25 seconds | Yes | None | 4 |
| P2 | 53 seconds | Yes | None | 5 |
| P3 | 80 seconds | Yes | None | 4 |
| P4 | 85 seconds | Yes | None | 5 |

**Results:** 4/4 participants completed the task (100%); completion times ranged from 25 to 85 seconds,
with a mean of 60.75 seconds. The mean verbal usability rating was 4.5 out of 5.
Participants gave their ratings orally after the task. These are overall usability ratings, not SUS scores;
the ten-item System Usability Scale questionnaire was not administered.

**Observations and limitations:** the moderator reported that task time included reading the information and
waiting for the chatbot response. These components were not timed separately, so completion time must not be
interpreted as chatbot response latency. This small study covers one task and does not establish usability
for all workflows. No specific interface fixes were recorded from these sessions. A future round can cover
additional tasks and use the full SUS questionnaire.

### 7.2 Unit and integration tests

<!-- AUTO:tests -->
Result of the last run: **65 of 65 tests pass** (Unit: 29, Integration (API): 15, Acceptance: 21).

| Level | File | What is checked | Result |
|---|---|---|---|
| Unit | test_auth | Session cookie is signed and expires | ✅ |
| Unit | test_auth | Only verified sdu accounts are accepted | ✅ |
| Unit | test_features_v2 | Detects kazakh russian and english | ✅ |
| Unit | test_features_v2 | Kazakh words are expanded to english | ✅ |
| Unit | test_features_v2 | Gemini is selected when its key is set | ✅ |
| Unit | test_features_v2 | Generated answer with citations is used | ✅ |
| Unit | test_features_v2 | Answer without citations falls back to extractive | ✅ |
| Unit | test_features_v2 | Gemini request format | ✅ |
| Unit | test_ingest | Front matter is parsed | ✅ |
| Unit | test_ingest | Missing source url is rejected | ✅ |
| Unit | test_ingest | Sections become chunks with headings | ✅ |
| Unit | test_ingest | Long section is split by sentences | ✅ |
| Unit | test_ingest | Every corpus document has a public source | ✅ |
| Unit | test_ingest | Slugify | ✅ |
| Unit | test_qa | Answer contains citation markers | ✅ |
| Unit | test_qa | Citations point to real chunks | ✅ |
| Unit | test_qa | Prompt contains numbered sources | ✅ |
| Unit | test_qa | Llm answer is used when it cites sources | ✅ |
| Unit | test_qa | Llm failure falls back to extractive | ✅ |
| Unit | test_retrieval | Stemming unifies word forms | ✅ |
| Unit | test_retrieval | Stopwords are removed | ✅ |
| Unit | test_retrieval | Language detection | ✅ |
| Unit | test_retrieval | Russian words are expanded to english | ✅ |
| Unit | test_retrieval | Best chunk for fx question | ✅ |
| Unit | test_retrieval | Scores are sorted and bounded | ✅ |
| Unit | test_retrieval | Category filter limits results | ✅ |
| Unit | test_retrieval | Typo is tolerated | ✅ |
| Unit | test_retrieval | Off topic query scores low | ✅ |
| Unit | test_retrieval | Empty query gives no hits | ✅ |
| Integration (API) | test_api | Health reports documents | ✅ |
| Integration (API) | test_api | Ask returns answer with sources | ✅ |
| Integration (API) | test_api | Unknown topic is not answered | ✅ |
| Integration (API) | test_api | Too short query is rejected | ✅ |
| Integration (API) | test_api | Search with category filter | ✅ |
| Integration (API) | test_api | Documents and categories | ✅ |
| Integration (API) | test_api | Feedback is stored and validated | ✅ |
| Integration (API) | test_api | Admin endpoints require token | ✅ |
| Integration (API) | test_api | New document becomes searchable | ✅ |
| Integration (API) | test_api | Analytics count questions and unanswered | ✅ |
| Integration (API) | test_auth | Sign in is off without client id | ✅ |
| Integration (API) | test_features_v2 | Has categories with questions in three languages | ✅ |
| Integration (API) | test_features_v2 | History is limited | ✅ |
| Integration (API) | test_features_v2 | Manifest and service worker are served from root | ✅ |
| Integration (API) | test_features_v2 | Too many questions from one ip get 429 | ✅ |
| Acceptance | test_acceptance | Student asks question and gets answer | ✅ |
| Acceptance | test_acceptance | Student can verify the sources | ✅ |
| Acceptance | test_acceptance | Student asks in russian | ✅ |
| Acceptance | test_acceptance | Student searches documents with category filter | ✅ |
| Acceptance | test_acceptance | Student sees suggested questions | ✅ |
| Acceptance | test_acceptance | Student rates the answer | ✅ |
| Acceptance | test_acceptance | Advisor gets no guess when sources are missing | ✅ |
| Acceptance | test_acceptance | Advisor reads full text of a document | ✅ |
| Acceptance | test_acceptance | Administrator adds document | ✅ |
| Acceptance | test_acceptance | Administrator sees analytics | ✅ |
| Acceptance | test_acceptance | Admin functions are protected | ✅ |
| Acceptance | test_auth | Student signs in sees profile and signs out | ✅ |
| Acceptance | test_auth | Personal gmail and foreign tokens are refused | ✅ |
| Acceptance | test_auth | Anonymous students can still ask | ✅ |
| Acceptance | test_auth | History is saved in the account and private | ✅ |
| Acceptance | test_auth | Admin email opens analytics without token | ✅ |
| Acceptance | test_features_v2 | Kazakh question is answered with kazakh fallback text | ✅ |
| Acceptance | test_features_v2 | Off topic question is refused in the language of the question | ✅ |
| Acceptance | test_features_v2 | Every english faq question is answered with a source | ✅ |
| Acceptance | test_features_v2 | Handbook facts are found | ✅ |
| Acceptance | test_features_v2 | Short follow up uses the previous question | ✅ |
<!-- /AUTO -->

### 7.3 Customer acceptance tests (Given / When / Then)

Every acceptance test is an automated test that drives the system through its public HTTP API, exactly as the web page
does. The table is generated from the Given / When / Then comments in the test code.

<!-- AUTO:gwt -->
| Story | Given | When | Then | Automated test |
|---|---|---|---|---|
| US1.1 | the knowledge base is loaded | the student asks a question in natural language | the system shows an answer built from the documents | `test_us1_1_student_asks_question_and_gets_answer` ✅ |
| US1.1 | sign-in is enabled | a student who did not sign in asks a question | the question is answered as before (sign-in is optional) | `test_at_auth_5_anonymous_students_can_still_ask` ✅ |
| US1.2 | the student received an answer | the student looks at the sources | each source has a document title, a section, a link and the original passage | `test_us1_2_student_can_verify_the_sources` ✅ |
| US1.3 | a student who writes in Russian | the student asks "Как оплатить обучение через Kaspi?" | the system detects Russian and answers from the payment document | `test_us1_3_student_asks_in_russian` ✅ |
| US1.4 | the category "Scholarships and payments" | the student searches "discount" in this category | only documents of this category are returned | `test_us1_4_student_searches_documents_with_category_filter` ✅ |
| US1.5 | a new visitor | the page loads the suggestions | at least five ready-made questions are offered, including a Russian one | `test_us1_5_student_sees_suggested_questions` ✅ |
| US1.6 | an answered question | the student presses "helpful" | the feedback is saved and visible to the administrator in the analytics | `test_us1_6_student_rates_the_answer` ✅ |
| US1.7 | the student asked "Who can get academic leave?" | the student asks the short follow-up "and for paid students?" | the follow-up is answered from the academic-leave document | `test_at_followup_1_short_follow_up_uses_the_previous_question` ✅ |
| US1.8 | a student who writes in Kazakh | the student asks which grade keeps the scholarship | Kazakh is detected and the answer cites a scholarship document | `test_at_lang_3_kazakh_question_is_answered_with_kazakh_fallback_text` ✅ |
| US1.9 | the FAQ catalogue | the student taps any FAQ question | the question is answered and the answer cites at least one source | `test_at_faq_2_every_english_faq_question_is_answered_with_a_source` ✅ |
| US1.10 | a signed-in student | a conversation is saved | it comes back from the account, another student does not see it, and it can be deleted | `test_at_auth_6_history_is_saved_in_the_account_and_private` ✅ |
| US1.11 | a student with a verified @sdu.edu.kz Google account | the student signs in | the profile shows the name, the session cookie is HttpOnly, and after signing out the session is gone | `test_at_auth_3_student_signs_in_sees_profile_and_signs_out` ✅ |
| US1.11 | a personal Gmail account, a token of another app, an expired or a forged token | it is used to sign in | sign-in is refused (403 for a non-SDU account, 401 otherwise) and nobody is signed in | `test_at_auth_4_personal_gmail_and_foreign_tokens_are_refused` ✅ |
| US2.1 | a question that the documents do not cover | the system cannot find a reliable source | it refuses to answer and points to the SSC e-mail instead of inventing facts | `test_us2_1_advisor_gets_no_guess_when_sources_are_missing` ✅ |
| US2.2 | the list of documents of a category | the advisor opens one document | the full original text and the source link are shown | `test_us2_2_advisor_reads_full_text_of_a_document` ✅ |
| US3.1 | a valid administrator token | the administrator adds a new document | the document is immediately found by a question | `test_us3_1_administrator_adds_document` ✅ |
| US3.2 | several questions were asked, one of them unanswerable | the administrator opens the analytics | totals, answered rate and the list of unanswered questions are shown | `test_us3_2_administrator_sees_analytics` ✅ |
| US3.3 | a user without the token | they try to add a document or open analytics | access is denied | `test_us3_3_admin_functions_are_protected` ✅ |
| US3.3 | ADMIN_EMAILS lists the administrator's e-mail | a student and then the administrator sign in and open the analytics | only the administrator gets it, and the admin token still works without an account | `test_at_auth_7_admin_email_opens_analytics_without_token` ✅ |
<!-- /AUTO -->

### 7.4 Additional testing: answer quality evaluation

**Why it matters.** For a RAG system the main risk is not a crash but a confident wrong answer about a deadline, a fee
or a grade rule. Unit tests cannot show this, so the hub is measured on a gold set of real student questions in three
languages with the expected source document, plus off-topic questions that must be refused. The confidence threshold
(`MIN_CONFIDENCE`) was chosen with `scripts/calibrate.py` on this set to balance answered and refused questions.

<!-- AUTO:eval -->
| Measure | Value |
|---|---|
| Answerable questions in the gold set | 49 |
| Answered | 93.9% |
| Correct document ranked first | 87.8% |
| Correct document among the cited sources | 91.8% |
| Unanswerable (off-topic) questions | 12 |
| Correctly refused | 91.7% |
| Retrieval latency, median / 95th percentile | 2.2 ms / 2.5 ms |

Questions the system still gets wrong:

- "When does the scholarship restart after summer retakes?": refused (confidence 0.50)
- "What are the reasons to be expelled from the university?": refused (confidence 0.44)
- "How long can I keep a library book?": refused (confidence 0.43)
- "Академиялық ұтқырлық үшін қандай GPA керек?": answered from a wrong document (confidence 0.70)
<!-- /AUTO -->

<!-- pagebreak -->

Limits of this evaluation. The gold set is small (49 answerable and 12 off-topic questions) and was written by the developers, the corpus has 21 documents, and the confidence threshold was tuned on this corpus. The results are good enough for a pilot but are not a proof for the whole university; the evaluation has to be repeated when the corpus grows.

Readiness for a pilot. The tests show that the system is ready for a pilot with the SSC. Conditions: review of the corpus by the SSC (IR7), more usability sessions with the full seven-task protocol and SUS (section 7.1.2), and a persistent database before wider use (section 8).

## 8. Project Software Maintenance

### 8.1 Maintenance plan

| # | Problem / activity | Solution | Expected results |
|---|---|---|---|
| 1 | SDU rules and the academic calendar change every semester | At the start of each semester the knowledge manager updates data/docs/ (or uses the admin form) and re-runs the tests and the evaluation | Answers always follow the current rules |
| 2 | Some questions stay unanswered or get "not helpful" | Weekly review of the unanswered list and ratings in the admin analytics; add missing documents, FAQ entries and lexicon words | Answered rate and helpful rate grow |
| 3 | The free host has a temporary disk: accounts, history and analytics are lost on redeploy | Move to a persistent database (Render disk, managed PostgreSQL or a university server) | No data loss; long-term analytics |
| 4 | The free instance sleeps after 15 minutes | Paid plan or a university server; or a health check ping during the semester | Answers in seconds at any time |
| 5 | Model or API changes (models get retired, quotas change) | The model name is a setting (LLM_MODEL); failures are logged and the extractive answer is used | No downtime when a model changes |
| 6 | Secrets leak or expire | Keep keys only in Render environment variables; rotate GEMINI_API_KEY, ADMIN_TOKEN and SESSION_SECRET each semester or after a leak | Only the team controls the service |
| 7 | Security and dependency updates | Monthly pip install -U in a branch, full test run, then deploy | Known vulnerabilities fixed |
| 8 | Need for more features | Next releases: document versions and validity dates, FAQ editing in the admin page, PDF upload, integration with my.sdu.edu.kz, Telegram bot | Wider use by students and staff |
| 9 | Cross-language search is based on words and a small RU/KK lexicon, not on meaning | Replace the LSA part by multilingual dense embeddings (Russian, Kazakh, English) and a vector index; keep BM25 for exact words; re-tune MIN_CONFIDENCE on an extended gold set of at least 200 questions | Correct document first for 95% or more of the questions on the extended gold set; fewer wrong refusals |
| 10 | No backups, monitoring or automatic checks before a release | Daily backup of the SQLite file and the documents; monitoring of availability and response time; a CI pipeline that runs the 65 tests and the evaluation before every release | Availability of 99% or more during the semester; no release without passing tests |

### 8.2 Operating instructions

**Add or update a document (permanent).** Create `data/docs/<slug>.md` with front matter `title`, `category`,
`source_url` (official page) and optional `source_note`, then `## Section` headings with the text. Run
`python -m pytest -q` and `python scripts/evaluate.py`, commit, push and deploy. The admin form adds a document at once,
but on the free host it disappears after the next deploy.

**Deploy.** Render → service *sdu-knowledge-hub* → Manual Deploy → Deploy latest commit. Check
`/api/health`: the number of documents, `llm_provider: gemini` and the sign-in client id.

**Logs.** Render → Logs. Failed model calls are logged with the reason; answers without citations are logged as warnings.

**Admins.** Add the e-mail to `ADMIN_EMAILS` in Render (comma separated) and redeploy.

### 8.3 Known issues and limitations

- Fallback answers to Russian and Kazakh questions quote the English source text when the model is unavailable.
- Two category names differ only in word order ("Exams and grades", "Grades and exams"); they should be merged.
- The Google sign-in button may show the browser's language instead of the selected interface language.
- The free Gemini tier may use requests to improve Google products: only public regulations are sent, never personal data.
- Questions the gold set still gets wrong are listed in section 7.4.

<!-- pagebreak -->

## Appendix A. How to keep this document up to date

This document lives in the repository as `docs/DOCUMENTATION.md`; the Word file for submission is built from it.

1. When a feature is added, update the relevant text sections by hand: user stories (1.2), functional requirements
   (1.3), task list (2), architecture diagram (3), screens (5.2) and the document history below.
2. Tables marked as *generated* are refreshed automatically: project numbers, corpus, data model and data dictionary,
   API, configuration, code fragments, test results, Given / When / Then table, walkthrough and evaluation results.
   New acceptance tests appear in 7.3 when they have `# Given`, `# When`, `# Then` comments (and `# Story: USx.y`
   if the test name does not start with `test_usX_Y`).
3. Rebuild:

```bash
python scripts/evaluate.py        # when retrieval or documents changed
python scripts/e2e_ui.py          # when the interface changed (new screenshots)
python scripts/build_docs.py      # refresh generated parts, diagrams and docs_build/Project_documentation.docx
python scripts/build_docs.py --check   # list TODO markers that are still open
```

Diagrams are written in Mermaid inside this file (GitHub shows them directly) and rendered to `docs/diagrams/`.

## Appendix B. Document history

| Version | Date | Changes |
|---|---|---|
| 0.3 | 2 December 2026 | Draft for the progress review: requirements, planned architecture and data model |
| 1.0 | 4 December 2026 | Full documentation of the working system: Gemini answers, Kazakh and Russian, FAQ, PWA redesign, Render deployment, sign-in with the SDU Google account, test results and evaluation |
| 1.1 | 8 December 2026 | Integrated team additions: roles, Figma and video links, technology choices, knowledge-base notes and extended maintenance plan |
| 1.2 | 8 December 2026 | Final consolidated documentation; confirmed four first-time users completed the medical-certificate task without help, recorded completion times and oral usability ratings (4.5/5); SUS was not administered |
