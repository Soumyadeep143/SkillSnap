"""A small, explicit skill lexicon.

Matching is dictionary based, on purpose: every hit can be pointed at the exact
characters that produced it. There is no semantic model in this path, so a
skill is either present in the text or it is not.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache

# canonical -> (category, aliases)
SKILLS: dict[str, tuple[str, tuple[str, ...]]] = {
    # Languages
    "Python": ("Language", ("python",)),
    "JavaScript": ("Language", ("javascript",)),
    "TypeScript": ("Language", ("typescript",)),
    "Java": ("Language", ("java",)),
    "C++": ("Language", ("c++", "cpp")),
    "C#": ("Language", ("c#", "csharp", ".net", "dotnet")),
    "Go": ("Language", ("golang",)),
    "Rust": ("Language", ("rust",)),
    "Ruby": ("Language", ("ruby",)),
    "PHP": ("Language", ("php",)),
    "Kotlin": ("Language", ("kotlin",)),
    "Swift": ("Language", ("swift",)),
    "Scala": ("Language", ("scala",)),
    "SQL": ("Language", ("sql",)),
    "R": ("Language", ("r programming", "r language")),
    "Bash": ("Language", ("bash", "shell scripting", "shell script")),
    # ML / data
    "PyTorch": ("Machine learning", ("pytorch", "torch")),
    "TensorFlow": ("Machine learning", ("tensorflow",)),
    "scikit-learn": ("Machine learning", ("scikit-learn", "scikit learn", "sklearn")),
    "XGBoost": ("Machine learning", ("xgboost",)),
    "LightGBM": ("Machine learning", ("lightgbm",)),
    "Hugging Face": ("Machine learning", ("hugging face", "huggingface", "transformers")),
    "LangChain": ("Machine learning", ("langchain",)),
    "LangGraph": ("Machine learning", ("langgraph",)),
    "RAG": ("Machine learning", ("rag", "retrieval augmented generation", "retrieval-augmented generation")),
    "Embeddings": ("Machine learning", ("embeddings", "vector embeddings", "sentence transformers")),
    "Vector database": ("Machine learning", ("vector database", "vector store", "pinecone", "weaviate", "faiss", "pgvector", "qdrant")),
    "Prompt engineering": ("Machine learning", ("prompt engineering", "prompt design")),
    "Fine-tuning": ("Machine learning", ("fine-tuning", "fine tuning", "finetuning", "fine-tuned", "finetuned", "fine tune")),
    "Computer vision": ("Machine learning", ("computer vision", "opencv")),
    "NLP": ("Machine learning", ("nlp", "natural language processing")),
    "Model evaluation": ("Machine learning", ("model evaluation", "model metrics", "eval harness", "backtesting")),
    "Pandas": ("Data", ("pandas",)),
    "NumPy": ("Data", ("numpy",)),
    "Polars": ("Data", ("polars",)),
    "Spark": ("Data", ("spark", "pyspark", "apache spark")),
    "Airflow": ("Data", ("airflow", "apache airflow")),
    "dbt": ("Data", ("dbt",)),
    "Kafka": ("Data", ("kafka",)),
    "ETL": ("Data", ("etl", "elt", "data pipeline", "data pipelines")),
    "Data visualisation": ("Data", ("data visualization", "data visualisation", "matplotlib", "plotly", "d3")),
    "Statistics": ("Data", ("statistics", "statistical analysis", "hypothesis testing", "a/b testing", "ab testing")),
    # Web / backend
    "React": ("Web", ("react", "react.js", "reactjs")),
    "Next.js": ("Web", ("next.js", "nextjs")),
    "Vue": ("Web", ("vue", "vue.js", "vuejs")),
    "Angular": ("Web", ("angular",)),
    "Node.js": ("Web", ("node.js", "nodejs")),
    "Flask": ("Web", ("flask",)),
    "Django": ("Web", ("django",)),
    "FastAPI": ("Web", ("fastapi",)),
    "Express": ("Web", ("express.js", "expressjs")),
    "REST API": ("Web", ("rest api", "restful", "rest apis")),
    "GraphQL": ("Web", ("graphql",)),
    "gRPC": ("Web", ("grpc",)),
    "HTML": ("Web", ("html", "html5")),
    "CSS": ("Web", ("css", "css3", "tailwind", "sass", "scss")),
    "WebSockets": ("Web", ("websocket", "websockets")),
    # Data stores
    "PostgreSQL": ("Data store", ("postgresql", "postgres")),
    "MySQL": ("Data store", ("mysql",)),
    "SQLite": ("Data store", ("sqlite",)),
    "MongoDB": ("Data store", ("mongodb", "mongo")),
    "Redis": ("Data store", ("redis",)),
    "Elasticsearch": ("Data store", ("elasticsearch",)),
    "DynamoDB": ("Data store", ("dynamodb",)),
    # Cloud / infra
    "AWS": ("Cloud", ("aws", "amazon web services")),
    "GCP": ("Cloud", ("gcp", "google cloud")),
    "Azure": ("Cloud", ("azure",)),
    "Docker": ("DevOps", ("docker", "dockerfile")),
    "Kubernetes": ("DevOps", ("kubernetes", "k8s")),
    "Terraform": ("DevOps", ("terraform",)),
    "CI/CD": ("DevOps", ("ci/cd", "cicd", "continuous integration", "continuous delivery", "github actions", "gitlab ci", "jenkins")),
    "Linux": ("DevOps", ("linux", "ubuntu", "debian")),
    "Nginx": ("DevOps", ("nginx",)),
    "Observability": ("DevOps", ("observability", "monitoring", "prometheus", "grafana", "opentelemetry", "datadog")),
    "Serverless": ("Cloud", ("serverless", "lambda functions", "aws lambda", "cloud functions", "vercel functions")),
    "Vercel": ("Cloud", ("vercel",)),
    "Render": ("Cloud", ("render.com",)),
    # Product / practice
    "Git": ("Practice", ("git", "github", "gitlab", "version control")),
    "Testing": ("Practice", ("unit testing", "pytest", "jest", "test coverage", "integration tests", "automated tests")),
    "Agile": ("Practice", ("agile", "scrum", "kanban", "sprint planning")),
    "Code review": ("Practice", ("code review", "code reviews", "pull request review")),
    "System design": ("Practice", ("system design", "architecture design", "distributed systems")),
    "Performance optimisation": ("Practice", ("performance optimization", "performance optimisation", "latency reduction", "profiling")),
    "Documentation": ("Practice", ("technical documentation", "documentation", "runbooks")),
    "Security": ("Practice", ("security", "owasp", "authentication", "authorization", "oauth")),
    # Soft skills, matched only as explicit phrases
    "Stakeholder communication": ("Soft skill", ("stakeholder communication", "stakeholder management", "presented to stakeholders")),
    "Cross-functional collaboration": ("Soft skill", ("cross-functional", "cross functional", "worked with product", "partnered with design")),
    "Mentoring": ("Soft skill", ("mentoring", "mentored", "onboarded engineers")),
    "Ownership": ("Soft skill", ("end-to-end ownership", "owned the", "took ownership")),
}

# A named SQL database is evidence for SQL itself.
IMPLIES: dict[str, tuple[str, ...]] = {
    "PostgreSQL": ("SQL",),
    "MySQL": ("SQL",),
    "SQLite": ("SQL",),
}

BOUNDARY_CHARS = set("abcdefghijklmnopqrstuvwxyz0123456789_")


@dataclass(frozen=True)
class Hit:
    skill: str
    category: str
    matched_text: str
    start: int
    end: int


def _compile(alias: str) -> re.Pattern[str]:
    escaped = re.escape(alias).replace(r"\ ", r"\s+")
    # Allow a trailing plural on word-like aliases ("vector database" -> "vector databases").
    if len(alias) >= 4 and alias[-1].isalpha():
        escaped = f"{escaped}s?"
    # Lookarounds instead of \b so aliases ending in symbols (c++, c#, .net) work.
    return re.compile(rf"(?<![A-Za-z0-9_+#]){escaped}(?![A-Za-z0-9_+#])", re.IGNORECASE)


@lru_cache(maxsize=None)
def _patterns() -> tuple[tuple[str, str, re.Pattern[str]], ...]:
    compiled: list[tuple[str, str, re.Pattern[str]]] = []
    for canonical, (category, aliases) in SKILLS.items():
        for alias in aliases:
            compiled.append((canonical, category, _compile(alias)))
    return tuple(compiled)


def find_hits(text: str) -> list[Hit]:
    """Every lexicon hit in `text`, de-duplicated per (skill, span)."""
    hits: dict[tuple[str, int, int], Hit] = {}
    for canonical, category, pattern in _patterns():
        for match in pattern.finditer(text):
            key = (canonical, match.start(), match.end())
            if key in hits:
                continue
            hits[key] = Hit(canonical, category, match.group(0), match.start(), match.end())
    return sorted(hits.values(), key=lambda hit: (hit.start, hit.end))


def categories() -> dict[str, int]:
    counts: dict[str, int] = {}
    for category, _ in SKILLS.values():
        counts[category] = counts.get(category, 0) + 1
    return dict(sorted(counts.items()))


def summary() -> dict[str, object]:
    return {
        "skills": len(SKILLS),
        "aliases": sum(len(aliases) for _, aliases in SKILLS.values()),
        "categories": categories(),
        "implies": {skill: list(targets) for skill, targets in IMPLIES.items()},
        "note": (
            "Dictionary matching only. Every hit points at the characters that produced it. "
            "A named SQL database also counts as evidence for SQL."
        ),
    }
