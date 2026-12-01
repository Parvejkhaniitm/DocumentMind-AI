from pathlib import Path

import pymupdf as fitz


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output" / "pdf" / "DocuMind_AI_Interview_Guide.pdf"
OUTPUT.parent.mkdir(parents=True, exist_ok=True)

PAGE_W, PAGE_H = 595, 842
NAVY = (0.08, 0.13, 0.22)
INK = (0.14, 0.19, 0.27)
MUTED = (0.36, 0.42, 0.50)
TEAL = (0.02, 0.55, 0.55)
BLUE = (0.20, 0.37, 0.72)
GOLD = (0.86, 0.60, 0.17)
PALE = (0.94, 0.96, 0.98)
PALE_TEAL = (0.90, 0.96, 0.95)
WHITE = (1, 1, 1)
LINE = (0.84, 0.88, 0.92)


def rgb(value: str) -> tuple[float, float, float]:
    value = value.lstrip("#")
    return tuple(int(value[index : index + 2], 16) / 255 for index in (0, 2, 4))


def wrap(text: str, width: float, size: float, font: str = "helv") -> list[str]:
    lines: list[str] = []
    for paragraph in text.split("\n"):
        if not paragraph:
            lines.append("")
            continue
        words = paragraph.split()
        line = ""
        for word in words:
            candidate = f"{line} {word}".strip()
            if fitz.get_text_length(candidate, fontname=font, fontsize=size) <= width:
                line = candidate
            elif line:
                lines.append(line)
                line = word
            else:
                # Keep an unusually long token inside the page bounds.
                piece = ""
                for character in word:
                    candidate = piece + character
                    if fitz.get_text_length(candidate, fontname=font, fontsize=size) > width:
                        lines.append(piece)
                        piece = character
                    else:
                        piece = candidate
                line = piece
        if line:
            lines.append(line)
    return lines


def draw_paragraph(page, x, baseline, text, width, size=10, color=INK, leading=None, font="helv"):
    leading = leading or size * 1.35
    lines = wrap(text, width, size, font)
    for line in lines:
        if line:
            page.insert_text((x, baseline), line, fontname=font, fontsize=size, color=color)
        baseline += leading
    return baseline


def draw_header(page, section: str, title: str, subtitle: str, number: int, total: int):
    page.draw_rect(fitz.Rect(0, 0, PAGE_W, PAGE_H), color=WHITE, fill=WHITE)
    page.draw_rect(fitz.Rect(0, 0, PAGE_W, 9), color=NAVY, fill=NAVY)
    page.insert_text((42, 38), section.upper(), fontname="hebo", fontsize=8.5, color=TEAL)
    page.insert_text((42, 75), title, fontname="hebo", fontsize=24, color=NAVY)
    draw_paragraph(page, 43, 98, subtitle, PAGE_W - 86, size=9.4, color=MUTED, leading=12)
    page.draw_line((42, 125), (PAGE_W - 42, 125), color=LINE, width=0.7)
    page.draw_line((42, PAGE_H - 42), (PAGE_W - 42, PAGE_H - 42), color=LINE, width=0.7)
    page.insert_text((42, PAGE_H - 26), "DOCUMIND AI  |  INTERVIEW FIELD GUIDE", fontname="hebo", fontsize=7.2, color=MUTED)
    page.insert_text((PAGE_W - 83, PAGE_H - 26), f"{number:02d} / {total:02d}", fontname="hebo", fontsize=7.2, color=MUTED)


def draw_card(page, y, title, body, *, x=42, width=PAGE_W - 84, body_size=10.0, fill=PALE, accent=TEAL):
    body_x = x + 16
    body_width = width - 32
    body_lines = wrap(body, body_width, body_size)
    leading = body_size * 1.32
    height = 39 + len(body_lines) * leading + 12
    rect = fitz.Rect(x, y, x + width, y + height)
    page.draw_rect(rect, color=LINE, fill=fill, width=0.6)
    page.draw_rect(fitz.Rect(x, y, x + 4, y + height), color=accent, fill=accent)
    page.insert_text((body_x, y + 21), title, fontname="hebo", fontsize=11.2, color=NAVY)
    baseline = y + 40
    for line in body_lines:
        if line:
            page.insert_text((body_x, baseline), line, fontname="helv", fontsize=body_size, color=INK)
        baseline += leading
    return height


