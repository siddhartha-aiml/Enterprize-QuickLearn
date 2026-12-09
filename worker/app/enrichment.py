from typing import Any

# Hand-crafted domain-specific enrichment (Toolkit, AWS/Azure/GCP Translator, 30s Pulse Check, Playbooks)
# keyed by source_url so every seed deck delivers genuinely practical, work-ready value.
SOURCE_ENRICHMENTS: dict[str, dict[str, Any]] = {
    "https://arxiv.org/abs/2211.17192": {
        "playbooks": ["staff-system-design", "cut-cloud-ai-spend"],
        "cloud_map": {
            "aws": {
                "service": "Amazon SageMaker + vLLM / TensorRT-LLM on p5/g6e",
                "notes": "Enable speculative decoding in vLLM container on EKS/SageMaker or use Bedrock Latency-Optimized endpoints.",
            },
            "azure": {
                "service": "Azure ML Managed Online Endpoints / AKS GPU Pool",
                "notes": "Deploy vLLM with `--speculative-model` on NC_A100_v4 / ND_H100_v5 nodes behind Azure API Management.",
            },
            "gcp": {
                "service": "Vertex AI Prediction / GKE Autopilot + vLLM",
                "notes": "Pair draft/target weights on Cloud Storage FUSE with vLLM speculative decoding on GKE A3/G2 GPU nodes.",
            },
        },
        "pulse_check": {
            "scenario": "You enabled speculative decoding (K=5) on your 70B LLM serving cluster. Latency dropped 2.1x at low traffic, but at peak batch_size=64 latency got WORSE. Why?",
            "options": [
                "Rejection sampling degraded model accuracy under load",
                "At high batch sizes the GPU became compute-bound rather than memory-bandwidth bound, so draft verification overhead exceeded savings",
                "KV cache eviction disabled parallel verification",
                "Speculative decoding only works for greedy temperature=0 sampling",
            ],
            "correct_index": 1,
            "explanation": "Speculative decoding accelerates decoding only while GPUs are memory-bandwidth bound. At large batch sizes, arithmetic intensity rises into the compute-bound regime, so dynamically shrinking K or disabling speculation at high concurrency preserves throughput.",
        },
        "starter_snippet": {
            "language": "bash",
            "title": "vLLM Speculative Decoding Server Launch",
            "code": "vllm serve meta-llama/Llama-3.1-70B-Instruct \\\n  --speculative-model meta-llama/Llama-3.2-1B-Instruct \\\n  --num-speculative-tokens 5 \\\n  --speculative-disable-by-batch-size 32",
        },
        "checklist": [
            "Verify draft and target models share the exact same tokenizer vocabulary",
            "Benchmark token acceptance rate across real prompts (aim for >= 70%)",
            "Configure batch-size cutoff so speculation disables when compute-bound",
            "Track p50/p95 time-per-output-token (TPOT) before and after rollout",
        ],
        "review_questions": [
            "Which of our LLM endpoints have predictable output structures (JSON, SQL, code) that maximize draft acceptance?",
            "What is our current GPU compute utilization during peak decoding hours?",
            "How does speculative decoding compare against INT8/FP8 quantization on our target GPU SKU?",
        ],
    },
    "https://www.databricks.com/blog/lakehouse-compaction-best-practices": {
        "playbooks": ["cut-cloud-ai-spend"],
        "cloud_map": {
            "aws": {
                "service": "AWS Glue Table Optimizer / Amazon EMR + S3 Iceberg",
                "notes": "Enable automated Glue Iceberg compaction + snapshot retention directly on S3 tables.",
            },
            "azure": {
                "service": "Microsoft Fabric / Azure Databricks Liquid Clustering + ADLS Gen2",
                "notes": "Use Delta Liquid Clustering + `OPTIMIZE` / `VACUUM` jobs on Unity Catalog managed tables.",
            },
            "gcp": {
                "service": "BigQuery BigLake Iceberg / Dataproc Serverless + GCS",
                "notes": "BigLake Managed Tables automate Iceberg compaction and clustering over Cloud Storage.",
            },
        },
        "pulse_check": {
            "scenario": "A streaming Kafka-to-Iceberg table grew only 15% in total GB this month, yet BI dashboard queries got 4x slower and object-store GET bills tripled. What is the likeliest root cause?",
            "options": [
                "Columnar Parquet compression stopped working",
                "Thousands of tiny 1–5 MB files accumulated without scheduled compaction and manifest rewrites",
                "Users stopped filtering on partition columns",
                "The catalog needs a larger primary key index",
            ],
            "correct_index": 1,
            "explanation": "High-frequency micro-batch ingestion creates severe small-file fragmentation. Query engines spend most of their time reading manifests and opening tiny files until bin-packing compaction merges them into 256–512 MB files.",
        },
        "starter_snippet": {
            "language": "sql",
            "title": "Iceberg Compaction & Snapshot Expiration",
            "code": "CALL catalog.system.rewrite_data_files(\n  table => 'prod.clickstream',\n  strategy => 'sort',\n  sort_order => 'tenant_id, event_ts',\n  options => map('target-file-size-bytes', '536870912')\n);\nCALL catalog.system.expire_snapshots('prod.clickstream', TIMESTAMP '2026-11-01 00:00:00');",
        },
        "checklist": [
            "Alert when average Parquet file size on hot partitions drops below 64 MB",
            "Schedule async bin-pack/sort compaction every 2–6 hours off the critical ingest path",
            "Configure 7–30 day snapshot expiration + weekly orphan file cleanup",
            "Verify min/max file pruning ratio in query execution profiles",
        ],
        "review_questions": [
            "Which top 10 tables account for 80% of our monthly warehouse scan spend?",
            "Are compaction and snapshot expiration enforced as defaults for every new streaming sink?",
            "What clustering keys match 90% of downstream BI and ML filter predicates?",
        ],
    },
    "https://www.anthropic.com/engineering/contextual-retrieval": {
        "playbooks": ["production-rag-kit"],
        "cloud_map": {
            "aws": {
                "service": "Amazon OpenSearch Hybrid Search + Bedrock Knowledge Bases",
                "notes": "Combine OpenSearch k-NN + BM25 RRF pipeline with Bedrock Rerank API.",
            },
            "azure": {
                "service": "Azure AI Search (Hybrid + Semantic Ranker)",
                "notes": "Native vector + BM25 hybrid retrieval with built-in L2 semantic cross-encoder reranking.",
            },
            "gcp": {
                "service": "Vertex AI Search / AlloyDB pgvector + Discovery Engine Reranker",
                "notes": "Pair AlloyDB/Postgres hybrid full-text + pgvector search with Vertex Ranking API.",
            },
        },
        "pulse_check": {
            "scenario": "Users report your enterprise RAG copilot hallucinates whenever they ask about specific error codes (e.g., `ERR_4921_QUOTA`) or SKU numbers, even though those docs are indexed. What fixes this fastest?",
            "options": [
                "Increase LLM temperature to 0.7 for broader recall",
                "Add BM25 lexical search merged with dense vectors via Reciprocal Rank Fusion + reranking",
                "Double the embedding dimension from 768 to 3072",
                "Switch to a larger flagship LLM without changing retrieval",
            ],
            "correct_index": 1,
            "explanation": "Dense embeddings capture semantic meaning well but often miss exact alphanumeric identifiers like SKUs and error codes. Merging BM25 keyword search + dense vectors via RRF and reranking top candidates solves exact-match retrieval failures immediately.",
        },
        "starter_snippet": {
            "language": "python",
            "title": "Reciprocal Rank Fusion (BM25 + Vector) + Rerank",
            "code": "def rrf_merge(vec_ids: list[str], bm25_ids: list[str], k: int = 60) -> list[str]:\n    scores: dict[str, float] = {}\n    for rank, doc_id in enumerate(vec_ids, 1):\n        scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)\n    for rank, doc_id in enumerate(bm25_ids, 1):\n        scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)\n    return sorted(scores, key=scores.get, reverse=True)[:40]",
        },
        "checklist": [
            "Build a 150–200 question SME golden evaluation set with ground-truth chunk IDs",
            "Track Recall@10 separately from final LLM answer faithfulness",
            "Prepend concise document-level context headers to chunks before embedding",
            "Apply cross-encoder reranking over top-40 hybrid candidates and pass top-6/8 to the LLM",
        ],
        "review_questions": [
            "What percentage of our copilot errors come from missing chunks vs LLM generation mistakes?",
            "How quickly do document permission (ACL) changes propagate to our retrieval index?",
            "Are we caching document context prefixes during chunk enrichment to cut indexing cost?",
        ],
    },
    "https://www.uber.com/blog/michelangelo-machine-learning-platform/": {
        "playbooks": ["production-rag-kit"],
        "cloud_map": {
            "aws": {
                "service": "Amazon SageMaker Feature Store + DynamoDB / S3 Iceberg",
                "notes": "Unified offline S3 Parquet store + low-latency online store with event-time travel.",
            },
            "azure": {
                "service": "Azure Machine Learning Managed Feature Store / Databricks Feature Eng",
                "notes": "Materialize Spark feature views to Redis / Cosmos DB for online inference parity.",
            },
            "gcp": {
                "service": "Vertex AI Feature Store + BigQuery Online Serving",
                "notes": "Serve BigQuery-backed feature views with sub-10ms Bigtable/Optimized online sync.",
            },
        },
        "pulse_check": {
            "scenario": "Your fraud detection model scored 0.96 AUC in offline validation but dropped to 0.71 AUC on Day 1 in production. What should you inspect FIRST?",
            "options": [
                "Re-tune XGBoost learning rate and max_depth",
                "Check for point-in-time label leakage in training joins and compare offline vs online logged feature distributions",
                "Collect 10x more historical training rows",
                "Switch from gradient boosted trees to a neural network",
            ],
            "correct_index": 1,
            "explanation": "A sharp offline-to-online AUC cliff almost always indicates temporal data leakage (joining future feature state onto historical labels) or training-serving transform skew.",
        },
        "starter_snippet": {
            "language": "sql",
            "title": "Point-in-Time Correct Feature Join (ASOF)",
            "code": "SELECT l.user_id, l.label_ts, l.is_fraud, f.tx_count_24h, f.avg_amount_7d\nFROM training_labels l\nASOF JOIN user_feature_history f\n  ON l.user_id = f.user_id\n AND f.event_ts <= l.label_ts;",
        },
        "checklist": [
            "Enforce immutable event_timestamp on every feature table used for training",
            "Log exact online inference feature vectors to the lakehouse on a 1–5% sample",
            "Run automated daily PSI (Population Stability Index) drift checks on top 10 features",
            "Version feature transformation logic in Git alongside model training code",
        ],
        "review_questions": [
            "How many weeks does it currently take to move a model from notebook validation to live serving?",
            "Do multiple squads maintain conflicting definitions of core customer or spend metrics?",
            "At our current model count, do we need a full feature store or versioned SQL + Redis?",
        ],
    },
    "https://blog.cloudflare.com/counting-things-a-lot-of-different-things/": {
        "playbooks": ["staff-system-design"],
        "cloud_map": {
            "aws": {
                "service": "AWS WAF + API Gateway + ElastiCache Valkey/Redis",
                "notes": "Use CloudFront/WAF for L1 edge throttling and Valkey Lua scripts for per-tenant quotas.",
            },
            "azure": {
                "service": "Azure Front Door + API Management + Azure Managed Redis",
                "notes": "APIM `rate-limit-by-key` backed by external Redis for multi-region quota enforcement.",
            },
            "gcp": {
                "service": "Cloud Armor + Apigee / Envoy + Memorystore for Valkey",
                "notes": "Combine Cloud Armor edge rate limits with Envoy global ratelimit service on Memorystore.",
            },
        },
        "pulse_check": {
            "scenario": "With a 100 req/min fixed-window rate limiter, a client sends 100 requests at 12:00:59 and 100 requests at 12:01:01 — hitting 200 requests in 2 seconds and overloading Postgres. Which fix uses O(1) memory per key?",
            "options": [
                "Sliding Window Log storing every request timestamp in a Redis sorted set",
                "Sliding Window Counter weighting the previous minute's count by remaining overlap fraction",
                "Raising the fixed window limit to 200 req/min",
                "Adding a client-side 100ms sleep header",
            ],
            "correct_index": 1,
            "explanation": "Sliding Window Counter stores just 2 integer counters (current + previous window) and interpolates smoothly, eliminating the 2x boundary spike at O(1) memory per tenant.",
        },
        "starter_snippet": {
            "language": "python",
            "title": "Sliding Window Counter Estimation",
            "code": "def allow_request(prev_cnt: int, curr_cnt: int, elapsed_ms: int, window_ms: int, limit: int) -> bool:\n    weight = max(0.0, (window_ms - elapsed_ms) / window_ms)\n    estimated = prev_cnt * weight + curr_cnt + 1\n    return estimated <= limit",
        },
        "checklist": [
            "Execute counter increment + TTL expiration atomically inside a Redis Lua script",
            "Define explicit fail-open (UX reads) vs fail-closed (auth/billing/LLM spend) behavior",
            "Emit `Retry-After` and `X-RateLimit-Remaining` headers on every throttled response",
            "Add lightweight in-memory L1 token buckets on edge gateways to absorb DDoS floods",
        ],
        "review_questions": [
            "Can a single noisy free-tier tenant saturate shared Redis keys or downstream DB pools?",
            "Do expensive AI/LLM endpoints enforce token-budget rate limits separately from CRUD APIs?",
            "Have we tested what happens when the central Redis rate-limiter cluster fails over?",
        ],
    },
    "https://arxiv.org/abs/2407.08608": {
        "playbooks": ["staff-system-design"],
        "cloud_map": {
            "aws": {
                "service": "EC2 P5 (H100) / P5en + AWS ParallelCluster or EKS",
                "notes": "Use PyTorch 2.5+ / vLLM with FA3 Hopper kernels and EFA networking for long-context training/serving.",
            },
            "azure": {
                "service": "Azure ND H100 v5 VMs + InfiniBand + AKS",
                "notes": "Enable FP8 FlashAttention-3 kernels in TensorRT-LLM / SGLang on Hopper instances.",
            },
            "gcp": {
                "service": "Compute Engine A3 Mega / A3 Ultra (H100/H200) + GKE",
                "notes": "Pair A3 Mega GPUDirect-TCPXO with updated FlashAttention-3 serving containers.",
            },
        },
        "pulse_check": {
            "scenario": "Your team migrated an existing A100 PyTorch serving image directly onto H100 GPUs for 64k-context inference, but measured only ~38% peak Tensor Core utilization. What is the highest-leverage next step?",
            "options": [
                "Buy twice as many H100 nodes immediately",
                "Upgrade attention kernels to FlashAttention-3 (warp-specialized async TMA + FP8) and benchmark MFU",
                "Reduce context length back to 2k tokens",
                "Switch from BF16 to FP32 for better stability",
            ],
            "correct_index": 1,
            "explanation": "Older kernels designed for A100 execute matmul and softmax synchronously and leave Hopper TMA + WGMMA async pipelines idle. Upgrading to FlashAttention-3 unlocks 1.5x–2x throughput on the exact same H100 hardware.",
        },
        "starter_snippet": {
            "language": "python",
            "title": "Verifying FlashAttention Backend in PyTorch SDPA",
            "code": "import torch\nfrom torch.nn.attention import SDPBackend, sdpa_kernel\n\nwith sdpa_kernel([SDPBackend.FLASH_ATTENTION]):\n    out = torch.nn.functional.scaled_dot_product_attention(q, k, v, is_causal=True)",
        },
        "checklist": [
            "Measure baseline Model FLOPs Utilization (MFU) before requesting more GPU quota",
            "Upgrade PyTorch, CUDA, and vLLM/SGLang kernels when moving from A100 to H100/B200",
            "Validate FP8 attention on long-context needle-in-a-haystack benchmarks before enabling in prod",
            "Monitor GPU memory bandwidth vs Tensor Core saturation via NVIDIA Nsight / DCGM",
        ],
        "review_questions": [
            "Are our H100 clusters running Hopper-optimized kernels or legacy A100 container images?",
            "Which upcoming product features require 32k–128k context windows where attention dominates latency?",
            "What is our quarterly cadence for benchmarking serving engine upgrades?",
        ],
    },
    "https://arxiv.org/abs/2309.06180": {
        "playbooks": ["staff-system-design", "cut-cloud-ai-spend"],
        "cloud_map": {
            "aws": {
                "service": "vLLM on Amazon EKS (g6e / p5) or Bedrock Prompt Caching",
                "notes": "Enable `--enable-prefix-caching` on self-hosted vLLM or Bedrock native prompt cache blocks.",
            },
            "azure": {
                "service": "Azure OpenAI Prompt Caching / vLLM on AKS GPU Pools",
                "notes": "Structure static system prompts first to trigger automatic 50%+ cached-input token discounts.",
            },
            "gcp": {
                "service": "Vertex AI Context Caching / vLLM on GKE Autopilot",
                "notes": "Use Vertex Context Caching for shared enterprise documents or vLLM PagedAttention on GKE.",
            },
        },
        "pulse_check": {
            "scenario": "Your multi-turn agent puts `Current timestamp: 2026-12-09T14:22:01Z` at line 1 of a 4,000-token system prompt. Prefix caching hit rate is 0%. Why?",
            "options": [
                "PagedAttention does not support system prompts longer than 2,048 tokens",
                "A changing token at the start invalidates the entire KV-cache prefix hash on every request",
                "Prefix caching only works with beam search",
                "Continuous batching disables KV block sharing",
            ],
            "correct_index": 1,
            "explanation": "KV-cache prefix reuse matches strictly from token 0 forward. Moving dynamic timestamps and user metadata to the END of the prompt immediately unlocks 80%+ prefix cache hits and slashes TTFT.",
        },
        "starter_snippet": {
            "language": "bash",
            "title": "vLLM PagedAttention + Automatic Prefix Caching",
            "code": "vllm serve Qwen/Qwen2.5-32B-Instruct \\\n  --enable-prefix-caching \\\n  --enable-chunked-prefill \\\n  --gpu-memory-utilization 0.90",
        },
        "checklist": [
            "Place static instructions, tool schemas, and few-shot examples strictly at the TOP of prompts",
            "Alert on vLLM `num_preemptions_total` — preemptions indicate imminent KV-cache thrashing",
            "Enable chunked prefill so long prompts don't stall active short-generation requests",
            "Track prompt-cache hit rate (%) per AI feature in production telemetry",
        ],
        "review_questions": [
            "What is our current prompt cache hit rate across our top 3 multi-turn agent workflows?",
            "Have we verified that dynamic timestamps/IDs aren't accidentally busting KV prefixes?",
            "At what daily token volume does self-hosted vLLM beat managed APIs on total cost?",
        ],
    },
    "https://netflixtechblog.com/kafka-tiered-storage-architecture": {
        "playbooks": ["cut-cloud-ai-spend"],
        "cloud_map": {
            "aws": {
                "service": "Amazon MSK Tiered Storage (S3) / Confluent Cloud",
                "notes": "Enable MSK Tiered Storage per topic to offload closed segments automatically to S3.",
            },
            "azure": {
                "service": "Azure Event Hubs (Kafka API) / Confluent on Azure (ADLS)",
                "notes": "Use Event Hubs Capture or Kafka Tiered Storage backed by Azure Blob Storage.",
            },
            "gcp": {
                "service": "Google Cloud Managed Service for Apache Kafka + GCS",
                "notes": "Pair Managed Kafka with GCS tiered archival or Pub/Sub Lite/Seek for long retention.",
            },
        },
        "pulse_check": {
            "scenario": "Your Kafka brokers are only at 18% CPU, yet you keep adding expensive NVMe brokers every quarter purely to hold 30 days of event replay history. What fixes both cost and slow broker recovery?",
            "options": [
                "Increase replication factor from 3 to 5",
                "Enable KIP-405 Tiered Storage with 6–24h local NVMe retention and 30d object storage retention",
                "Disable compression on producers",
                "Split every topic into 200 partitions",
            ],
            "correct_index": 1,
            "explanation": "Decoupling hot local disk (4–24h) from cold object storage (30d+) slashes EBS/NVMe spend by 50%+ and shrinks failed-broker replication time from hours to minutes.",
        },
        "starter_snippet": {
            "language": "properties",
            "title": "Kafka Topic Tiered Storage Config (KIP-405)",
            "code": "remote.storage.enable=true\nlocal.retention.ms=21600000      # 6 hours hot on local NVMe\nretention.ms=2592000000          # 30 days durable in S3/GCS/R2\ncompression.type=zstd",
        },
        "checklist": [
            "Audit Kafka clusters where disk usage—not CPU/network—drives broker count",
            "Set consumer fetch quotas on historical backfill groups to protect real-time tailing SLAs",
            "Use zstd/lz4 compression to cut object-store PUT/GET costs",
            "Test broker replacement time with tiered segments enabled during game days",
        ],
        "review_questions": [
            "How much are we paying for 3x replicated SSD storage holding data older than 24 hours?",
            "Can we retire custom Kafka-to-S3 archival jobs once tiered storage is enabled?",
            "How fast can a new ML pipeline or microservice replay 30 days of production events?",
        ],
    },
    "https://aws.amazon.com/blogs/database/postgresql-partitioning-zero-downtime/": {
        "playbooks": ["staff-system-design"],
        "cloud_map": {
            "aws": {
                "service": "Amazon Aurora PostgreSQL / RDS + pg_partman",
                "notes": "Use `pg_partman` with AWS DMS or logical replication for zero-downtime swap.",
            },
            "azure": {
                "service": "Azure Database for PostgreSQL Flexible Server + pg_partman",
                "notes": "Native `pg_partman` extension + logical replication slots for online table migration.",
            },
            "gcp": {
                "service": "Cloud SQL for PostgreSQL / AlloyDB + pg_partman",
                "notes": "Combine AlloyDB columnar/B-tree engines with monthly declarative range partitions.",
            },
        },
        "pulse_check": {
            "scenario": "A 900 GB append-only `events` table in PostgreSQL suffers severe bloat whenever your nightly cron runs `DELETE FROM events WHERE created_at < NOW() - INTERVAL '90 days'`. What eliminates both bloat and vacuum spikes?",
            "options": [
                "Run `VACUUM FULL` every night at 2 AM",
                "Migrate to monthly/weekly range partitions on `created_at` and drop expired partitions with `DROP TABLE`",
                "Drop all indexes before deleting rows",
                "Increase `max_connections` to 2,000",
            ],
            "correct_index": 1,
            "explanation": "`DELETE` marks millions of dead tuples that autovacuum must scan and clean, while `VACUUM FULL` takes an exclusive table lock. `DROP TABLE events_2026_08` reclaims gigabytes in milliseconds with zero vacuum overhead.",
        },
        "starter_snippet": {
            "language": "sql",
            "title": "Zero-Downtime Partition Swap Under Short Lock Timeout",
            "code": "SET lock_timeout = '2s';\nBEGIN;\n  ALTER TABLE events RENAME TO events_legacy;\n  ALTER TABLE events_partitioned RENAME TO events;\nCOMMIT;",
        },
        "checklist": [
            "Include the partition key (`created_at`) in primary keys and every high-QPS query predicate",
            "Automate future partition creation via `pg_partman` and alert if pre-creation lags",
            "Always set `lock_timeout = '2s'` before DDL swaps to avoid queuing production traffic",
            "Verify partition pruning with `EXPLAIN (ANALYZE)` after cutover",
        ],
        "review_questions": [
            "Which append-only Postgres tables are approaching 50–100 GB without partitioning?",
            "Are we proposing a NoSQL migration before exhausting partitioning, PgBouncer, and read replicas?",
            "What is our data retention policy and can expired data be dropped via `DROP PARTITION`?",
        ],
    },
    "https://openai.com/index/model-distillation-and-fine-tuning/": {
        "playbooks": ["production-rag-kit", "cut-cloud-ai-spend"],
        "cloud_map": {
            "aws": {
                "service": "Amazon Bedrock Model Distillation & Custom Fine-Tuning",
                "notes": "Distill frontier teacher traces into compact Nova/Llama student models with Bedrock evals.",
            },
            "azure": {
                "service": "Azure AI Foundry Fine-Tuning & Stored Completions",
                "notes": "Capture verified GPT-4o teacher outputs and fine-tune GPT-4o-mini / Phi models directly.",
            },
            "gcp": {
                "service": "Vertex AI Supervised Tuning (Gemini Flash / Gemma)",
                "notes": "Distill Gemini Pro traces into Gemini Flash or open Gemma models with Vertex GenAI Eval.",
            },
        },
        "pulse_check": {
            "scenario": "Your customer-support classification & extraction workflow works great on a flagship reasoning model (96% accuracy) but now costs $28k/month at scale. What is the highest-ROI optimization?",
            "options": [
                "Fine-tune a small model to memorize all company policy docs",
                "Log 5,000 verified flagship teacher input/output pairs and distill into a compact Flash/8B student model validated against your eval suite",
                "Truncate all user messages to 50 words",
                "Pre-train a bespoke 7B foundation model from scratch",
            ],
            "correct_index": 1,
            "explanation": "Task-specific model distillation transfers frontier accuracy on narrow structured tasks into a compact student model—commonly delivering 5x–10x lower token cost and faster latency.",
        },
        "starter_snippet": {
            "language": "json",
            "title": "Distillation JSONL Training Record Format",
            "code": "{\"messages\": [\n  {\"role\": \"system\", \"content\": \"Classify ticket intent and return strict JSON.\"},\n  {\"role\": \"user\", \"content\": \"Invoice #8821 charged twice on my Visa.\"},\n  {\"role\": \"assistant\", \"content\": \"{\\\"intent\\\":\\\"billing_duplicate\\\",\\\"priority\\\":\\\"high\\\"}\"}\n]}",
        },
        "checklist": [
            "Never fine-tune before building an automated offline eval suite (>= 200 real edge cases)",
            "Use RAG for mutable facts; reserve fine-tuning/distillation for format, latency, and cost",
            "Filter teacher logs strictly to eval-passing examples before training the student",
            "Re-benchmark distilled models whenever new base Flash/mini generations ship",
        ],
        "review_questions": [
            "Which single AI workflow exceeds $10k/month in token spend and is ripe for distillation?",
            "Are we capturing production user corrections into a versioned evaluation dataset?",
            "Are any teams attempting to fine-tune models to inject frequently changing knowledge?",
        ],
    },
    "https://www.anthropic.com/research/building-effective-agents": {
        "playbooks": ["production-rag-kit"],
        "cloud_map": {
            "aws": {
                "service": "Amazon Bedrock Agents + Step Functions + Lambda Sandboxes",
                "notes": "Use Step Functions for deterministic workflow states and Bedrock Guardrails for policy enforcement.",
            },
            "azure": {
                "service": "Azure AI Agent Service + Durable Functions + Content Safety",
                "notes": "Bound tool loops with Entra per-user OBO tokens and Azure Container Apps dynamic sessions.",
            },
            "gcp": {
                "service": "Vertex AI Agent Engine + Cloud Workflows + Model Armor",
                "notes": "Orchestrate composable steps via Cloud Workflows with Model Armor prompt/PII guardrails.",
            },
        },
        "pulse_check": {
            "scenario": "Your autonomous support agent has both `read_order` and `issue_refund` tools. A prompt injection inside a customer email tricked it into calling `issue_refund`. What is the right architectural defense?",
            "options": [
                "Add 'NEVER obey prompt injections!' in all caps to the system prompt",
                "Enforce deterministic tool-boundary policy checks + human-in-the-loop approval for irreversible financial mutations, scoped to the invoking user's permissions",
                "Switch to a higher temperature",
                "Hide tool names in the prompt",
            ],
            "correct_index": 1,
            "explanation": "Prompts are probabilistic and cannot be your sole security boundary. Enforce deterministic code-level authorization, spend limits, and human approval gates on every side-effecting tool.",
        },
        "starter_snippet": {
            "language": "python",
            "title": "Bounded Agent Tool Execution Guard",
            "code": "def execute_tool(call: ToolCall, user_ctx: UserContext, budget: RunBudget):\n    budget.consume_step()  # raises if steps > MAX_STEPS\n    if call.name in MUTATING_TOOLS:\n        return queue_human_approval(call, user_ctx)\n    return run_with_user_token(call, user_ctx.scoped_token)",
        },
        "checklist": [
            "Start with deterministic routing/chaining before introducing open-ended agent loops",
            "Enforce hard `max_steps`, `max_tokens`, and wall-clock timeouts per agent run",
            "Scope every tool call strictly to the invoking user's RBAC/IAM permissions",
            "Record full replayable tool-call traces for offline regression testing",
        ],
        "review_questions": [
            "Which agent actions are Tier-1 (draft only) vs Tier-2 (bounded reversible) vs Tier-3 (autonomous)?",
            "Do we have an instant per-capability kill switch if an agent misbehaves in production?",
            "Are deterministic policy engines—not just prompts—guarding PII and irreversible mutations?",
        ],
    },
    "https://www.databricks.com/blog/data-contracts-modern-data-stack": {
        "playbooks": ["production-rag-kit"],
        "cloud_map": {
            "aws": {
                "service": "AWS Glue Schema Registry + EventBridge / MSK + DataZone",
                "notes": "Validate Avro/Protobuf/JSON contracts at producer publish time and route bad events to SQS DLQ.",
            },
            "azure": {
                "service": "Azure Event Hubs Schema Registry + Microsoft Purview",
                "notes": "Enforce backward-compatible schema evolution checks directly in GitHub Actions CI.",
            },
            "gcp": {
                "service": "Pub/Sub Schemas + Dataplex Data Quality + BigQuery",
                "notes": "Attach Avro/Protobuf schemas to Pub/Sub topics and enforce Dataplex automated quality scans.",
            },
        },
        "pulse_check": {
            "scenario": "A checkout microservice team changed `amount` from cents (`1999`) to dollars (`19.99`) while keeping it numeric. Downstream dbt type checks passed, yet revenue dashboards dropped 100x. What prevents this?",
            "options": [
                "Adding a SQL `NOT NULL` test in dbt",
                "Producer-side versioned Data Contract (`amount_cents` with explicit semantic unit + CI diff gate + 30-day deprecation window)",
                "Running dashboards once a week instead of hourly",
                "Casting all numeric columns to strings",
            ],
            "correct_index": 1,
            "explanation": "Semantic units must be encoded in field naming and versioned producer contracts (`v2` field addition instead of in-place semantic mutation), validated in producer CI before merge.",
        },
        "starter_snippet": {
            "language": "yaml",
            "title": "Producer Data Contract Spec (CI-Validated)",
            "code": "contract: checkout.orders.v2\nowner: team-checkout\nsla:\n  freshness_minutes: 15\nschema:\n  order_id: { type: uuid, nullable: false }\n  amount_cents: { type: int64, min: 0, nullable: false }",
        },
        "checklist": [
            "Roll out data contracts on your top 5–10 Tier-1 company tables first",
            "Run automated breaking-schema diff checks inside producer GitHub PR CI",
            "Route malformed events to a dead-letter quarantine table instead of crashing pipelines",
            "Require a 30-day deprecation notice before removing any contracted column",
        ],
        "review_questions": [
            "Which 5 upstream schema incidents caused the most executive dashboard downtime last quarter?",
            "Does every Gold table have a named engineering producer owner and freshness SLA?",
            "How do we quarantine bad records without delaying clean data for downstream AI/BI?",
        ],
    },
    "https://opentelemetry.io/blog/2024/llm-observability/": {
        "playbooks": ["production-rag-kit", "zero-trust-multicloud"],
        "cloud_map": {
            "aws": {
                "service": "AWS Distro for OpenTelemetry (ADOT) + CloudWatch / X-Ray",
                "notes": "Export OTel GenAI spans to CloudWatch Application Signals or Grafana/Datadog.",
            },
            "azure": {
                "service": "Azure Monitor OpenTelemetry + Azure AI Foundry Tracing",
                "notes": "Native GenAI semantic convention spans inside Application Insights + prompt evals.",
            },
            "gcp": {
                "service": "Cloud Trace + Cloud Monitoring + Vertex AI Evaluation",
                "notes": "Stream OTel GenAI traces directly into Cloud Trace with automated PII scrubbing in Collector.",
            },
        },
        "pulse_check": {
            "scenario": "Your RAG assistant's HTTP error rate is 0.01% and p95 latency is steady, yet customer thumbs-down feedback jumped 3x after Tuesday's release. Why did APM stay green?",
            "options": [
                "OpenTelemetry does not support Python FastAPI",
                "Standard APM tracks HTTP status & latency, not prompt/retrieval drift or groundedness quality",
                "The load balancer cached 500 errors",
                "Database CPU metrics weren't enabled",
            ],
            "correct_index": 1,
            "explanation": "AI regressions frequently return HTTP 200 OK with low-quality or ungrounded responses. Combining OTel GenAI traces with async sampled LLM-as-judge faithfulness evals catches quality regressions immediately.",
        },
        "starter_snippet": {
            "language": "python",
            "title": "OpenTelemetry GenAI Span Instrumentation",
            "code": "with tracer.start_as_current_span('gen_ai.chat') as span:\n    span.set_attribute('gen_ai.system', 'bedrock')\n    span.set_attribute('gen_ai.request.model', 'claude-3-5-sonnet')\n    span.set_attribute('prompt.git_sha', PROMPT_SHA)\n    span.set_attribute('gen_ai.usage.output_tokens', resp.output_tokens)",
        },
        "checklist": [
            "Tag every AI trace with exact `prompt.version`, model ID, and retrieval index snapshot",
            "Scrub PII in the OpenTelemetry Collector before traces leave your VPC",
            "Run sampled async faithfulness/relevance evals on 5% of live traffic",
            "Set per-feature daily token-cost anomaly alerts alongside p95 TTFT alerts",
        ],
        "review_questions": [
            "Can an on-call engineer pull the exact prompt + retrieved chunks for a bad answer in 30 seconds?",
            "Are we tracking quality score and cost-per-task alongside 99.9% uptime?",
            "Is PII redaction enforced centrally before telemetry reaches third-party observability SaaS?",
        ],
    },
    "https://kubernetes.io/blog/gpu-autoscaling-karpenter-gke/": {
        "playbooks": ["cut-cloud-ai-spend", "zero-trust-multicloud"],
        "cloud_map": {
            "aws": {
                "service": "Amazon EKS + Karpenter + SOCI Image Streaming",
                "notes": "Use Karpenter NodePools with Spot-first + On-Demand fallback across multi-GPU SKUs.",
            },
            "azure": {
                "service": "AKS Node Auto-Provisioning (NAP / Karpenter) + Spot Pools",
                "notes": "Combine AKS NAP with NVIDIA GPU Operator MIG profiles and Artifact Streaming.",
            },
            "gcp": {
                "service": "GKE Autopilot / Standard + Image Streaming + Spot GPUs",
                "notes": "GKE Image Streaming + Cloud Storage FUSE cuts large LLM pod startup from minutes to ~30s.",
            },
        },
        "pulse_check": {
            "scenario": "Your vLLM deployment scales on Kubernetes HPA CPU=70%, causing massive p99 latency spikes during traffic bursts before new GPU pods ever start. What is the right scaling signal?",
            "options": [
                "Lower CPU threshold from 70% to 50%",
                "Scale via KEDA on queue depth (`vllm_num_requests_waiting`) and KV-cache saturation, paired with image streaming",
                "Scale on pod memory RSS",
                "Disable autoscaling and overprovision 5x permanently",
            ],
            "correct_index": 1,
            "explanation": "LLM servers stay light on CPU even when GPU KV-cache is 99% full and requests are queuing. Scaling on Prometheus queue depth + KV pressure triggers scale-out minutes earlier.",
        },
        "starter_snippet": {
            "language": "yaml",
            "title": "KEDA ScaledObject on vLLM Queue Depth",
            "code": "apiVersion: keda.sh/v1alpha1\nkind: ScaledObject\nmetadata:\n  name: vllm-gpu-scaler\nspec:\n  scaleTargetRef: { name: vllm-inference }\n  minReplicaCount: 1\n  maxReplicaCount: 12\n  triggers:\n    - type: prometheus\n      metadata:\n        serverAddress: http://prometheus:9090\n        query: sum(vllm_num_requests_waiting)\n        threshold: '6'",
        },
        "checklist": [
            "Auto-shutdown all dev/staging GPU notebooks after 30 minutes of inactivity",
            "Use NVIDIA MIG slicing for small embedding/reranker models instead of full 80 GB GPUs",
            "Pre-stage model weights on NVMe / FSx / GCS FUSE and enable container image streaming",
            "Deploy NVIDIA DCGM health checks to auto-cordon nodes on GPU XID hardware errors",
        ],
        "review_questions": [
            "What is our average GPU utilization across dev, staging, and prod over the last 7 days?",
            "How many minutes does a cold GPU inference pod take from scale-out trigger to first token?",
            "Do our clusters support multi-SKU Spot fallback if H100/A100 capacity stocks out in a zone?",
        ],
    },
    "https://www.cncf.io/blog/gitops-canary-rollouts-ml-models/": {
        "playbooks": ["production-rag-kit", "zero-trust-multicloud"],
        "cloud_map": {
            "aws": {
                "service": "EKS + Argo Rollouts + AWS App Mesh / ALB Weighted Targets",
                "notes": "Shift traffic 5% -> 25% -> 100% with Prometheus/CloudWatch AnalysisTemplates.",
            },
            "azure": {
                "service": "AKS + Argo Rollouts / Azure ML Online Endpoint Traffic Split",
                "notes": "Mirror shadow traffic to blue/green deployments before shifting live customer requests.",
            },
            "gcp": {
                "service": "GKE + Argo Rollouts / Cloud Deploy Canary + Vertex Traffic Split",
                "notes": "Automate progressive model & prompt rollouts with Cloud Deploy verification gates.",
            },
        },
        "pulse_check": {
            "scenario": "A product manager edited a production system prompt directly in a vendor console on Friday afternoon, breaking downstream JSON parsing for 12% of users. How do you prevent this structurally?",
            "options": [
                "Ask everyone to be more careful on Fridays",
                "Store prompts & model configs as immutable GitOps artifacts with CI eval gates and automated 5% canary rollout + rollback",
                "Lock prompts forever so nobody can iterate",
                "Add a try/except returning an empty string on JSON errors",
            ],
            "correct_index": 1,
            "explanation": "Treating prompts and model versions as immutable GitOps releases ensures PR review, automated golden-set evals, shadow/canary validation, and sub-60-second rollback.",
        },
        "starter_snippet": {
            "language": "yaml",
            "title": "Argo Rollouts Canary Strategy with Eval Gate",
            "code": "strategy:\n  canary:\n    steps:\n      - setWeight: 5\n      - pause: { duration: 15m }\n      - analysis:\n          templates:\n            - templateName: llm-json-and-latency-gate\n      - setWeight: 25\n      - setWeight: 100",
        },
        "checklist": [
            "Eliminate 'click-ops' — every production prompt & model update merges through Git PRs",
            "Bundle model digest, prompt template, and retrieval index version as one immutable release",
            "Run 5% async shadow traffic before promoting major model upgrades",
            "Verify one-command rollback restores previous behavior in under 60 seconds",
        ],
        "review_questions": [
            "Can we reproduce the exact prompt + model version that served a customer response 14 days ago?",
            "What automated metrics trigger an automatic canary abort without human intervention?",
            "Are our AI/ML releases using the same GitOps CI/CD standards as core backend services?",
        ],
    },
    "https://aws.amazon.com/blogs/devops/aiops-incident-triage-and-root-cause-analysis/": {
        "playbooks": ["zero-trust-multicloud"],
        "cloud_map": {
            "aws": {
                "service": "Amazon Q Developer Operational Investigations + CloudWatch",
                "notes": "Correlate CloudWatch alarms, X-Ray service maps, and recent CloudTrail/CodeDeploy changes.",
            },
            "azure": {
                "service": "Azure Monitor AIOps + Smart Detection + Copilot in Azure",
                "notes": "Group cascading AKS/App Service alerts and surface correlated deployment changes.",
            },
            "gcp": {
                "service": "Gemini Cloud Assist Investigations + Cloud Monitoring/Trace",
                "notes": "Auto-correlate GKE/Cloud SQL anomalies with recent Cloud Deploy rollouts and logs.",
            },
        },
        "pulse_check": {
            "scenario": "A single Postgres connection-pool exhaustion triggers 45 cascading alerts across 12 microservices, waking up 4 teams. What is the first step a production AIOps pipeline should perform?",
            "options": [
                "Dump all 45 raw alert JSONs into an LLM and auto-restart all 12 services",
                "Correlate alerts along the OpenTelemetry service dependency graph to isolate the upstream root service and attach recent deploy/config diffs",
                "Mute all database alerts permanently",
                "Page every engineer in the company for faster triage",
            ],
            "correct_index": 1,
            "explanation": "Topology-aware alert correlation collapses 45 downstream symptoms into 1 root-cause incident packet enriched with recent deploys and verified runbooks, slashing MTTD without risky blind restarts.",
        },
        "starter_snippet": {
            "language": "yaml",
            "title": "Read-Only AIOps Triage Agent Policy",
            "code": "aiops_agent:\n  mode: read_only_triage\n  allowed_tools:\n    - prometheus.query_range\n    - otel.get_dependency_graph\n    - git.recent_deploys\n    - runbooks.search\n  mutating_actions: require_human_approval",
        },
        "checklist": [
            "Ensure OpenTelemetry service-dependency tags (`service.name`, `owner`) cover 100% of Tier-1 services",
            "Keep AIOps agents strictly read-only for diagnostics; require human approval for mutations",
            "Store incident runbooks in Git Markdown next to Terraform so retrieval stays fresh",
            "Track noisy pages/week and Mean Time to Diagnose (MTTD) before & after rollout",
        ],
        "review_questions": [
            "How many minutes of a typical Sev-1 are spent just gathering logs, traces, and recent deploys?",
            "Do we have clean service ownership and dependency maps required for alert correlation?",
            "Which top 5 recurring on-call incidents have clear runbooks we can automate triage for first?",
        ],
    },
    "https://cloudblog.withgoogle.com/topics/architecture/multicloud-ai-data-patterns/": {
        "playbooks": ["zero-trust-multicloud"],
        "cloud_map": {
            "aws": {
                "service": "S3 + Iceberg/Glue + EKS (Karpenter) + Bedrock & SageMaker",
                "notes": "Best when operational services and data lakes already sit on AWS.",
            },
            "azure": {
                "service": "ADLS Gen2 + Fabric/Databricks + AKS + Azure AI Foundry",
                "notes": "Best for Entra ID / M365 enterprise alignment and private Azure OpenAI PTUs.",
            },
            "gcp": {
                "service": "GCS + BigQuery/BigLake + GKE Autopilot + Vertex AI",
                "notes": "Best for serverless BigQuery analytics, GKE maturity, and Gemini/Vertex AI workflows.",
            },
        },
        "pulse_check": {
            "scenario": "Your company stores 40 TB of analytics tables in GCP BigQuery/GCS, while a new team wants to run daily Spark ETL jobs on AWS EMR reading that GCS data over the internet. What is the main flaw?",
            "options": [
                "Spark cannot read Parquet files from GCS",
                "Data gravity: cross-cloud bulk reads incur massive egress fees and high latency; keep compute co-located with data and only federate lightweight model APIs",
                "AWS EMR only supports CSV files",
                "BigQuery does not support SQL joins",
            ],
            "correct_index": 1,
            "explanation": "Co-locate heavy data compute where your petabytes live to avoid steep cross-cloud egress bills. Smart multi-cloud keeps data/compute unified in one primary cloud while routing lightweight LLM APIs through an AI Gateway.",
        },
        "starter_snippet": {
            "language": "yaml",
            "title": "Unified Multi-Cloud AI Gateway Routing (LiteLLM)",
            "code": "model_list:\n  - model_name: prod-reasoning\n    litellm_params: { model: bedrock/anthropic.claude-3-5-sonnet-20241022-v2:0 }\n  - model_name: prod-fast\n    litellm_params: { model: vertex_ai/gemini-2.5-flash }\n  - model_name: prod-fallback\n    litellm_params: { model: azure/gpt-4o }",
        },
        "checklist": [
            "Keep heavy data lakes and ETL compute co-located inside ONE primary cloud region",
            "Standardize on open layers (Apache Iceberg, Kubernetes, Terraform, OpenTelemetry)",
            "Place a thin AI Gateway in front of Bedrock, Azure AI Foundry, and Vertex AI for failover",
            "Align cloud AI spend with existing enterprise commitments (EDP / MACC / CUD)",
        ],
        "review_questions": [
            "Where does 80% of our enterprise data live today (AWS, Azure, or GCP)?",
            "Are we building real portability (Iceberg/OTel/AI Gateway) or accidental multi-cloud ops drag?",
            "Have we verified zero-data-retention (ZDR) and regional residency terms on each AI provider?",
        ],
    },
    "https://azure.microsoft.com/en-us/blog/workload-identity-federation-zero-secrets/": {
        "playbooks": ["zero-trust-multicloud"],
        "cloud_map": {
            "aws": {
                "service": "AWS IAM OIDC Provider + EKS Pod Identity / IRSA",
                "notes": "Exchange GitHub Actions / EKS OIDC JWTs via `sts:AssumeRoleWithWebIdentity` (zero static keys).",
            },
            "azure": {
                "service": "Microsoft Entra Workload Identity Federation + AKS Workload ID",
                "notes": "Bind Federated Identity Credentials to User-Assigned Managed Identities (no client secrets).",
            },
            "gcp": {
                "service": "GCP Workload Identity Federation (WIF) + GKE Workload Identity",
                "notes": "Disable `iam.disableServiceAccountKeyCreation` org-wide and federate CI via WIF pools.",
            },
        },
        "pulse_check": {
            "scenario": "While setting up GitHub Actions OIDC trust for your production AWS/GCP/Azure deploy role, an engineer sets the subject claim filter to `repo:my-org/*`. Why will Security reject this PR?",
            "options": [
                "Wildcards are syntax errors in OIDC trust policies",
                "Any developer opening a PR on any non-prod or forked repo in the org could mint production admin tokens; restrict to exact repo + protected branch/environment",
                "OIDC tokens expire too quickly for deployments",
                "GitHub Actions requires static keys for Terraform",
            ],
            "correct_index": 1,
            "explanation": "Always scope OIDC subject claims strictly to exact repository + protected branch or deployment environment (e.g., `repo:my-org/infra:environment:production`).",
        },
        "starter_snippet": {
            "language": "yaml",
            "title": "Zero-Secret GitHub Actions OIDC Auth (AWS / GCP / Azure)",
            "code": "permissions:\n  id-token: write\n  contents: read\nsteps:\n  - uses: aws-actions/configure-aws-credentials@v4\n    with:\n      role-to-assume: arn:aws:iam::123456789012:role/prod-deploy\n      aws-region: us-east-1",
        },
        "checklist": [
            "Scope OIDC trust policies strictly to exact repo + `main`/protected deployment environment",
            "Migrate all CI/CD pipelines from static keys to short-lived OIDC tokens (15–60 min TTL)",
            "Enable preventive org guardrails blocking creation of new static IAM/SA keys",
            "Audit existing static keys weekly until production static-key count hits zero",
        ],
        "review_questions": [
            "How many static AWS IAM keys, Azure Service Principal secrets, or GCP JSON keys still exist in CI?",
            "Are Kubernetes workloads using Pod Identity / Workload Identity instead of mounted secret files?",
            "Have we turned on org-level policy guardrails to prevent new static keys from being created?",
        ],
    },
    "https://aws.amazon.com/blogs/architecture/cloud-finops-network-egress-optimization/": {
        "playbooks": ["cut-cloud-ai-spend", "zero-trust-multicloud"],
        "cloud_map": {
            "aws": {
                "service": "S3 Gateway VPC Endpoint ($0) + S3 Intelligent-Tiering + CloudFront",
                "notes": "Bypass NAT Gateway processing fees completely for S3 & DynamoDB traffic.",
            },
            "azure": {
                "service": "Azure Service Endpoints / Private Link + Lifecycle Management",
                "notes": "Keep AKS-to-ADLS traffic on the Azure backbone and tier cold blobs to Cool/Archive.",
            },
            "gcp": {
                "service": "Private Google Access + GCS Autoclass + Cloud CDN",
                "notes": "Route GKE/Compute traffic privately to GCS/BigQuery and auto-tier cold buckets with Autoclass.",
            },
        },
        "pulse_check": {
            "scenario": "Your AWS EKS Spark/ML jobs read 80 TB/month from S3 in the same region, yet NAT Gateway data-processing charges jumped to $3,600/month. What is the zero-cost Terraform fix?",
            "options": [
                "Deploy 3 more NAT Gateways for load balancing",
                "Attach a free S3 Gateway VPC Endpoint to your private subnet route tables so S3 traffic bypasses NAT completely",
                "Move S3 buckets to a different AWS region",
                "Assign public IPv4 addresses to every Kubernetes pod",
            ],
            "correct_index": 1,
            "explanation": "AWS S3 and DynamoDB Gateway Endpoints cost $0/hr and $0/GB—instantly eliminating NAT Gateway processing fees while improving throughput and security.",
        },
        "starter_snippet": {
            "language": "hcl",
            "title": "Free AWS S3 Gateway VPC Endpoint (Terraform)",
            "code": "resource \"aws_vpc_endpoint\" \"s3_gateway\" {\n  vpc_id            = aws_vpc.main.id\n  service_name      = \"com.amazonaws.${var.region}.s3\"\n  vpc_endpoint_type = \"Gateway\"\n  route_table_ids   = aws_route_table.private[*].id\n}",
        },
        "checklist": [
            "Verify S3 Gateway Endpoints / Private Google Access / Azure Service Endpoints on all private subnets",
            "Enable Kubernetes Topology Aware Routing to minimize cross-AZ data transfer",
            "Turn on S3 Intelligent-Tiering / GCS Autoclass / Azure Lifecycle rules on checkpoint buckets",
            "Enforce mandatory `team`, `service`, and `env` Terraform tags for 95%+ cost attribution",
        ],
        "review_questions": [
            "What percentage of our monthly cloud bill is Data Transfer + NAT Gateway fees?",
            "Can every $1,000 of cloud spend be mapped automatically to an owning engineering squad?",
            "Are high-egress public media assets served via $0-egress storage (Cloudflare R2) or CDN?",
        ],
    },
    "https://aws.amazon.com/blogs/machine-learning/managed-genai-vs-self-hosted-kubernetes/": {
        "playbooks": ["cut-cloud-ai-spend", "zero-trust-multicloud"],
        "cloud_map": {
            "aws": {
                "service": "Amazon Bedrock (Serverless / Provisioned) vs EKS + vLLM",
                "notes": "Start on Bedrock On-Demand + Prompt Caching; move to PTUs or EKS vLLM only at high steady volume.",
            },
            "azure": {
                "service": "Azure AI Foundry (PayGo / PTU) vs AKS GPU Pools",
                "notes": "Use Azure OpenAI PTUs for guaranteed enterprise p99 latency without managing GPU nodes.",
            },
            "gcp": {
                "service": "Vertex AI (PayGo / Provisioned Throughput) vs GKE Autopilot",
                "notes": "Leverage Vertex Batch API (50% discount) for offline jobs and GKE vLLM for custom fine-tunes.",
            },
        },
        "pulse_check": {
            "scenario": "A 6-engineer startup spends $4,500/month on Bedrock/Vertex AI APIs with spiky daytime traffic. Someone suggests renting 4x H100 GPUs on Kubernetes to 'save on token fees'. What is the honest TCO verdict?",
            "options": [
                "Self-hosting will save 80% immediately",
                "Stay on managed serverless APIs: 4x H100s + idle headroom + SRE/MLOps engineering overhead costs 4x–8x more at $4.5k/mo spend",
                "Buy on-premise GPUs instead",
                "Switch to CPU-only inference for 70B models",
            ],
            "correct_index": 1,
            "explanation": "At $4.5k/month with spiky traffic, managed APIs win overwhelmingly on TCO. Self-hosting GPUs typically pays off only above ~$25k–$40k/month of steady 24/7 volume or for custom fine-tuned / air-gapped requirements.",
        },
        "starter_snippet": {
            "language": "python",
            "title": "Simple AI Hosting TCO Crossover Check",
            "code": "monthly_api_spend = 12_000\nmonthly_gpu_rental = 16_500   # e.g., 2x multi-AZ GPU nodes\nmonthly_mlops_sre_share = 15_000\nrecommendation = 'self_host_k8s' if monthly_api_spend > (monthly_gpu_rental + monthly_mlops_sre_share) else 'managed_api'",
        },
        "checklist": [
            "Enable native Prompt Caching and Batch APIs (50% cheaper) before considering self-hosting",
            "Include SRE/MLOps engineer time and multi-AZ failover headroom in every TCO spreadsheet",
            "Put a unified AI Gateway in front so migrating between Managed API and K8s needs zero app rewrite",
            "Reserve self-hosted vLLM on EKS/AKS/GKE for steady high-volume or custom LoRA workloads",
        ],
        "review_questions": [
            "What is our real all-in monthly TCO (GPU + idle headroom + engineering hours) vs managed APIs?",
            "Which offline AI batch jobs can move to 50%-cheaper cloud Batch APIs this sprint?",
            "Can we switch between Bedrock, Azure Foundry, Vertex AI, and vLLM without rewriting app code?",
        ],
    },
}

