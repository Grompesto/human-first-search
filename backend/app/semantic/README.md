# Semantic Representation Module

## 1. Overview

The Semantic Representation Module is responsible for transforming crawled web documents and search queries into dense vector representations using a pretrained embedding model.

Its primary purpose is to prepare semantic data that can later be consumed by other components of the Human-first Search project, particularly:

- **Hybrid Search:** combining dense semantic representations with other retrieval signals.
- **Reranking:** providing semantic representations and document information for evaluating candidate search results.

The module implements two main processing workflows:

1. Document processing: raw crawled documents are normalized, divided into semantic chunks, and converted into dense embeddings.
2. Query processing: search queries are normalized, formatted according to the embedding model's query requirements, and converted into dense embeddings.

The current implementation uses:

- Python 3.13
- PyTorch
- Sentence Transformers
- Hugging Face Transformers
- Qwen3-Embedding-0.6B
- Pydantic
- NumPy

The main orchestration interface is `SemanticEngine`.

---

## 2. Module Structure

The semantic module is located at:

`backend/app/semantic/`

Its current structure is:

semantic/
│
├── chunker.py
├── config.py
├── document_builder.py
├── embedder.py
├── embedding_service.py
├── engine.py
├── model_config.py
├── model_factory.py
├── normalizer.py
├── pipeline.py
├── query_encoder.py
│
├── chunking/
│   ├── chunker.py
│   ├── huggingface_tokenizer.py
│   └── tokenizer.py
│
├── io/
│   ├── jsonl_reader.py
│   └── live_jsonl_reader.py
│
└── schemas/
    ├── chunks.py
    ├── documents.py
    ├── embeddings.py
    └── normalized.py


### Main components

| Component | Responsibility |
|---|---|
| `engine.py` | Main interface and component initialization |
| `pipeline.py` | Orchestrates document processing |
| `normalizer.py` | Normalizes raw documents |
| `document_builder.py` | Builds semantic chunks |
| `chunking/chunker.py` | Splits documents into chunks |
| `chunking/tokenizer.py` | Defines the tokenizer interface |
| `chunking/huggingface_tokenizer.py` | Hugging Face tokenizer implementation |
| `model_factory.py` | Loads and configures the embedding model |
| `embedding_service.py` | Generates document embeddings |
| `query_encoder.py` | Generates query embeddings |
| `config.py` | Defines embedding and chunking configurations |
| `model_config.py` | Provides a default Qwen embedding configuration |
| `io/jsonl_reader.py` | Reads crawled documents from JSONL |
| `schemas/` | Defines input, intermediate, and output data models |

---

## 3. Architecture

The module separates document preparation, chunking, model initialization, and embedding generation into independent components.

This separation allows the embedding model and tokenizer to be configured independently of the document-processing logic.

### 3.1 Document Processing Workflow

Raw JSONL Documents
        |
        v
    JsonlReader
        |
        v
RawCrawledDocument
        |
        v
 DocumentNormalizer
        |
        v
 NormalizedDocument
        |
        v
SemanticDocumentBuilder
        |
        v
      Chunker
        |
        v
 SemanticChunk Objects
        |
        v
  EmbeddingService
        |
        v
EncodedSemanticChunk
        |
        v
    Dense Vector


### 3.2 Query Processing Workflow

     Search Query
          |
          v
      QueryEncoder
          |
          v
 Query Instruction Formatting
          |
          v
 Embedding Model
          |
          v
      EncodedQuery
          |
          v
      Dense Vector


### 3.3 Main architectural principles

The implementation follows several important principles:

- Document normalization is separated from chunking.
- Chunking is independent of the specific tokenizer implementation.
- Model loading is handled separately from embedding generation.
- Document and query encoding use the same loaded model instance.
- Pydantic schemas validate data passed between components.
- Embedding generation returns structured objects instead of modifying the original semantic chunks.
- The pipeline supports iterator-based processing to reduce the amount of pending embedding data.

---

## 4. Input Data Contract

The semantic module expects crawled documents represented by the `RawCrawledDocument` model.

The primary input format is JSON Lines (JSONL).

Each line represents one independent document.

### 4.1 JSONL Example

{
  "doc_id": "live_2866758844741450388",
  "url": "https://example.com/article",
  "title": "Example Article",
  "text": "The complete extracted content of the web page.",
  "metadata": {
    "query": "semantic search",
    "source": "duckduckgo_live",
    "has_full_text": true,
    "snippet": "Short description of the article.",
    "relevance_score": 0.88
  }
}


### 4.2 Input Fields

