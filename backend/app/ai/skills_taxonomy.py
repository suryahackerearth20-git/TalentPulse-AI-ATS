"""Categorized technical skill taxonomy and synonym normalization."""

SKILL_TAXONOMY: dict[str, list[str]] = {
    "language": [
        "Python", "JavaScript", "TypeScript", "Java", "C++", "C#", "C", "Go", "Golang",
        "Rust", "Ruby", "PHP", "Swift", "Kotlin", "Scala", "R", "SQL", "Bash", "Shell",
        "HTML", "CSS", "MATLAB", "Dart", "Perl", "Elixir",
    ],
    "framework": [
        "React", "Next.js", "Vue.js", "Angular", "Svelte", "Tailwind CSS", "Bootstrap",
        "Node.js", "Express.js", "FastAPI", "Django", "Flask", "Spring Boot", "ASP.NET",
        "Laravel", "Ruby on Rails", "GraphQL", "gRPC", "REST API", "SQLAlchemy", "Prisma",
        "Alembic", "Redux", "Framer Motion", "Flutter", "React Native", "Electron",
    ],
    "ai_ml": [
        "Machine Learning", "Deep Learning", "Natural Language Processing", "NLP",
        "Computer Vision", "Large Language Models", "LLM", "Generative AI", "RAG",
        "PyTorch", "TensorFlow", "Keras", "Scikit-learn", "Hugging Face", "Transformers",
        "Sentence Transformers", "spaCy", "NLTK", "OpenAI", "LangChain", "LlamaIndex",
        "XGBoost", "LightGBM", "CatBoost", "MLflow", "Weights & Biases", "ONNX",
        "Feature Engineering", "Recommendation Systems", "Prompt Engineering", "Embeddings",
        "Vector Database", "FAISS", "Pinecone", "ChromaDB", "Weaviate", "Qdrant",
    ],
    "data": [
        "PostgreSQL", "MySQL", "SQLite", "MongoDB", "Redis", "Elasticsearch", "Cassandra",
        "DynamoDB", "Snowflake", "BigQuery", "Redshift", "Oracle", "MS SQL Server",
        "Pandas", "NumPy", "SciPy", "Matplotlib", "Seaborn", "Plotly", "Apache Spark",
        "PySpark", "Apache Kafka", "Airflow", "dbt", "ETL", "Data Warehousing", "Tableau",
        "Power BI", "Looker",
    ],
    "cloud_devops": [
        "AWS", "Azure", "Google Cloud", "GCP", "Docker", "Kubernetes", "Terraform",
        "Ansible", "Jenkins", "GitHub Actions", "GitLab CI", "CI/CD", "Linux", "Nginx",
        "Apache", "Prometheus", "Grafana", "Datadog", "ELK Stack", "Helm", "Serverless",
        "AWS Lambda", "EC2", "S3", "RDS", "ECS", "EKS", "Cloud Run", "Vercel", "Celery",
        "RabbitMQ", "Git", "Microservices",
    ],
    "testing_security": [
        "Pytest", "Jest", "Cypress", "Playwright", "Selenium", "Unit Testing",
        "Integration Testing", "TDD", "OAuth", "JWT", "RBAC", "OWASP", "SSL/TLS",
        "Cybersecurity", "Penetration Testing", "SOC 2", "GDPR", "Swagger", "OpenAPI",
    ],
    "soft": [
        "Leadership", "Communication", "Collaboration", "Mentoring", "Agile", "Scrum",
        "Project Management", "Stakeholder Management", "Problem Solving",
        "System Design", "Product Thinking", "Cross-functional",
    ],
}

SYNONYMS: dict[str, str] = {
    "js": "JavaScript",
    "ts": "TypeScript",
    "py": "Python",
    "golang": "Go",
    "reactjs": "React",
    "react.js": "React",
    "nextjs": "Next.js",
    "vuejs": "Vue.js",
    "vue": "Vue.js",
    "nodejs": "Node.js",
    "node": "Node.js",
    "express": "Express.js",
    "tailwind": "Tailwind CSS",
    "tailwindcss": "Tailwind CSS",
    "postgres": "PostgreSQL",
    "postgresql": "PostgreSQL",
    "mongo": "MongoDB",
    "k8s": "Kubernetes",
    "sklearn": "Scikit-learn",
    "scikit learn": "Scikit-learn",
    "tf": "TensorFlow",
    "pytorch": "PyTorch",
    "huggingface": "Hugging Face",
    "sentence-transformers": "Sentence Transformers",
    "sentencetransformers": "Sentence Transformers",
    "spacy": "spaCy",
    "fastapi": "FastAPI",
    "restful": "REST API",
    "rest apis": "REST API",
    "rest": "REST API",
    "gcp": "Google Cloud",
    "amazon web services": "AWS",
    "microsoft azure": "Azure",
    "cicd": "CI/CD",
    "ci / cd": "CI/CD",
    "natural language processing": "NLP",
    "large language models": "LLM",
    "llms": "LLM",
    "gen ai": "Generative AI",
    "genai": "Generative AI",
    "ml": "Machine Learning",
    "dl": "Deep Learning",
    "cv": "Computer Vision",
    "spark": "Apache Spark",
    "kafka": "Apache Kafka",
    "fitz": "PyMuPDF",
}

CANONICAL_LOOKUP: dict[str, tuple[str, str]] = {}
for _cat, _skills in SKILL_TAXONOMY.items():
    for _skill in _skills:
        CANONICAL_LOOKUP[_skill.lower()] = (_skill, _cat)


def normalize_skill(raw: str) -> tuple[str, str]:
    key = raw.strip().lower()
    if key in SYNONYMS:
        canonical = SYNONYMS[key]
        return canonical, CANONICAL_LOOKUP.get(canonical.lower(), (canonical, "technical"))[1]
    if key in CANONICAL_LOOKUP:
        return CANONICAL_LOOKUP[key]
    return raw.strip(), "technical"