def standard_page(doc, number, total, section, title, subtitle, cards, note=None):
    page = doc.new_page(width=PAGE_W, height=PAGE_H)
    draw_header(page, section, title, subtitle, number, total)
    y = 143
    bottom = PAGE_H - 57
    for index, card in enumerate(cards):
        card_title, body = card[:2]
        fill = card[2] if len(card) > 2 else (PALE if index % 2 == 0 else WHITE)
        accent = card[3] if len(card) > 3 else (TEAL if index % 2 == 0 else BLUE)
        height = draw_card(page, y, card_title, body, body_size=9.8, fill=fill, accent=accent)
        y += height + 9
    if note:
        note_lines = wrap(note, PAGE_W - 112, 9.2)
        note_h = 22 + len(note_lines) * 12.2
        y += 2
        if y + note_h > bottom:
            raise ValueError(f"Page {number} note overflowed: {title}")
        rect = fitz.Rect(42, y, PAGE_W - 42, y + note_h)
        page.draw_rect(rect, color=GOLD, fill=(1.0, 0.97, 0.88), width=0.8)
        baseline = y + 17
        for line in note_lines:
            page.insert_text((54, baseline), line, fontname="helv", fontsize=9.2, color=NAVY)
            baseline += 12.2
    if y > bottom + 5 and not note:
        raise ValueError(f"Page {number} overflowed by {y - bottom:.1f} points: {title}")
    return page


def cover_page(doc, total):
    page = doc.new_page(width=PAGE_W, height=PAGE_H)
    page.draw_rect(fitz.Rect(0, 0, PAGE_W, PAGE_H), color=NAVY, fill=NAVY)
    page.draw_rect(fitz.Rect(0, 0, 12, PAGE_H), color=TEAL, fill=TEAL)
    page.draw_rect(fitz.Rect(42, 52, 107, 56), color=GOLD, fill=GOLD)
    page.insert_text((42, 95), "YOUR PROJECT, CLEARLY EXPLAINED", fontname="hebo", fontsize=9, color=(0.64, 0.88, 0.85))
    page.insert_text((42, 170), "DocuMind AI", fontname="hebo", fontsize=36, color=WHITE)
    page.insert_text((42, 211), "Interview Field Guide", fontname="hebo", fontsize=22, color=(0.81, 0.87, 0.94))
    page.insert_text((44, 250), "Architecture  |  RAG  |  Security  |  Trade-offs  |  Practice", fontname="helv", fontsize=10, color=(0.74, 0.81, 0.89))
    # Architecture motif
    nodes = [
        (42, 340, 170, 402, "React UI", TEAL),
        (213, 340, 341, 402, "FastAPI", BLUE),
        (384, 340, 552, 402, "Postgres + vectors", (0.36, 0.45, 0.62)),
        (115, 451, 243, 513, "Redis + Celery", (0.36, 0.45, 0.62)),
        (351, 451, 479, 513, "S3 storage", TEAL),
    ]
    for x1, y1, x2, y2, text, fill in nodes:
        page.draw_rect(fitz.Rect(x1, y1, x2, y2), color=fill, fill=fill, width=0.7)
        tw = fitz.get_text_length(text, fontname="hebo", fontsize=9.4)
        page.insert_text(((x1 + x2 - tw) / 2, (y1 + y2) / 2 + 3), text, fontname="hebo", fontsize=9.4, color=WHITE)
    for a, b in [((170, 371), (213, 371)), ((341, 371), (384, 371)), ((277, 402), (179, 451)), ((243, 482), (351, 482))]:
        page.draw_line(a, b, color=(0.64, 0.74, 0.83), width=1.4)
    page.insert_text((42, 603), "Built around one promise", fontname="hebo", fontsize=15, color=WHITE)
    draw_paragraph(
        page,
        42,
        628,
        "Users ask questions about documents in their workspace. DocuMind retrieves relevant passages, asks a configured model to answer from those passages, and returns citations that the API validates.",
        PAGE_W - 84,
        size=11,
        color=(0.84, 0.89, 0.94),
        leading=16,
    )
    page.draw_line((42, 742), (PAGE_W - 42, 742), color=(0.31, 0.39, 0.51), width=0.8)
    page.insert_text((42, 774), "Study from the code. Explain what is implemented and what is still a limitation.", fontname="helv", fontsize=9.3, color=(0.72, 0.80, 0.88))
    page.insert_text((PAGE_W - 83, PAGE_H - 26), f"01 / {total:02d}", fontname="hebo", fontsize=7.2, color=(0.72, 0.80, 0.88))