| Field | Type | Description |
|---|---|---|
| `doc_id` | string | Unique identifier assigned to the crawled document |
| `url` | string | Original document URL |
| `title` | string | Document title |
| `text` | string | Extracted document content |
| `metadata` | dictionary | Additional crawler information |

### 4.3 Validation Rules

`RawCrawledDocument` uses Pydantic validation.

Important constraints:

- `doc_id` cannot be empty.
- `url` must contain an HTTP or HTTPS scheme.
- `text` cannot contain only whitespace.
- Additional fields are rejected because the model uses `extra="forbid"`.
- The original text is preserved at the input-model stage.

The normalizer subsequently performs text cleanup.

### 4.4 Metadata

Metadata is preserved during document normalization and passed to the document builder.

The current crawler format can provide:

- Original search query.
- Source identifier.
- Whether full text was extracted.
- Short snippet.
- Original relevance score.

These values are not automatically incorporated into the embedding text.

The embedding text is constructed from selected document fields instead.

### 4.5 JSONL Reading

`JsonlReader` processes files line by line.

Its behavior includes:

- Skipping empty lines.
- Parsing individual JSON records.
- Validating each record against `RawCrawledDocument`.
- Tracking skipped blank lines.
- Raising `JsonlReadError` when a record cannot be parsed or validated.

The reader uses fail-fast behavior: an invalid record stops the current reading operation.

---

## 5. Document Normalization

Implementation:

`normalizer.py`

Class:

`DocumentNormalizer`

The normalizer converts raw crawler data into a consistent internal document representation.

### 5.1 Normalization Operations

The current implementation performs:

**Title normalization**

- Removes leading and trailing whitespace.
- Collapses repeated whitespace.

**Text normalization**

- Converts Windows and old Mac line endings to `\n`.
- Normalizes horizontal whitespace.
- Collapses consecutive blank lines.
- Removes unnecessary leading and trailing whitespace.

The normalizer also:

- Maps `doc_id` to `page_id`.
- Preserves document metadata.
- Adds the original `doc_id` to metadata.
- Sets `language` to `None`.

### 5.2 Output

The result is a `NormalizedDocument`.

Its main fields are:

| Field | Description |
|---|---|
| `page_id` | Internal document identifier |
| `url` | Original URL |
| `title` | Normalized title |
| `text` | Normalized document content |
| `language` | Optional language information |
| `metadata` | Preserved document metadata |

### 5.3 Important Limitations

The current normalizer does not implement:

- Language detection.
- HTML cleaning.
- Markdown removal.
- Navigation extraction.
- Cookie banner removal.
- Boilerplate detection.
- Semantic noise removal.

The quality of the extracted text therefore depends heavily on the crawler.

The normalizer should be understood as a structural text-cleaning component, not a complete web-content extraction system.

---

## 6. Tokenizer Abstraction

Directory:

`chunking/`

Files:

- `tokenizer.py`
- `huggingface_tokenizer.py`

The chunking implementation is independent of the tokenizer provider.

This allows different tokenizer implementations to be introduced without changing the main chunking algorithm.

### 6.1 Tokenizer Interface

`tokenizer.py` defines the abstract tokenizer interface.

The main data structure is:

`TokenSpan`

It represents a token and its character boundaries in the original text.

Its fields include:

- `token_id`
- `start`
- `end`

The tokenizer interface exposes:

`encode_with_offsets(text)`

This method returns token spans with character offsets.

It also provides:

`count_tokens(text)`

This method counts tokens by iterating over the generated spans.

The base iterator delegates to the list-producing tokenizer implementation. Consequently, the current Hugging Face implementation materializes token spans before iteration.

### 6.2 HuggingFaceTokenizer

Implementation:

`chunking/huggingface_tokenizer.py`

The current implementation uses:

- `AutoTokenizer.from_pretrained()`
- A fast Hugging Face tokenizer.
- Offset mapping.
- No special tokens.
- No automatic truncation.

The tokenizer is initialized using the embedding model name and revision.

Example:

tokenizer = HuggingFaceTokenizer(
    model_name="Qwen/Qwen3-Embedding-0.6B",
    revision="main",
)

The implementation requires a fast tokenizer because character offsets are needed by the chunking algorithm.

---

## 7. Chunking Strategy

Implementation:

`chunking/chunker.py`

Class:

`Chunker`

The active chunker is tokenizer-agnostic.

It uses token offsets to split the original text while preserving the original text content.

### 7.1 Configuration

The chunker receives a `ChunkingConfig`.

The current launch configuration is:

| Parameter | Value | Description |
|---|---:|---|
| `chunk_size` | 400 | Target maximum token count |
| `chunk_overlap` | 60 | Target overlap between adjacent chunks |
| `min_chunk_size` | 100 | Configured minimum chunk size |
| `short_document_threshold` | 350 | Threshold for treating a document as short |

