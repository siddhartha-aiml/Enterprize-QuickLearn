import hashlib
import logging
import re

import numpy as np

from app.config import settings
from app.llm_client import get_effective_llm_config, resolve_embedding_backend

logger = logging.getLogger(__name__)

EMBEDDING_DIM = 768

# Domain concept clusters give deterministic local fallback embeddings meaningful semantic geometry
CONCEPT_CLUSTERS: dict[str, list[str]] = {
    "llm_inference": ["inference", "decoding", "speculative", "kv-cache", "vllm", "pagedattention", "latency", "gpu", "throughput", "quantization", "flashattention", "tensor"],
    "ai_agents": ["agent", "tool", "orchestration", "workflow", "guardrails", "structured", "prompt", "rag", "retrieval", "hybrid", "eval", "evaluation", "hallucination"],
    "data_lakehouse": ["iceberg", "lakehouse", "compaction", "parquet", "delta", "warehouse", "etl", "elt", "dbt", "spark", "warehouse", "cdc", "schema"],
    "streaming": ["kafka", "tiered", "streaming", "event", "broker", "throughput", "partition", "backpressure", "flink", "queue"],
    "ml_features": ["feature", "point-in-time", "training", "serving", "skew", "fine-tuning", "lora", "distillation", "calibration", "embedding", "vector"],
    "distributed_systems": ["consistent", "hashing", "rate", "limiting", "sharding", "postgres", "partitioning", "failover", "consensus", "cache", "zero-downtime", "availability"],
    "devops_mlops_aiops": ["devops", "mlops", "aiops", "llmops", "kubernetes", "k8s", "gitops", "argo", "canary", "rollback", "terraform", "opentelemetry", "prometheus", "observability", "mttr", "incident", "alert", "karpenter", "autoscaling", "shadow", "ci-cd"],
    "cloud_aws_azure_gcp": ["aws", "azure", "gcp", "google-cloud", "bedrock", "sagemaker", "eks", "aks", "gke", "vertex", "bigquery", "fabric", "foundry", "iam", "oidc", "workload-identity", "privatelink", "egress", "finops", "multi-cloud", "spot", "ptu"],
    "leadership_roi": ["roi", "cost", "budget", "adoption", "governance", "roadmap", "build-vs-buy", "team", "org", "risk", "sla", "unit-economics", "margin"],
}


def _normalize(vec: np.ndarray) -> np.ndarray:
    norm = float(np.linalg.norm(vec))
    if norm <= 1e-12:
        out = np.zeros(EMBEDDING_DIM, dtype=np.float32)
        out[0] = 1.0
        return out
    return (vec / norm).astype(np.float32)


def _deterministic_local_embedding(text: str) -> np.ndarray:
    vec = np.zeros(EMBEDDING_DIM, dtype=np.float32)
    tokens = re.findall(r"[a-z0-9\-]+", text.lower())
    token_set = set(tokens)

    # 1. Concept cluster subspace (first 128 dims) so semantically related posts cluster closely
    for cluster_idx, keywords in enumerate(CONCEPT_CLUSTERS.values()):
        hits = sum(1 for kw in keywords if kw in token_set or any(kw in t for t in token_set))
        if hits > 0:
            rng = np.random.default_rng(1000 + cluster_idx)
            cluster_dir = rng.standard_normal(128).astype(np.float32)
            vec[:128] += (1.5 * min(hits, 5)) * cluster_dir

    # 2. Signed feature hashing over unigrams + bigrams (remaining 640 dims)
    features = list(tokens) + [f"{tokens[i]}_{tokens[i+1]}" for i in range(len(tokens) - 1)]
    for feat in features:
        digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
        val = int.from_bytes(digest, "little")
        bucket = 128 + (val % (EMBEDDING_DIM - 128))
        sign = 1.0 if (val >> 63) == 0 else -1.0
        vec[bucket] += sign

    return _normalize(vec)


def generate_embedding(text: str) -> np.ndarray:
    """
    Generates a 768-dim embedding via OpenAI or Gemini when configured,
    or falls back cleanly to the built-in local 768-dim semantic embedder
    (used automatically with Claude since Anthropic has no native embeddings API).
    """
    eff = get_effective_llm_config()
    backend = resolve_embedding_backend(eff)

    if backend == "openai" and eff["api_keys"].get("openai"):
        try:
            from openai import OpenAI

            client = OpenAI(api_key=eff["api_keys"]["openai"])
            result = client.embeddings.create(
                model=settings.openai_embedding_model,
                input=text[:8000],
                dimensions=EMBEDDING_DIM,
            )
            values = result.data[0].embedding
            return _normalize(np.asarray(values, dtype=np.float32))
        except Exception as exc:
            logger.warning("OpenAI embedding failed (%s); falling back to local semantic embedder.", exc)

    if backend == "gemini" and eff["api_keys"].get("gemini"):
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=eff["api_keys"]["gemini"])
            result = client.models.embed_content(
                model=settings.gemini_embedding_model,
                contents=text,
                config=types.EmbedContentConfig(output_dimensionality=EMBEDDING_DIM),
            )
            values = result.embeddings[0].values
            return _normalize(np.asarray(values, dtype=np.float32))
        except Exception as exc:
            logger.warning("Gemini embedding failed (%s); falling back to local semantic embedder.", exc)

    return _deterministic_local_embedding(text)