def diagram_page(doc, number, total):
    page = doc.new_page(width=PAGE_W, height=PAGE_H)
    draw_header(page, "System design", "Architecture at a glance", "Be ready to draw this from memory and explain the trust boundaries.", number, total)

    def node(x, y, w, h, label, color):
        rect = fitz.Rect(x, y, x + w, y + h)
        page.draw_rect(rect, color=color, fill=color, width=0.7)
        lines = wrap(label, w - 14, 8.7, "hebo")
        lh = 11
        first = y + (h - len(lines) * lh) / 2 + 9
        for line in lines:
            tw = fitz.get_text_length(line, fontname="hebo", fontsize=8.7)
            page.insert_text((x + (w - tw) / 2, first), line, fontname="hebo", fontsize=8.7, color=WHITE)
            first += lh
        return rect

    ui = node(42, 177, 105, 55, "Browser / React", TEAL)
    api = node(183, 177, 105, 55, "FastAPI", BLUE)
    pg = node(324, 177, 116, 55, "Postgres + pgvector", (0.34, 0.42, 0.60))
    llm = node(466, 177, 87, 55, "LLM provider", (0.40, 0.47, 0.58))
    redis = node(75, 306, 105, 55, "Redis queue", (0.40, 0.47, 0.58))
    worker = node(225, 306, 112, 55, "Celery worker", TEAL)
    store = node(386, 306, 140, 55, "RustFS / S3", (0.34, 0.42, 0.60))
    for a, b in [((147, 204), (183, 204)), ((288, 204), (324, 204)), ((288, 194), (466, 194)), ((235, 232), (128, 306)), ((180, 333), (225, 333)), ((337, 333), (386, 333)), ((281, 306), (382, 232))]:
        page.draw_line(a, b, color=MUTED, width=1.2)
    page.insert_text((42, 266), "HTTPS / JSON", fontname="helv", fontsize=7.8, color=MUTED)
    page.insert_text((174, 272), "async job", fontname="helv", fontsize=7.8, color=MUTED)
    page.insert_text((344, 287), "extract, chunk, embed", fontname="helv", fontsize=7.8, color=MUTED)
    # small flow note
    flow = fitz.Rect(42, 384, PAGE_W - 42, 429)
    page.draw_rect(flow, color=LINE, fill=PALE_TEAL, width=0.6)
    page.insert_text((56, 402), "UPLOAD: Browser -> API -> object storage + metadata -> Redis -> worker -> pages/chunks/vectors", fontname="hebo", fontsize=8.4, color=NAVY)
    page.insert_text((56, 418), "QUESTION: API embeds query -> workspace-filtered pgvector search -> evidence -> LLM -> checked citations", fontname="helv", fontsize=8.4, color=INK)
    y = 447
    cards = [
        ("API is the policy boundary", "The browser improves usability, but the API checks the user's session, workspace membership, and role for every protected operation."),
        ("Database and object storage have different jobs", "PostgreSQL holds users, memberships, file metadata, extracted source units, conversations, and 384-dimensional vectors. RustFS stores original file bytes through the S3 API."),
        ("Slow ingestion is off the request path", "The API queues work in Redis. A Celery worker extracts text and builds the index so an upload request can return quickly with a queued status."),
    ]
    for title, body in cards:
        h = draw_card(page, y, title, body, body_size=9.6, fill=PALE, accent=TEAL)
        y += h + 9
    if y > PAGE_H - 53:
        raise ValueError("Architecture page overflow")
    return page