These are the values used by `run_semantic.py`, not universal defaults for every possible engine configuration.

### 7.2 Chunking Process

The active implementation uses:

1. Tokenization with character offsets.
2. A bounded token buffer.
3. Paragraph and sentence boundary detection.
4. Preferred split positions.
5. Token-based fallback splitting.
6. Overlap between adjacent chunks.

The chunker attempts to preserve natural text boundaries instead of splitting every document at an arbitrary character position.

### 7.3 Preferred Boundaries

The implementation recognizes:

- Paragraph boundaries.
- Sentence punctuation followed by whitespace.

If a suitable boundary is available within the configured chunk window, it can be preferred over a strict token boundary.

If no suitable boundary is available, the chunker falls back to token-based splitting.

### 7.4 Overlap

Overlap allows adjacent chunks to share part of their content.

For example:

Chunk 1: [Tokens 1 ................................ 400]

Chunk 2:                         [Tokens 341 ............... 740]

This helps preserve context when relevant information crosses chunk boundaries.

The actual overlap can vary because the algorithm also considers natural text boundaries.

### 7.5 Short Documents

Documents below the configured short-document threshold can be represented as a single chunk.

The effective threshold is constrained by the configured chunk size.

### 7.6 Important Implementation Notes

Several details should be considered when modifying the chunker:

- `min_chunk_size` is validated by configuration but is not currently enforced by the main `iter_chunks()` algorithm.
- `merge_small_chunks()` exists but is not called by the main iterator.
- `_get_preferred_boundaries()` exists but is not used by the main chunking path.
- Sentence boundary detection is heuristic.
- The base tokenizer iterator materializes the token list.

The chunker should therefore not be described as a fully streaming or strictly minimum-size-enforcing implementation.

The exact maximum chunk size and overlap behavior should be verified when changing boundary-selection logic.

---

## 8. Semantic Document Builder

Implementation:

`document_builder.py`

Class:

`SemanticDocumentBuilder`

The document builder converts a normalized document into structured semantic chunks.

It combines:

- `Chunker`
- `Tokenizer`
- `ChunkingConfig`
- `SemanticChunk`

### 8.1 Main Responsibilities

The builder:

1. Receives a `NormalizedDocument`.
2. Counts document tokens.
3. Splits the document into raw chunks.
4. Constructs semantic chunk objects.
5. Builds enriched embedding text.
6. Generates deterministic chunk identifiers.
7. Attaches document metadata to each chunk.

### 8.2 Embedding Text Construction

The embedding text is enriched with contextual document information.

Its logical structure is:

Title: Document Title

Section: Section Heading

Language: Language

Content:
Original chunk content

The actual fields are assembled from the normalized document and chunk context.

The purpose is to provide additional context to the embedding model rather than embedding only isolated chunk text.

### 8.3 Chunk Identifiers

Chunk IDs are generated deterministically using SHA-256.

The identifier is based on:

- `page_id`
- `chunk_index`
- `clean_text`

The components are separated using a null byte before hashing.

The resulting identifier uses the prefix:

`sha256:`

This provides stable identifiers for identical chunk inputs.

### 8.4 SemanticChunk Metadata

Each chunk stores information including:

- Document URL.
- Document title.
- Heading path.
- Chunk index.
- Total number of chunks.
- Document token count.
- Truncation status.
- Original document metadata.

The builder also records whether the document is considered short.

### 8.5 Maximum Chunks per Document

The builder currently defaults to:

`max_chunks_per_doc = 64`

If a document generates more than the configured maximum, the builder keeps the first 64 chunks and discards the remaining chunks.

It marks the document as truncated in metadata.

This is important when processing very large web pages.

### 8.6 Streaming Behavior

The builder exposes:

- `iter_build()`
- `build()`

`build()` returns a complete list.

`iter_build()` exposes an iterator, but the current implementation first materializes the raw chunks of an individual document before yielding the resulting semantic chunk objects.

Therefore, processing is iterator-based across documents, but not fully streaming at every stage.

---

## 9. Embedding Model Configuration

Files:

- `config.py`
- `model_config.py`
- `model_factory.py`

The module separates model configuration from model initialization.

### 9.1 EmbeddingConfig

`EmbeddingConfig` defines the embedding model parameters.

Important fields:

| Parameter | Description |
|---|---|
| `model_name` | Hugging Face model identifier |
| `model_revision` | Model revision |
| `dimension` | Expected embedding dimension |
| `normalize_embeddings` | Whether embeddings should be normalized |
| `max_sequence_length` | Maximum input sequence length |
| `batch_size` | Embedding batch size |
| `device` | Device selection |
| `trust_remote_code` | Remote model-code setting |
| `query_instruction` | Optional query instruction |
| `document_instruction` | Optional document instruction |