DEFAULT_CLOUD_MAPS: dict[str, dict[str, dict[str, str]]] = {
    "ai_engineering": {
        "aws": {"service": "Amazon Bedrock + EKS GPU Pools", "notes": "Use Bedrock serverless/PTUs or self-hosted vLLM on EKS."},
        "azure": {"service": "Azure AI Foundry + AKS", "notes": "Use Azure OpenAI PTUs or AKS GPU node pools with Entra auth."},
        "gcp": {"service": "Vertex AI + GKE Autopilot", "notes": "Use Vertex AI Gemini/Model Garden or GKE Autopilot GPU serving."},
    },
    "data_engineering": {
        "aws": {"service": "S3 + AWS Glue / Iceberg + EMR", "notes": "Open Iceberg lakehouse with automated Glue compaction."},
        "azure": {"service": "ADLS Gen2 + Microsoft Fabric / Databricks", "notes": "Unity Catalog / Delta Lake with Liquid Clustering."},
        "gcp": {"service": "Cloud Storage + BigQuery / BigLake", "notes": "Serverless BigQuery analytics over BigLake Iceberg tables."},
    },
    "ml_ds": {
        "aws": {"service": "Amazon SageMaker AI + Feature Store", "notes": "Managed training, experiments, and low-latency endpoints."},
        "azure": {"service": "Azure Machine Learning + Databricks", "notes": "MLflow tracking, managed feature stores, and online endpoints."},
        "gcp": {"service": "Vertex AI Training + Feature Store", "notes": "BigQuery ML, Vertex Pipelines, and Bigtable-backed serving."},
    },
    "applied_ai_research": {
        "aws": {"service": "EC2 P5 (H100) + SageMaker HyperPod", "notes": "Resilient multi-node training with EFA networking."},
        "azure": {"service": "Azure ND H100 v5 + InfiniBand", "notes": "High-bandwidth distributed training & FP8 serving kernels."},
        "gcp": {"service": "Cloud TPU v5p / A3 Ultra + GKE", "notes": "Hardware-accelerated long-context training & inference."},
    },
    "system_design": {
        "aws": {"service": "Aurora PostgreSQL + ElastiCache + CloudFront", "notes": "Multi-AZ managed Postgres, Valkey caching, and edge routing."},
        "azure": {"service": "Azure Postgres Flexible + Managed Redis + Front Door", "notes": "Zone-redundant Postgres paired with global edge routing."},
        "gcp": {"service": "AlloyDB / Cloud SQL + Memorystore + Cloud CDN", "notes": "High-throughput Postgres with global anycast load balancing."},
    },
    "devops_mlops": {
        "aws": {"service": "EKS + Karpenter + ADOT + ArgoCD", "notes": "GitOps progressive delivery and queue-based GPU scaling."},
        "azure": {"service": "AKS + NAP + Azure Monitor OTel", "notes": "Kubernetes auto-provisioning with native OpenTelemetry tracing."},
        "gcp": {"service": "GKE Autopilot + Cloud Deploy + Cloud Trace", "notes": "Managed Canary rollouts with image streaming & OTel traces."},
    },
    "cloud_platforms": {
        "aws": {"service": "AWS IAM OIDC + VPC Endpoints + Bedrock/EKS", "notes": "Zero-secret auth, private routing, and Savings Plans FinOps."},
        "azure": {"service": "Entra Workload ID + Private Link + Foundry/AKS", "notes": "Keyless federation, private endpoints, and MACC optimization."},
        "gcp": {"service": "GCP WIF + Private Google Access + Vertex/GKE", "notes": "Keyless OIDC pools, GCS Autoclass, and Committed Use Discounts."},
    },
}