def main():
    doc = fitz.open()
    total = 16
    cover_page(doc, total)

    standard_page(doc, 2, total, "Start here", "Your 90-second project story", "Use this as a framework, then say it naturally in your own words.", [
        ("90-second answer", "DocuMind AI is a workspace-scoped document Q&A app. A user creates a workspace, uploads a PDF or DOCX, and can search its text or ask a question. The API validates the upload and access rights, stores the original file in private S3-compatible storage, and queues extraction through Redis and Celery. The worker extracts source text, splits it into overlapping tokenizer-aware chunks, creates normalized 384-dimensional embeddings, and stores the chunks in PostgreSQL with pgvector. At question time, the API embeds the query, retrieves only ready chunks from the authorized workspace, and sends bounded evidence to an OpenAI-compatible provider. The API accepts citations only when their chunk IDs are among the retrieved evidence. The React frontend handles sign-in, workspaces, document status, search, and conversations."),
        ("Short answer", "It helps a team find facts in private workspace documents and ask grounded questions. The key design ideas are asynchronous ingestion, workspace-level authorization in the backend, and citations validated against retrieved chunks."),
        ("Your role and ownership", "Describe accurately what you personally designed, implemented, tested, and learned. If asked about AI assistance or collaboration, be transparent. Your credibility comes from tracing a request through the actual code and discussing trade-offs, not from claiming every line was written unaided."),
    ], note="Do not say the system is publicly deployed or that retrieval accuracy has been measured. The Compose stack exists, but this Windows environment previously showed that Docker was unavailable.")

    diagram_page(doc, 3, total)

    standard_page(doc, 4, total, "Workflow 1", "Upload to searchable chunks", "Tell this story as a sequence of trust checks, durable writes, and asynchronous work.", [
        ("1. Authenticate and authorize", "The browser calls POST /api/v1/workspaces/{workspace_id}/documents with a bearer token and multipart field named upload. Authentication validates the signed access token and its revocable session. Workspace membership is checked; upload requires owner or editor."),
        ("2. Bound and validate the file", "The request-size middleware bounds multipart bytes. The route also caps file bytes at 20 MiB by default, sanitizes the filename, checks extension and PDF signature, and validates DOCX as a ZIP containing expected Word files. DOCX expansion is capped at 100 MiB."),
        ("3. Store, record, enqueue", "The API writes the original object under a randomized workspace/document key, computes SHA-256 metadata, commits a queued document row, and dispatches a Celery job. The endpoint returns 202 Accepted; that means queued, not processed."),
        ("4. Extract, chunk, embed", "The worker downloads the file. PDF text is extracted by page; DOCX content is traversed in document order and represented as one source unit. Empty or scanned PDFs fail clearly. Text is chunked and embedded, then source units and vectors are committed."),
    ], note="Default bounds: 20 MiB upload, 100 MiB uncompressed DOCX, 500 PDF pages, and 5 million extracted text characters. They are configurable, not universal limits.")

    standard_page(doc, 5, total, "Workflow 2", "Search to cited answer", "Explain the path from a user question to a saved answer and a verifiable citation.", [
        ("1. Validate conversation scope", "The API checks workspace membership and queries the conversation by workspace ID and creating user ID. A conversation belonging to another user is returned as not found."),
        ("2. Retrieve evidence", "The embedding adapter encodes the question using the configured model. SQL ranks chunks by cosine distance and filters both chunk and document workspace IDs, ready status, and the currently configured embedding-model name."),
        ("3. Decide whether evidence is enough", "The API keeps passages at or above the configured minimum relevance score. If none remain, it stores an insufficient_evidence answer and does not call the LLM provider."),
        ("4. Generate and validate citations", "When evidence exists, the API sends the question, up to six retrieved passages by default, and up to eight recent messages to the provider. Passage text is explicitly untrusted. Returned chunk IDs are parsed and intersected with the allowed retrieved IDs before source records are saved."),
        ("5. Persist and return", "The user message and assistant answer are saved, cited chunk IDs become message-source rows, and the response contains document name and source/page metadata. PDF page numbers are available; DOCX page number is null."),
    ])

    standard_page(doc, 6, total, "RAG concepts", "What happens inside the retrieval pipeline", "Know these definitions well enough to explain them without jargon.", [
        ("Embedding", "An embedding is a numeric vector that represents semantic features of text. Similar passages tend to be closer in vector space than unrelated passages. The default sentence-transformer model produces 384 dimensions."),
        ("Chunking", "A document is split into smaller passages before embedding. The default window is 220 tokenizer wordpieces with 40 wordpieces of overlap. Boundaries try to preserve sentence and word boundaries. Overlap helps keep a fact near context that crossed a window edge."),
        ("Cosine distance and score", "The SQL query uses pgvector cosine distance; lower distance ranks nearer. The API converts distance to a bounded similarity with 1 - distance. The default RAG threshold is 0.25 and top-k is 6. These defaults are configuration, not evidence of measured quality."),
        ("Grounded generation", "Retrieval-augmented generation supplies selected source passages to a language model along with the question. The model writes an answer, but the API independently validates every returned citation ID. This reduces unsupported citations; it does not guarantee every sentence is factually correct."),
        ("Why not fine-tune?", "RAG keeps changing document knowledge outside the model weights, provides source passages for traceability, and avoids a training pipeline. It still requires retrieval evaluation, prompt design, privacy controls, and answer-quality review."),
    ])

    standard_page(doc, 7, total, "Security", "Authentication and tenant isolation", "Interviewers will look for server-side enforcement, revocation, and careful handling of untrusted content.", [
        ("Password and token handling", "Passwords are hashed with pwdlib's recommended Argon2 configuration. Access and refresh tokens are JWTs signed with HS256 and include subject, session ID, token type, issuer, audience, issue time, expiry, and a token ID. The default access lifetime is 15 minutes; refresh lifetime is 30 days."),
        ("Refresh rotation and revocation", "The database stores a SHA-256 digest of the refresh token rather than the token itself. Refresh validates the session and digest, then conditionally replaces the stored digest. Logout revokes the session; protected requests recheck the session so revocation takes effect before token expiry."),
        ("Workspace authorization", "The API checks a membership row on workspace routes. Owners can manage members, owners and editors can upload/delete/reprocess documents, and viewers can read. Retrieval filters workspace IDs at the database query, not only in React."),
        ("Untrusted input", "Uploads are bounded and structurally checked; extracted passages are passed as data rather than instructions. LLM output is treated as untrusted too: citation IDs must match retrieved candidates. Secrets stay in environment configuration and error responses avoid exposing internal exception details."),
        ("Honest security gap", "The frontend currently stores its token pair in localStorage. That is convenient but vulnerable if a script-injection bug ever executes. A stronger production design would move refresh credentials to secure HttpOnly SameSite cookies, keep access tokens short-lived/in memory, add rate limits, and review CSRF/XSS protections."),
    ])

    standard_page(doc, 8, total, "Data model", "The records behind the workflow", "A simple way to describe the schema: identity -> tenant -> source -> evidence -> answer.", [
        ("Identity and tenancy", "users hold normalized account identity; auth_sessions track refresh-token digests and expiry/revocation; workspaces define the tenant; workspace_members associates a user with a role. A membership primary key prevents duplicate user/workspace membership."),
        ("Documents and source locations", "documents store workspace, uploader, filename, content type, size, SHA-256, object key, status, page count, and safe error summary. document_pages store extracted source units and page references. PDF pages retain 1-based page numbers; DOCX source has no reliable page number."),
        ("Vectors and provenance", "chunks store document/workspace/source IDs, ordinal, text, a 384-dimensional embedding, and model name. message_sources links a saved assistant message to the supporting chunk and relevance score. Deleting a document cascades through source and chunk records."),
        ("Conversation privacy", "conversations belong to both a workspace and their creating user. messages store user and assistant turns and answer status. Reads filter by conversation ID, workspace ID, and user ID; membership is checked separately."),
        ("Why store embedding_model?", "It prevents a query vector from being compared blindly with vectors produced by a different model. Retrieval includes only chunks whose stored model name matches current configuration. Changing models still requires a reindexing plan."),
    ])

    standard_page(doc, 9, total, "Reliability", "Failures and consistency", "A strong answer describes what happens when each dependency fails.", [
        ("Bad or oversized file", "Reject before enqueueing with an appropriate 4xx response. Processing also has safe permanent errors for invalid/encrypted PDFs, no selectable text, excessive pages, empty DOCX, or expanded archive limits."),
        ("Object storage or database trouble", "Upload writes the object first, then the database row. If the database commit fails, it attempts to delete the newly stored object. This is a compensation path; it is not a fully atomic transaction across S3 and PostgreSQL."),
        ("Queue dispatch failure", "After storing metadata, if enqueueing fails the document is marked failed and the API returns 503. A more robust future design is a transactional outbox: commit an outbox event with metadata, then a dispatcher retries queue publication."),
        ("Transient worker failure", "The Celery task retries transient errors with exponential backoff up to three retries, then marks the document failed with a generic safe message. Permanent extraction/configuration errors fail without retrying."),
        ("LLM or embedding provider failure", "Embedding/retrieval failures map to a service-unavailable response. The LLM request has explicit connect/overall timeouts and is wrapped in a provider adapter error. If retrieved evidence is below threshold, generation is skipped and the answer is persisted as insufficient evidence."),
        ("Deletion", "The document first becomes deleting. The service removes the storage object, then deletes the metadata row; database cascades remove pages/chunks and citation links. If object deletion fails, the record remains deleting so the user can retry. Operational cleanup/alerts could be improved."),
    ])

    standard_page(doc, 10, total, "API and frontend", "How the browser talks to the service", "The UI is a client, never the source of authorization truth.", [
        ("API shape", "The FastAPI routes are versioned under /api/v1. Auth routes issue/refresh/revoke sessions. Workspace routes manage memberships. Document routes upload/list/read/delete/reprocess. Search routes return ranked passage metadata. Conversation routes create private history and accept questions."),
        ("Error contract", "Errors use a stable envelope with code, message, and request_id. Middleware adds a response X-Request-ID. Request validation failures return safe field details instead of internal stack traces."),
        ("React application", "The React/TypeScript single-page app supports register/sign-in, workspace selection/creation, overview, upload and processing states, retry/delete controls, semantic search, and conversations with source citations."),
        ("API client behavior", "The client attaches bearer access tokens, sends FormData without manually setting multipart Content-Type, normalizes errors into ApiError, handles 204 deletes, and coalesces concurrent 401 refresh attempts through a shared in-flight promise."),
        ("Demo flow", "Create account -> create workspace -> upload public or synthetic PDF/DOCX -> wait for ready -> search a phrase -> ask a question supported by a passage -> inspect the citation. The LLM key is only needed when enough evidence exists to generate an answer."),
    ])

    standard_page(doc, 11, total, "Quality and delivery", "What the checks prove - and do not prove", "Present tests as evidence about specific behavior, not as proof of production readiness.", [
        ("Backend checks", "29 unit tests cover password/token primitives, schema validation, tokenizer chunk boundaries, PDF/DOCX extraction, upload path/signature/size checks, retrieval metric calculations, workspace-filter SQL, and citation filtering/provider errors. Ruff checks style and formatting."),
        ("Frontend checks", "3 API-client tests cover login token storage, authenticated headers, a 401 refresh-and-retry flow, and structured HTTP errors. Oxlint runs, TypeScript compiles, and Vite creates a production bundle."),
        ("CI workflow", "GitHub Actions installs backend dev dependencies and runs pytest/Ruff. A Node 22 job runs npm ci, frontend tests, lint, and build. A Compose config validation step is included."),
        ("Deployment files", "Docker Compose describes PostgreSQL/pgvector, Redis, RustFS, API, Celery worker, and Nginx-served frontend. The API runs migrations before Uvicorn; health checks gate dependent services; the embedding model cache uses a named volume."),
        ("Verification gap", "The Windows terminal screenshot showed docker was not recognized. Therefore, do not claim you personally launched or end-to-end verified this Compose stack unless you have since installed Docker and done so. Unit tests do not replace PostgreSQL/Redis/object-store integration or browser end-to-end tests."),
    ])

    standard_page(doc, 12, total, "Trade-offs", "Decisions you may be asked to defend", "A strong answer states the trade-off, the current choice, and how you would decide whether to change it.", [
        ("Why async ingestion?", "Embedding and parsing may take longer than an HTTP request. A queue returns control to the browser quickly and makes retries possible. It adds eventual consistency, queue monitoring, and the need to handle duplicate/replayed jobs."),
        ("Why 220 tokens and 40 overlap?", "The default embedding model has a finite input window. A 220-wordpiece chunk leaves room for special tokens under its configured maximum; overlap preserves boundary context. The correct values still need evaluation against a labeled set."),
        ("Why exact vector search first?", "It is simpler to reason about and avoids approximate-index recall trade-offs at an unknown corpus size. Measure query latency and filtered recall first; then compare HNSW or IVFFlat under realistic workspace filters."),
        ("Why keep source units and chunks?", "Source units preserve page-level provenance and displayable text; chunks are retrieval units. Keeping both makes citations easier and allows re-chunking/re-embedding without re-extracting the original file, subject to retention policy."),
        ("Why external LLM adapter?", "The OpenAI-compatible interface isolates provider-specific request/response logic and keeps provider/model/base URL configurable. It avoids tying retrieval/storage to one model vendor, but provider behavior and JSON-mode support still vary."),
        ("Why S3-compatible storage?", "File bytes have different durability and scaling needs from relational metadata. An object-storage boundary lets local RustFS be replaced with a managed S3-compatible service without changing document routes."),
    ])

    standard_page(doc, 13, total, "Practice Q&A", "Architecture and RAG questions", "Try answering aloud in 30-60 seconds. Start with the principle, then point to the implementation.", [
        ("Q: Walk me through a question end to end.", "A: The API verifies membership and conversation ownership, embeds the question, retrieves ready chunks filtered to the workspace and matching model, applies a relevance threshold, and either saves insufficient evidence or calls the LLM with bounded passages. It validates returned chunk IDs and persists the answer and sources."),
        ("Q: How do you reduce hallucinations?", "A: I retrieve source passages, tell the model to use only those passages, treat document text as untrusted, require structured output, and validate citations against the retrieved IDs. This reduces unsupported claims and citations but does not prove answer faithfulness; that needs evaluation."),
        ("Q: How do you stop workspace A seeing workspace B?", "A: Every workspace route checks membership on the server. Search joins chunks to documents and filters both workspace IDs and ready status. Conversations also filter by creator. The UI role checks only hide controls; they are not the security boundary."),
        ("Q: Why use embeddings instead of keyword search?", "A: Dense vectors can retrieve semantically similar wording even when the query and passage do not share exact words. Keyword search can be complementary, especially for exact names, IDs, and rare terms; hybrid retrieval is a possible next experiment."),
        ("Q: What are the limits of cosine similarity?", "A: It is a ranking signal, not a calibrated probability of correctness. A raw threshold can behave differently across models and corpora, so the 0.25 default should be tuned on representative labeled questions and reviewed with citation/answer metrics."),
    ])

    standard_page(doc, 14, total, "Practice Q&A", "Security, data, and reliability questions", "Be candid when a feature is not implemented. Interviewers usually value sound judgment more than inflated claims.", [
        ("Q: How does refresh rotation work?", "A: The client sends its refresh JWT. The API checks signature, claims, session ownership, expiry, revocation, and the stored token digest. It creates a new pair and atomically replaces the stored digest only if the old digest is still current, which helps reject replay."),
        ("Q: What if the worker processes a job twice?", "A: The task loads current document status, skips missing/deleting records, extracts content, then deletes prior chunks/pages before writing a replacement index. I would still test repeated and concurrent delivery against PostgreSQL and consider explicit idempotency/job versioning."),
        ("Q: How do you handle model changes?", "A: Each chunk records the embedding-model name, and retrieval filters to the configured model so incompatible vectors are not mixed. A production migration should re-embed into a versioned index, compare quality, and switch traffic after validation."),
        ("Q: What have you measured?", "A: The code includes recall@k, MRR, and latency summaries for a manually labeled JSONL benchmark, but I have not run a representative dataset. I would not claim a quality improvement or latency target until that benchmark is run."),
        ("Q: What is missing for production?", "A: Public deployment, HTTPS and managed secrets, backups/restore drills, rate limiting and quotas, structured telemetry/alerts, DB-backed integration tests, browser E2E tests, and a representative retrieval/faithfulness evaluation. I would prioritize these before handling confidential or high-volume data."),
    ])

    standard_page(doc, 15, total, "Honest project boundaries", "Limitations and a credible next roadmap", "Use limitations to show engineering judgment. Do not list them as if they already exist.", [
        ("Implemented but not yet locally launched", "Dockerfiles and Compose configuration are in the repository. The user's Windows terminal previously reported that the docker command was missing. The code path should be described as a local demo stack until it has been built, started, and exercised."),
        ("Known functional limitations", "Scanned-PDF OCR is not implemented. DOCX has no page-accurate citations. The workspace add-member flow adds an existing account by UUID rather than sending invitations. Cross-encoder reranking and hybrid keyword/vector search are not implemented."),
        ("Requirements/docs mismatch to mention carefully", "The API contracts document mentions feedback submission, but the route is not present in the current API router. Do not present feedback as a shipped feature. Correct the contract or implement and test the endpoint later."),
        ("Priority 1: prove core flow", "Install Docker Desktop, use fresh secrets, run Compose, and execute register -> workspace -> upload -> ready -> search -> cited answer. Add PostgreSQL/Redis/RustFS integration coverage and one browser end-to-end test."),
        ("Priority 2: measure and harden", "Build a synthetic/public labeled query set; track recall@k, MRR, citation correctness, answer faithfulness, and p50/p95 latency. Add rate limits, provider budgets, safer refresh-token storage, cleanup/repair jobs, logs, and backup/restore tests."),
    ])

    standard_page(doc, 16, total, "Final prep", "Study plan, glossary, and demo checklist", "Use this as a compact rehearsal plan the day before the interview.", [
        ("30-minute study plan", "Minutes 0-5: pitch and user problem. 5-12: draw architecture and upload path. 12-18: explain embeddings, chunking, retrieval, threshold, and citation validation. 18-24: explain auth, tenant filters, and a failure path. 24-30: answer limitations and next steps without overclaiming."),
        ("Glossary", "RAG: retrieval-augmented generation. Embedding: numeric representation of text. Chunk: bounded passage indexed for retrieval. pgvector: PostgreSQL vector type/operators. Cosine distance: vector dissimilarity used to rank candidates. MRR: reciprocal rank of first relevant result. Recall@k: fraction of relevant items retrieved in the top k. Outbox: database event record used to reliably publish asynchronous work."),
        ("Before a live demo", "Use a small public/synthetic text-based PDF. Confirm Docker is installed and running. Check .env has fresh JWT/DB secrets and an LLM_API_KEY. Start Compose and wait for healthy API/frontend. Test login, upload, ready status, semantic search, answer, and citation. Avoid confidential files."),
        ("Five final rehearsal prompts", "1. What user problem did you solve? 2. What happens to an uploaded file? 3. How do you prevent cross-workspace retrieval? 4. What evidence shows retrieval quality? 5. What would you build next and why? Practice each in under one minute."),
        ("Your closing answer", "The project demonstrates a complete design across UI, API, data, background processing, and retrieval. The most important choices are workspace-scoped authorization, asynchronous ingestion, source-aware retrieval, and citation validation. The next step is to verify the full containerized flow and measure retrieval quality on a labeled dataset."),
    ])

    doc.set_metadata({
        "title": "DocuMind AI Interview Field Guide",
        "author": "DocuMind AI project notes",
        "subject": "Project-specific technical interview preparation",
        "keywords": "FastAPI, React, RAG, pgvector, Celery, interview preparation",
    })
    doc.save(OUTPUT, garbage=4, deflate=True)
    print(f"Wrote interview guide PDF ({len(doc)} pages)")


if __name__ == "__main__":
    main()