The configuration uses Pydantic validation and rejects additional fields.

It is also immutable after creation.

### 9.2 ChunkingConfig

`ChunkingConfig` contains the parameters used by the active chunking implementation.

It validates:

- Positive and consistent chunk sizes.
- Overlap smaller than chunk size.
- Minimum size not exceeding the target chunk size.
- Short-document threshold not smaller than the configured minimum.

### 9.3 SemanticConfig

`SemanticConfig` groups:

- `config_version`
- `embedding`
- `chunking`

The current `SemanticEngine.from_config()` interface accepts `EmbeddingConfig` and `ChunkingConfig` separately rather than accepting `SemanticConfig` directly.

### 9.4 Current Qwen Configuration

`model_config.py` provides a `QWEN_CONFIG` configuration.

Its main parameters are:

| Parameter | Value |
|---|---|
| Model | `Qwen/Qwen3-Embedding-0.6B` |
| Revision | `main` |
| Dimension | 1024 |
| Normalization | Enabled |
| Maximum sequence length | 512 |
| Batch size | 1 |
| Device | CUDA |
| Trust remote code | Disabled |

The standalone launch script constructs its own `EmbeddingConfig` and additionally specifies a query instruction.

Therefore, the configuration in `run_semantic.py` should be considered authoritative when documenting that particular execution path.

---

## 10. Embedding Model Factory

Implementation:

`model_factory.py`

The `EmbeddingModelFactory` is responsible for loading and configuring the Sentence Transformers model.

The current implementation:

1. Loads the configured model.
2. Uses the configured revision.
3. Applies the configured trust-remote-code setting.
4. Configures the embedding dimension.
5. Selects the execution device.
6. Validates the resulting model configuration.

### 10.1 Device Selection

The factory supports:

- `auto`
- `cuda`
- `cpu`

Behavior:

**Auto**

Selects CUDA when available; otherwise selects CPU.

**CUDA**

Requires CUDA availability.

**CPU**

Explicitly selects CPU.

If CUDA is explicitly requested but unavailable, initialization fails instead of silently switching to CPU.

### 10.2 Model Validation

The factory validates:

- Model embedding dimension.
- Model maximum sequence length.
- Actual execution device.

The effective maximum sequence length is constrained by the configured maximum and the model's original maximum.

The model is loaded once and shared between document and query encoding services.

---

## 11. Document Embedding Service

Implementation:

`embedding_service.py`

Class:

`EmbeddingService`

This component generates dense vectors for semantic chunks.

It receives an already initialized Sentence Transformers model.

It does not load the model itself.

### 11.1 Document Encoding

The public method is:

`encode_chunks()`

It accepts semantic chunks and returns encoded chunk objects.

The model encodes:

`chunk.embedding_text`

rather than only `chunk.clean_text`.

This means document embeddings include the contextual information added by `SemanticDocumentBuilder`.

### 11.2 Encoding Method Selection

The service supports several model interfaces:

1. Configured document instruction through the model prompt parameter.
2. `encode_document()`, when available.
3. Standard `encode()` as a fallback.

### 11.3 Vector Validation

Generated vectors are converted to float32 NumPy arrays.

The service validates:

- Two-dimensional output.
- Correct number of embedding rows.
- Correct embedding dimension.
- Finite vector values.
- Nonzero vector norm.
- Expected normalization when enabled.

### 11.4 Output

The result is a list of:

`EncodedSemanticChunk`

Each result contains:

- Original `SemanticChunk`.
- Dense embedding vector.
- Embedding metadata.

The service does not mutate the original semantic chunk.

---

## 12. Query Encoder

Implementation:

`query_encoder.py`

Class:

`QueryEncoder`

The query encoder transforms a search query into the same embedding space used for document representations.

### 12.1 Query Processing

The current implementation:

1. Receives the raw query.
2. Normalizes whitespace.
3. Rejects empty queries.
4. Applies the configured query instruction when available.
5. Generates an embedding.
6. Validates the resulting vector.
7. Returns an `EncodedQuery`.

### 12.2 Query Instruction

The current launch configuration uses:

Given a web search query, retrieve relevant passages that answer the query

The formatted query is represented as:

Given a web search query, retrieve relevant passages that answer the query
Query: How does semantic search work?

This instruction helps the model interpret the input as a search query rather than a document.

### 12.3 Prompt Selection

The query encoder selects the available model interface in the following order:

1. Explicit `query_instruction` passed as a prompt.
2. Model-defined query prompt named `query`.
3. `encode_query()`, if available.
4. Standard `encode()` fallback.

### 12.4 Validation

The query encoder validates:

- Expected vector shape.
- Correct embedding dimension.
- Finite values.
- Nonzero norm.
- Normalization when enabled.

The output is an `EncodedQuery`.

### 12.5 Important Note

The `formatted_query` field is a representation of the intended formatted query.

When the model receives the instruction through a separate prompt parameter, this field should not automatically be interpreted as the exact serialized model input.

---

## 13. Semantic Engine

Implementation:

`engine.py`

Class:

`SemanticEngine`

`SemanticEngine` is the main public interface for using the semantic module.

It coordinates the initialization and execution of the underlying components.

### 13.1 Initialization

The main factory method is:

`SemanticEngine.from_config()`

It receives:

- `EmbeddingConfig`
- `ChunkingConfig`
- Tokenizer
- Configuration version
- Optional device override

It initializes:

- Embedding model.
- Document normalizer.
- Chunker.
- Semantic document builder.
- Embedding service.
- Query encoder.
- Semantic pipeline.

The same loaded model instance is used for both document and query encoding.

### 13.2 Public Methods

| Method | Description |
|---|---|
| `process_document()` | Processes one raw document |
| `process_documents()` | Processes multiple documents and returns a list |
| `iter_process_documents()` | Processes documents through an iterator |
| `iter_process_jsonl()` | Processes documents from a JSONL file |
| `encode_query()` | Encodes one search query |

### 13.3 Compatibility Validation

The engine provides a compatibility validation mechanism.

It checks:

- Document embedding metadata.
- Query embedding metadata.
- Model object identity between document and query encoders.

This helps ensure that queries and documents are encoded using compatible model configurations.

For reliable vector comparison, both representations should use the same embedding model, dimension, revision, and normalization settings.

---

## 14. Semantic Pipeline

Implementation:

`pipeline.py`

Class:

`SemanticPipeline`

The pipeline coordinates the document-processing workflow.

### 14.1 Processing a Single Document

`process_document()` performs:

1. Document normalization.
2. Semantic chunk construction.
3. Batch embedding generation.
4. Returning encoded chunks.

### 14.2 Processing Multiple Documents

`iter_process_documents()` processes multiple documents while maintaining a limited pending chunk buffer.

The configuration parameter is:

`max_pending_chunks`

Its default value is 4.

When the pending chunk count reaches this value, the pipeline sends the batch to the embedding service.

Remaining chunks are processed after the input iterator is exhausted.

### 14.3 Processing from JSONL

`iter_process_jsonl()` reads documents using `JsonlReader` by default.

It allows the semantic pipeline to process the current crawler JSONL format without requiring the caller to manually instantiate every document model.

### 14.4 Memory Considerations

The iterator-based pipeline reduces the number of chunks waiting for embedding.

However:

- `process_documents()` materializes the complete result list.
- `SemanticDocumentBuilder` materializes the raw chunks of an individual document.
- Tokenizer offset generation currently materializes its token list.

The implementation should therefore be described as supporting incremental processing, not as a fully streaming pipeline.

---

## 15. Data Schemas

Directory:

`schemas/`

The semantic module uses Pydantic models to define its internal data contracts.

### 15.1 RawCrawledDocument

Represents the raw document received from the crawler.

Main fields:

- `doc_id`
- `url`
- `title`
- `text`
- `metadata`

### 15.2 NormalizedDocument

Represents a normalized document.

Main fields:

- `page_id`
- `url`
- `title`
- `text`
- `language`
- `metadata`

### 15.3 SemanticChunk

Represents a semantic text chunk before embedding.

Main fields:

- `chunk_id`
- `page_id`
- `url`
- `title`
- `heading_path`
- `chunk_index`
- `total_chunks`
- `clean_text`
- `embedding_text`
- `token_count`
- `is_short_doc`
- `metadata`

The model validates chunk indexing and requires nonempty text fields.

### 15.4 EmbeddingMetadata

Describes the embedding configuration used to generate a vector.

Fields:

- `model_name`
- `revision`
- `dimension`
- `normalized`
- `config_version`

### 15.5 EncodedSemanticChunk

Represents a semantic chunk with its generated document embedding.

Fields:

- `chunk`
- `dense_vector`
- `embedding_metadata`

The model validates the vector against its metadata.

### 15.6 EncodedQuery

Represents an encoded search query.

Fields:

- `raw_query`
- `formatted_query`
- `dense_vector`
- `embedding_metadata`

### 15.7 Vector Validation

The embedding schemas validate:

- Vector dimension.
- Finite numeric values.
- Nonzero norm.
- Expected L2 normalization.

For normalized embeddings, the norm is checked with a tolerance.

These validations establish structural and numerical correctness. They do not measure semantic relevance or retrieval quality.

---

## 16. Installation and Dependencies

The semantic module is part of the backend Python project.

Its dependencies are defined in:

`backend/requirements.txt`

The main dependencies required by the semantic implementation include:

| Dependency | Purpose |
|---|---|
| `sentence-transformers` | Embedding model interface |
| `torch` | Tensor computation and GPU execution |
| `transformers` | Hugging Face tokenizer |
| `numpy` | Vector operations and validation |
| `pydantic` | Configuration and data validation |

Other backend dependencies may be required by the complete application.

### 16.1 Python Environment

The currently used virtual environment is:

backend/.venv/

The verified Python version is:

Python 3.13.2

From the project root, activate it using:

.\backend\.venv\Scripts\Activate.ps1

Then install the backend dependencies:

cd backend
pip install -r requirements.txt

### 16.2 PyTorch Installation

GPU execution requires a PyTorch installation compatible with the installed NVIDIA driver and CUDA runtime.

The currently verified environment uses:

PyTorch 2.15.0+cu132
CUDA 13.2

The CUDA-specific PyTorch installation should be selected using the official PyTorch installation instructions.

Do not assume that installing the generic PyTorch package automatically provides the desired CUDA-enabled build.

### 16.3 Dependency Reproducibility

The current `requirements.txt` contains a mixture of pinned and minimum-version dependencies.

In particular:

- `sentence-transformers` is not exactly pinned.
- `torch` is not exactly pinned.
- `numpy` is not exactly pinned.
- `transformers` is imported directly but is not explicitly listed.

For reproducible environments, these dependencies should eventually be declared and version-pinned consistently.

---

## 17. GPU and CPU Execution

The semantic module supports different execution devices through `EmbeddingConfig`.

Available values:

- `auto`
- `cuda`
- `cpu`

### GPU

GPU execution is recommended when sufficient VRAM is available.

The current development environment has been verified with:

GPU: NVIDIA GeForce GTX 1650
VRAM: 4 GB
PyTorch: 2.15.0+cu132

The current batch size is set to 1 to reduce GPU memory consumption.

### CPU

CPU execution is supported by the model factory.

To use CPU, configure:

device="cpu"

### Automatic Device Selection

To allow automatic selection:

device="auto"

The model factory selects CUDA when available and otherwise selects CPU.

**Important:** `run_semantic.py` currently specifies `device="cuda"` explicitly. It therefore requires CUDA availability.

---

## 18. Running the Semantic Pipeline

The manual execution entry point is:

`backend/run_semantic.py`

The script uses:

`backend/data/crawled_live.jsonl`

### 18.1 Input Preparation

Ensure that the input JSONL file exists:

backend/
├── data/
│   └── crawled_live.jsonl
└── run_semantic.py

Each JSONL line must contain a valid `RawCrawledDocument` record.

### 18.2 Launch

From the project root:

.\backend\.venv\Scripts\Activate.ps1
cd backend
python run_semantic.py

### 18.3 Expected Execution Steps

The script:

1. Initializes the tokenizer.
2. Initializes the semantic engine.
3. Checks that the JSONL input file exists.
4. Processes the documents.
5. Counts documents that produced chunks.
6. Counts generated chunks.
7. Displays information about the first encoded chunk.
8. Encodes a sample query.
9. Displays the query vector information.
10. Prints a completion message.

### 18.4 Expected Output Information

The script reports:

- Number of documents with chunks.
- Total chunk count.
- Embedding dimension.
- First chunk token count.
- First chunk embedding norm.
- Original test query.
- Formatted query.
- Query embedding dimension.
- Query embedding norm.

### 18.5 Verified Execution

A previous manual execution on the development machine completed successfully.

Recorded results:

| Metric | Result |
|---|---:|
| Documents with chunks | 6 |
| Generated chunks | 61 |
| Embedding dimension | 1024 |
| First chunk vector norm | Approximately 0.999129 |
| Query vector norm | Approximately 1.000953 |

The model was successfully loaded and executed on the NVIDIA GeForce GTX 1650.

This confirms that the document-processing and query-encoding pipeline can execute in the current development environment.

It does not establish retrieval relevance or search quality.

---

## 19. Output Data Contract

The semantic module produces structured encoded objects.

The primary output type is:

`EncodedSemanticChunk`

Its internal structure is:

EncodedSemanticChunk(
    chunk=SemanticChunk(...),
    dense_vector=[...],
    embedding_metadata=EmbeddingMetadata(...),
)