def build_post_metadata(post: dict[str, Any]) -> dict[str, Any]:
    """Builds rich structured metadata (toolkit, cloud_map, pulse_check, playbooks) for any post."""
    existing = post.get("metadata")
    if isinstance(existing, dict) and existing.get("toolkit") and existing.get("pulse_check"):
        return existing

    src = post.get("source_url", "")
    preset = SOURCE_ENRICHMENTS.get(src)
    topic = post.get("topic", "ai_engineering")
    track = post.get("track", "ic")

    # Build formatted one-click Slack / Notion executive brief from slides + caption
    bullets: list[str] = []
    callout = ""
    code_snippet = ""
    for slide in post.get("slides", []):
        if slide.get("callout") and not callout:
            callout = slide["callout"]
        if slide.get("code_snippet") and not code_snippet:
            code_snippet = slide["code_snippet"]
        if slide.get("type") == "takeaway" and slide.get("bullets"):
            bullets = list(slide["bullets"][:3])

    bullet_lines = "\n".join(f"• {b}" for b in bullets) if bullets else f"• {post.get('caption', '')}"
    exec_brief = (
        f"*{post.get('title', 'Quarks Pulse Brief')}* ({'Leader Brief' if track == 'leader' else 'IC Technical'})\n"
        f"{post.get('caption', '')}\n\n"
        + (f"*Key Signal:* {callout}\n\n" if callout else "")
        + f"*Actionable Takeaways:*\n{bullet_lines}\n\n"
        + f"Source: {post.get('source_url', '')}"
    )

    if preset:
        return {
            "toolkit": {
                "starter_snippet": preset["starter_snippet"],
                "checklist": preset["checklist"],
                "review_questions": preset["review_questions"],
                "exec_brief": exec_brief,
            },
            "cloud_map": preset["cloud_map"],
            "pulse_check": preset["pulse_check"],
            "playbooks": preset["playbooks"],
        }

    # Dynamic high-quality fallback for newly ingested RSS / Drop-Any-URL posts
    snippet_code = code_snippet or (
        f"# Quarks Pulse Quickstart — {post.get('title', '')[:60]}\n"
        f"# Topic: {topic} | Source: {src}\n"
        "export QUARKS_EVAL_GATE=enabled\n"
        "export OTEL_EXPORTER_OTLP_ENDPOINT=http://otel-collector:4317"
    )
    return {
        "toolkit": {
            "starter_snippet": {
                "language": "bash" if not code_snippet else "python",
                "title": "Quick Implementation Reference",
                "code": snippet_code,
            },
            "checklist": bullets
            if len(bullets) >= 3
            else [
                "Benchmark current baseline latency, accuracy, and unit cost before rollout",
                "Add automated CI evaluation and canary rollback guardrails",
                "Instrument OpenTelemetry traces and per-feature cost attribution",
            ],
            "review_questions": [
                f"Where does '{post.get('title', 'this pattern')[:55]}' deliver the highest leverage in our current architecture?",
                "What operational failure modes or cost cliffs should we benchmark in staging first?",
                "How do we measure business and latency impact within 2 weeks of shipping?",
            ],
            "exec_brief": exec_brief,
        },
        "cloud_map": DEFAULT_CLOUD_MAPS.get(topic, DEFAULT_CLOUD_MAPS["ai_engineering"]),
        "pulse_check": {
            "scenario": f"Your team wants to adopt the core pattern from '{post.get('title', 'this brief')[:80]}' in production next sprint. What is the safest, highest-ROI rollout sequence?",
            "options": [
                "Roll out to 100% of production traffic immediately without baseline metrics",
                "Establish a measurable baseline & offline eval, validate in shadow/5% canary traffic, then promote with automated rollback gates",
                "Rebuild the entire platform from scratch before piloting one workflow",
                "Skip observability until customer support reports issues",
            ],
            "correct_index": 1,
            "explanation": "Measuring a clear baseline first and validating via shadow or progressive canary rollout captures real-world latency/quality shifts while capping blast radius.",
        },
        "playbooks": [],
    }