### 19.1 EncodedSemanticChunk

The object contains three main parts:

**Chunk**

Contains the original semantic chunk and its metadata.

**Dense Vector**

Contains the generated embedding as a list of floating-point values.

**Embedding Metadata**

Describes the model and configuration used for encoding.

### 19.2 EncodedQuery

The query encoder returns:

EncodedQuery(
    raw_query="How does semantic search work?",
    formatted_query="...",
    dense_vector=[...],
    embedding_metadata=EmbeddingMetadata(...),
)

The query vector has the same expected dimension as the document vectors.

### 19.3 Vector Properties

The current configuration uses:

- Dimension: 1024.
- Float32 output representation.
- L2-normalized embeddings.

The vectors are suitable for downstream similarity calculations, provided the same embedding space and compatible preprocessing are maintained.

---

## 20. Integration Contract for Hybrid Search

The semantic module provides the document and query representations required for semantic retrieval.

The main objects are:

- `EncodedSemanticChunk`
- `EncodedQuery`

### 20.1 Document Indexing

For every encoded document chunk, downstream indexing can access:

encoded_chunk.chunk.chunk_id
encoded_chunk.chunk.page_id
encoded_chunk.chunk.url
encoded_chunk.chunk.title
encoded_chunk.chunk.clean_text
encoded_chunk.chunk.embedding_text
encoded_chunk.dense_vector
encoded_chunk.embedding_metadata

These fields provide:

- Stable chunk identification.
- Original document identification.
- Source URL.
- Text content.
- Dense embedding.
- Embedding model metadata.

### 20.2 Query Processing

The search component can obtain a query vector through:

encoded_query = engine.encode_query(query)

The resulting vector is available through:

encoded_query.dense_vector

### 20.3 Compatibility Requirements

The indexing and retrieval components should preserve:

- Model name.
- Model revision.
- Embedding dimension.
- Normalization configuration.
- Configuration version.

Document and query embeddings must remain compatible.

### 20.4 Current Integration Status

The semantic module currently provides the encoding functionality.

Integration with the hybrid indexing and retrieval component is a downstream responsibility and should not be considered implemented solely because encoded vectors are available.

---

## 21. Integration Contract for Reranking

The semantic module provides structured chunk information and dense vectors that can be used by a reranking component.

The most relevant fields are:

- `chunk_id`
- `page_id`
- `url`
- `title`
- `clean_text`
- `embedding_text`
- `dense_vector`

The original text is available through:

encoded_chunk.chunk.clean_text

The contextualized embedding text is available through:

encoded_chunk.chunk.embedding_text

The dense vector is available through:

encoded_chunk.dense_vector

A downstream reranking component can use these fields according to its selected ranking architecture.

The current semantic module does not implement the reranking algorithm itself.

---

## 22. Current Capabilities

The following functionality is implemented in the current semantic module.

| Capability | Status |
|---|---|
| Raw document validation | Implemented |
| JSONL document reading | Implemented |
| Text normalization | Implemented |
| Tokenizer abstraction | Implemented |
| Hugging Face tokenizer integration | Implemented |
| Token-aware chunking | Implemented |
| Chunk overlap | Implemented |
| Preferred sentence and paragraph boundaries | Implemented |
| Semantic chunk construction | Implemented |
| Deterministic chunk IDs | Implemented |
| Context-enriched embedding text | Implemented |
| Embedding model factory | Implemented |
| CUDA and CPU device selection | Implemented |
| Document embedding generation | Implemented |
| Query embedding generation | Implemented |
| Embedding vector validation | Implemented |
| Iterator-based document processing | Implemented |
| JSONL-to-embedding pipeline | Implemented |
| Automatic language detection | Not implemented |
| Semantic boilerplate removal | Not implemented |
| Retrieval relevance evaluation | Not established |
| Hybrid search integration | Not established by the current semantic implementation |
| Reranking integration | Not established by the current semantic implementation |

---

## 23. Known Limitations

### 23.1 Language Detection

The normalizer currently sets the document language to `None`.

No language-detection component is implemented.

### 23.2 Content Extraction Quality

The semantic module depends on the text provided by the crawler.

If the crawler extracts irrelevant content, authorization messages, navigation text, or incomplete page content, these problems can affect the generated embeddings.

### 23.3 Heading Information

The document builder reads heading information from document metadata when available.

The current crawler JSONL records do not provide a heading hierarchy by default.

Consequently, heading context may be empty.

### 23.4 Chunk Size Enforcement

The active chunker uses preferred text boundaries and token-based fallback splitting.

The minimum chunk size is configured but is not enforced by the main iterator.

The exact maximum-size behavior should be verified when modifying the boundary-selection algorithm.

### 23.5 Maximum Chunks

The document builder limits the number of generated chunks per document.

The default maximum is 64.

Additional chunks are discarded, and the truncation status is recorded in metadata.

### 23.6 Streaming

The pipeline supports iterator-based processing, but some internal stages still materialize lists.

It should not be described as completely streaming.

### 23.7 Embedding Model Revision

The current configuration uses:

`revision="main"`

This is convenient for development but does not guarantee reproducibility if the remote model revision changes.

For production or reproducible experiments, an immutable model revision should be pinned.

### 23.8 Model Performance

Successful vector generation does not automatically guarantee high retrieval quality.

Retrieval quality depends on:

- Input document quality.
- Chunking strategy.
- Embedding model.
- Query instructions.
- Retrieval strategy.
- Downstream ranking.

The current manual pipeline execution confirms that embeddings can be generated, but does not establish semantic retrieval quality.

---

## 24. Important Implementation Notes

### Multiple Chunking Implementations

The repository contains two chunking implementations:

1. `semantic/chunker.py` — a separate `WebPageChunker` implementation.
2. `semantic/chunking/chunker.py` — the tokenizer-based `Chunker`.

The active `SemanticEngine` and `SemanticDocumentBuilder` use the second implementation.

The two implementations should not be treated as interchangeable.

### Multiple Embedding Implementations

The repository also contains two embedding approaches:

1. `semantic/embedder.py` — a standalone `Qwen3Embedder`.
2. `semantic/embedding_service.py` and `semantic/query_encoder.py` — the services used by the active engine.

The active pipeline uses the second approach.

The standalone implementations should be treated as separate or alternative code paths until their intended role is clarified.

### LiveJsonlReader Compatibility

`LiveJsonlReader` currently constructs fields that do not match the `RawCrawledDocument` schema shown in `schemas/documents.py`.

In particular, it supplies additional fields and does not provide the required `doc_id` in the expected form.

As currently implemented, this adapter should not be assumed to work with the current raw document schema without modification.

The standard `JsonlReader` is the confirmed input path used by `SemanticEngine.iter_process_jsonl()`.

---

## 25. Troubleshooting

### CUDA Is Not Available

If model initialization fails because CUDA is unavailable:

1. Verify the NVIDIA driver.
2. Verify that the installed PyTorch build supports CUDA.
3. Check CUDA availability:

import torch

print(torch.cuda.is_available())
print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU")

If CUDA is unavailable, configure the model to use CPU or enable automatic device selection.

### JSONL File Not Found

Check that the file exists at:

backend/data/crawled_live.jsonl

The launch script constructs the path relative to its own location.

### Invalid JSONL Record

Check that every nonempty line contains:

- `doc_id`
- `url`
- `title`
- `text`
- `metadata`

Ensure the URL uses HTTP or HTTPS and that the text is not empty.

### Embedding Dimension Mismatch

Verify that:

- The configured dimension matches the model output dimension.
- The same model configuration is used for documents and queries.
- The expected model revision is loaded.

### GPU Memory Issues

The current launch configuration uses batch size 1.

If memory problems occur, check the model sequence length and the size of the pending embedding batches.

---

## 26. Future Improvements

Potential improvements include:

1. Explicitly declaring all semantic dependencies in `requirements.txt`.
2. Pinning an immutable embedding model revision.
3. Adding language detection.
4. Improving boilerplate and navigation-content removal.
5. Improving heading extraction and heading-aware chunking.
6. Enforcing or merging small chunks.
7. Verifying strict maximum chunk-size behavior.
8. Improving tokenizer streaming.
9. Adding configurable chunk truncation strategies.
10. Making the live JSONL adapter compatible with the current document schema.
11. Adding embedding model benchmarks.
12. Evaluating retrieval quality on representative queries.
13. Integrating encoded chunks with the hybrid indexing component.
14. Defining the final interface between semantic encoding and reranking.

These items are potential development directions, not claims about existing functionality.

---

## 27. Summary

The Semantic Representation Module provides the foundation for semantic document and query representation in Human-first Search.

Its main responsibility is to transform raw crawled documents into structured semantic chunks and dense vectors while ensuring that query and document representations remain compatible.

The primary interface is `SemanticEngine`.

The main output objects are:

- `EncodedSemanticChunk`
- `EncodedQuery`

These objects provide the data required by downstream search components.

The module currently supports document normalization, token-aware chunking, embedding generation, query encoding, configuration validation, and iterator-based processing.

Its role is to provide reliable semantic representations. Retrieval, hybrid ranking, and reranking remain separate responsibilities of the wider search system.