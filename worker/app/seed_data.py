from typing import Any

from app.seed_cloud_ops import get_cloud_and_ops_seed_posts


def get_seed_posts() -> list[dict[str, Any]]:
    """
    40 curated dual-track carousel posts (20 IC + 20 Leader) spanning all 7 topics
    (ai_engineering, data_engineering, ml_ds, applied_ai_research, system_design,
    devops_mlops, cloud_platforms) and all 3 depth levels.
    """
    return [
        # 1. Speculative Decoding (ai_engineering, depth 3) - IC & Leader
        {
            "source_url": "https://arxiv.org/abs/2211.17192",
            "source_title": "Fast Inference from Transformers via Speculative Decoding (arXiv)",
            "track": "ic",
            "topic": "ai_engineering",
            "depth_level": 3,
            "title": "Speculative Decoding: 2x Faster LLM Inference Without Quality Loss",
            "caption": "Autoregressive decoding starves modern GPUs of compute because every token reads full model weights from HBM. Speculative decoding uses a tiny draft model to propose K tokens and verifies them in one parallel target forward pass—preserving the exact target output distribution.",
            "tags": ["llm-inference", "kv-cache", "speculative-decoding", "latency"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "2x Faster LLM Inference",
                    "subheadline": "How Speculative Decoding Breaks the Memory-Bandwidth Wall Without Changing Output Quality",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "Why Decoding Starves GPUs",
                    "bullets": [
                        "Standard decoding emits 1 token per forward pass, loading billions of weights from HBM each step.",
                        "Arithmetic intensity stays tiny: GPUs sit memory-bandwidth bound, not FLOP bound.",
                        "Evaluating 5 tokens in parallel costs nearly the same latency as evaluating 1 token.",
                    ],
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "Draft + Parallel Verify Loop",
                    "bullets": [
                        "A small draft model (e.g., 1B) quickly proposes K=4–6 candidate tokens.",
                        "The large target model scores all K+1 positions in a single batched forward pass.",
                        "Modified rejection sampling guarantees the exact mathematical distribution of the target model.",
                    ],
                    "code_snippet": "draft_tokens = draft.sample(ctx, k=5)\np_target = target.forward_batch(ctx + draft_tokens)\naccepted = rejection_sample(draft_tokens, p_draft, p_target)",
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Production Tuning Checklist",
                    "bullets": [
                        "Works best on predictable outputs: code generation, JSON extraction, and RAG summarization.",
                        "Pair same-tokenizer draft/target families or adopt Medusa / EAGLE draft heads.",
                        "Disable or shrink K at high batch sizes where GPUs transition to compute-bound.",
                    ],
                    "callout": "Rule of thumb: 70%+ token acceptance yields 1.8x–2.6x lower p50 latency.",
                },
            ],
        },
        {
            "source_url": "https://arxiv.org/abs/2211.17192",
            "source_title": "Fast Inference from Transformers via Speculative Decoding (arXiv)",
            "track": "leader",
            "topic": "ai_engineering",
            "depth_level": 2,
            "title": "Cutting AI Serving Latency in Half Without Downgrading Model Quality",
            "caption": "Teams often face a painful trade-off between flagship reasoning models and sub-second UX. Speculative decoding removes that trade-off by pairing a lightweight drafter with your flagship model—slashing perceived latency and GPU idle time with zero accuracy degradation.",
            "tags": ["ai-economics", "inference-roi", "latency", "gpu-efficiency"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Half the Latency, Zero Quality Compromise",
                    "subheadline": "Why Speculative Decoding Is Becoming Standard Infrastructure for Real-Time AI Products",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "The Executive Bottleneck",
                    "bullets": [
                        "Interactive copilots lose user adoption when time-to-full-response exceeds 3 seconds.",
                        "Downgrading to smaller models hurts accuracy on complex enterprise workflows.",
                        "Most self-hosted LLM GPUs operate at under 20% compute utilization during decoding.",
                    ],
                    "callout": "Impact: Up to 2x faster streaming UX while keeping identical frontier-model accuracy.",
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "Where ROI Is Highest",
                    "bullets": [
                        "Structured workflows: SQL generation, code assistants, and document extraction see 2.5x speedups.",
                        "Zero retraining required when using off-the-shelf draft pairs in vLLM or TensorRT-LLM.",
                        "Lower latency lets fewer concurrent replicas meet strict interactive SLAs.",
                    ],
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Questions for Your Platform Lead",
                    "bullets": [
                        "Audit our top 3 interactive LLM endpoints for p95 latency and GPU compute saturation.",
                        "Benchmark speculative decoding in vLLM before paying for larger GPU tiers.",
                        "Track tokens-per-second per dollar alongside model accuracy in quarterly reviews.",
                    ],
                },
            ],
        },
        # 2. Apache Iceberg Compaction & Lakehouse (data_engineering, depth 2)
        {
            "source_url": "https://www.databricks.com/blog/lakehouse-compaction-best-practices",
            "source_title": "Databricks Engineering — Taming Small Files in Open Lakehouse Tables",
            "track": "ic",
            "topic": "data_engineering",
            "depth_level": 2,
            "title": "Fixing the Small-File Tax in Apache Iceberg & Delta Lakehouses",
            "caption": "Streaming ingestion creates thousands of tiny Parquet files per hour, killing query planning time and S3/R2 list calls. Here is how bin-packing, Z-Order / Liquid Clustering, and snapshot expiration keep lakehouse tables fast and cheap.",
            "tags": ["apache-iceberg", "lakehouse", "parquet", "compaction"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Eliminate the Small-File Tax",
                    "subheadline": "Practical Compaction & Clustering Patterns for Apache Iceberg and Delta Tables",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "Why Small Files Destroy Query Latency",
                    "bullets": [
                        "Micro-batch Kafka sinks emit hundreds of 2–8 MB Parquet files every hour.",
                        "Engines spend more time reading metadata manifests and opening object handles than scanning data.",
                        "Columnar compression degrades sharply when row groups hold too few records.",
                    ],
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "3-Part Maintenance Pipeline",
                    "bullets": [
                        "Bin-pack files to 256–512 MB target size on hot partitions every 2–6 hours.",
                        "Sort or cluster by high-selectivity filter keys (tenant_id, event_date) for min/max file pruning.",
                        "Expire old snapshots and remove orphan files weekly to cap storage bloat.",
                    ],
                    "code_snippet": "CALL catalog.system.rewrite_data_files(\n  table => 'prod.events',\n  strategy => 'sort',\n  options => map('target-file-size-bytes', '536870912')\n);",
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Production Guardrails",
                    "bullets": [
                        "Alert when average file size on a partition drops below 64 MB.",
                        "Run compaction asynchronously off the critical ingestion path to isolate SLAs.",
                        "Verify partition pruning ratio in query profiles after changing sort keys.",
                    ],
                },
            ],
        },
        {
            "source_url": "https://www.databricks.com/blog/lakehouse-compaction-best-practices",
            "source_title": "Databricks Engineering — Taming Small Files in Open Lakehouse Tables",
            "track": "leader",
            "topic": "data_engineering",
            "depth_level": 1,
            "title": "Why Unmaintained Lakehouse Tables Quietly Double Your Cloud Bill",
            "caption": "Open table formats like Iceberg and Delta unlock vendor freedom, but without automated table hygiene, compute bills and dashboard latency creep up month over month. Treat table maintenance as a first-class FinOps lever.",
            "tags": ["finops", "lakehouse", "data-platform", "cloud-cost"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "The Hidden Cost of Open Lakehouses",
                    "subheadline": "How Automated Table Maintenance Protects BI Speed and Cuts Compute Spend",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "The Silent Performance Decay",
                    "bullets": [
                        "Real-time ingestion fragments cloud storage into millions of tiny files over weeks.",
                        "Analysts see dashboards slow down 3x–5x even when total data volume barely grew.",
                        "Cloud compute scales out automatically to compensate—inflating monthly spend.",
                    ],
                    "callout": "Typical result: Automated compaction recovers 35%–60% of warehouse scan costs.",
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "Governance Without Friction",
                    "bullets": [
                        "Standardize automated compaction and 7–30 day snapshot retention across all Tier-1 tables.",
                        "Assign table-health owners just like service uptime owners in SRE.",
                        "Review storage-to-compute ratios monthly by business domain.",
                    ],
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Leadership Action Plan",
                    "bullets": [
                        "Ask data platform leads for top 10 tables by scan cost and average file size.",
                        "Mandate automated maintenance jobs as part of every new table's production checklist.",
                        "Track p95 BI query latency alongside monthly cloud spend.",
                    ],
                },
            ],
        },
        # 3. Hybrid RAG & Evaluation (ai_engineering, depth 2)
        {
            "source_url": "https://www.anthropic.com/engineering/contextual-retrieval",
            "source_title": "Anthropic Engineering — Contextual Retrieval & Hybrid RAG",
            "track": "ic",
            "topic": "ai_engineering",
            "depth_level": 2,
            "title": "Hybrid Retrieval + Contextual Chunks: Cutting RAG Retrieval Failures by 49%",
            "caption": "Pure dense vector search misses exact SKUs, error codes, and acronyms, while naive chunking strips document context. Combining contextual chunk headers, BM25 + vector Reciprocal Rank Fusion, and a cross-encoder reranker dramatically improves recall.",
            "tags": ["rag", "hybrid-search", "reranking", "retrieval"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Fixing Broken RAG Retrieval",
                    "subheadline": "Contextual Embeddings + BM25 Hybrid Search + Reranking in Production",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "Where Naive Vector RAG Fails",
                    "bullets": [
                        "A chunk saying 'Revenue rose 3% over Q2' loses company name and year once split.",
                        "Dense embeddings struggle with exact IDs, SQL flags, and rare domain acronyms.",
                        "Top-5 retrieval without reranking feeds noisy context that triggers LLM hallucinations.",
                    ],
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "The 3-Stage Retrieval Stack",
                    "bullets": [
                        "Prepend a concise 1–2 sentence document context header to each chunk before indexing.",
                        "Retrieve top-50 from Dense Vector + top-50 from BM25, merged via Reciprocal Rank Fusion (RRF).",
                        "Score the merged top-40 with a lightweight cross-encoder reranker and pass top-8 to the LLM.",
                    ],
                    "code_snippet": "rrf_score(doc) = 1/(60 + rank_vec) + 1/(60 + rank_bm25)\ntop_docs = reranker.score(query, rrf_top_40)[:8]",
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Measure Before Prompt-Tweaking",
                    "bullets": [
                        "Track Recall@10 and MRR separately from final LLM answer faithfulness.",
                        "80% of 'hallucination' bugs originate from missing the right chunk in retrieval.",
                        "Use prompt caching when generating contextual headers to cut indexing cost by 80%+.",
                    ],
                },
            ],
        },
        {
            "source_url": "https://www.anthropic.com/engineering/contextual-retrieval",
            "source_title": "Anthropic Engineering — Contextual Retrieval & Hybrid RAG",
            "track": "leader",
            "topic": "ai_engineering",
            "depth_level": 2,
            "title": "Why Enterprise AI Copilots Fail Trust Audits — And How Hybrid RAG Fixes It",
            "caption": "Most enterprise RAG pilots stall between demo and production because answers miss critical policy clauses or product IDs. Investing in retrieval evaluation and hybrid search delivers far greater trust gains than swapping to a pricier LLM.",
            "tags": ["enterprise-ai", "rag-strategy", "ai-quality", "trust"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Why AI Copilots Lose User Trust",
                    "subheadline": "The Retrieval Gap Holding Back Enterprise Knowledge Assistants",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "Diagnosing Pilot Stagnation",
                    "bullets": [
                        "Teams routinely blame the LLM and switch vendors when the real bug is poor document retrieval.",
                        "Exact policy numbers, SKU codes, and legal exceptions are frequently missed by basic vector search.",
                        "Without a golden evaluation set, teams ship blind prompt changes that regress old queries.",
                    ],
                    "callout": "Benchmark: Contextual hybrid retrieval + reranking cuts top-20 retrieval failures by up to 67%.",
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "Where to Allocate Budget",
                    "bullets": [
                        "Fund a 200-question SME golden dataset before scaling rollout across departments.",
                        "Prioritize data freshness pipelines and access-control sync over custom model training.",
                        "Require citation click-through rate and groundedness scores on launch dashboards.",
                    ],
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Executive Launch Gate",
                    "bullets": [
                        "Demand separate retrieval recall and answer accuracy metrics before GA sign-off.",
                        "Adopt hybrid keyword + semantic search as the organizational default.",
                        "Pair every AI assistant with one-click source verification for end users.",
                    ],
                },
            ],
        },
        # 4. Feature Stores & Point-in-Time Joins (ml_ds, depth 2)
        {
            "source_url": "https://www.uber.com/blog/michelangelo-machine-learning-platform/",
            "source_title": "Uber Engineering — Eliminating Training-Serving Skew with Feature Platforms",
            "track": "ic",
            "topic": "ml_ds",
            "depth_level": 2,
            "title": "Eliminating Training-Serving Skew with Point-in-Time Correct Feature Joins",
            "caption": "An ML model with 0.94 offline AUC that collapses in production almost always suffers from temporal data leakage or offline/online transform drift. Point-in-time ASOF joins and unified feature definitions close both gaps permanently.",
            "tags": ["feature-store", "mlops", "data-leakage", "asof-join"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Stop Silent Training-Serving Skew",
                    "subheadline": "Point-in-Time Joins and Feature Parity Patterns for Production ML Systems",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "Two Classic Silent Model Killers",
                    "bullets": [
                        "Label leakage: joining training rows against the latest user table leaks future outcomes.",
                        "Code skew: Pandas offline transforms subtly diverge from Java/Go online feature code.",
                        "Null handling & timezone drift corrupt live inference vectors without throwing errors.",
                    ],
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "Point-in-Time ASOF Join Pattern",
                    "bullets": [
                        "Every feature row carries an immutable event_timestamp and created_timestamp.",
                        "Training generation joins the latest feature value strictly <= label_timestamp.",
                        "Log live inference feature snapshots directly to the lakehouse to audit skew daily.",
                    ],
                    "code_snippet": "SELECT l.entity_id, l.label, f.rolling_7d_spend\nFROM labels l\nASOF JOIN user_features f\n  ON l.entity_id = f.entity_id\n AND f.event_ts <= l.label_ts;",
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "MLOps Hardening Steps",
                    "bullets": [
                        "Compare offline-computed vs online-logged feature distributions on a 1% traffic sample.",
                        "Version every feature transformation alongside the model artifact.",
                        "Add automated PSI (Population Stability Index) alerts on top 10 SHAP features.",
                    ],
                },
            ],
        },
        {
            "source_url": "https://www.uber.com/blog/michelangelo-machine-learning-platform/",
            "source_title": "Uber Engineering — Eliminating Training-Serving Skew with Feature Platforms",
            "track": "leader",
            "topic": "ml_ds",
            "depth_level": 2,
            "title": "Why 70% of ML Delays Happen Before Modeling — And When a Feature Store Pays Off",
            "caption": "Data scientists spend months rebuilding the same customer, fraud, and churn features across isolated pipelines. Knowing when to adopt a lightweight feature registry vs a full real-time feature store prevents over-engineering while accelerating time-to-production.",
            "tags": ["ml-platform", "build-vs-buy", "mlops", "team-velocity"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Accelerating ML From Months to Weeks",
                    "subheadline": "When Reusable Feature Platforms Deliver ROI — And When They Are Overkill",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "The Duplicated Feature Tax",
                    "bullets": [
                        "Multiple teams re-implement '30-day active spend' with subtly different definitions.",
                        "Handing notebooks from Data Science to Engineering adds 6–12 weeks of rewrite latency.",
                        "Online/offline mismatches silently erode conversion lift weeks after launch.",
                    ],
                    "callout": "Maturity rule: Invest in a shared feature platform once you operate 5+ live real-time models.",
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "Staged Adoption Path",
                    "bullets": [
                        "Stage 1 (1–4 models): Versioned SQL/dbt feature tables + Redis/Dynamo cache.",
                        "Stage 2 (5–15 models): Unified feature registry (Feast/Tecton/Databricks) with point-in-time joins.",
                        "Stage 3 (15+ models): Streaming feature pipelines + automated drift monitoring.",
                    ],
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Org Alignment Checklist",
                    "bullets": [
                        "Measure model cycle time from approved hypothesis to production A/B test.",
                        "Reward feature reuse across squads, not just brand-new model architectures.",
                        "Require live feature logging on every revenue-critical ML endpoint.",
                    ],
                },
            ],
        },
        # 5. Consistent Hashing & Distributed Rate Limiting (system_design, depth 2)
        {
            "source_url": "https://blog.cloudflare.com/counting-things-a-lot-of-different-things/",
            "source_title": "Cloudflare Engineering — Global Rate Limiting & Consistent Hashing at Scale",
            "track": "ic",
            "topic": "system_design",
            "depth_level": 2,
            "title": "Distributed Rate Limiting: Sliding Window Counters & Consistent Hashing",
            "caption": "Naive fixed-window counters allow 2x traffic bursts at minute boundaries, while exact sliding logs burn Redis RAM. Combining sliding-window approximation in atomic Lua scripts with consistent hashing scales cleanly to millions of RPS.",
            "tags": ["system-design", "rate-limiting", "redis", "distributed-systems"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Rate Limiting at 10M RPS",
                    "subheadline": "Sliding Window Approximation, Atomic Lua Scripts, and Fail-Open Resilience",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "Comparing Rate Limit Algorithms",
                    "bullets": [
                        "Fixed Window: O(1) memory, but vulnerable to 2x edge-burst spikes across boundaries.",
                        "Sliding Log: Exact accuracy, but stores every timestamp—expensive at high RPS.",
                        "Sliding Window Counter: Blends previous + current bucket linearly using only 2 integers.",
                    ],
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "Scaling Across Shards Safely",
                    "bullets": [
                        "Route keys via consistent hashing with virtual nodes to avoid thundering-herd rebalances.",
                        "Execute increment + TTL check in a single Redis Lua script to eliminate race conditions.",
                        "Add local in-memory L1 token buckets on edge gateways to absorb DDoS before hitting Redis.",
                    ],
                    "code_snippet": "weight = (window_ms - elapsed_ms) / window_ms\nest_count = prev_count * weight + curr_count\nallow = est_count <= limit",
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Resilience Best Practices",
                    "bullets": [
                        "Decide explicitly: fail-open for core UX endpoints, fail-closed for billing/auth abuse.",
                        "Return standard Retry-After and X-RateLimit-Remaining headers to well-behaved clients.",
                        "Monitor hot-key skew so a single abusive tenant never saturates a shared shard.",
                    ],
                },
            ],
        },
        {
            "source_url": "https://blog.cloudflare.com/counting-things-a-lot-of-different-things/",
            "source_title": "Cloudflare Engineering — Global Rate Limiting & Consistent Hashing at Scale",
            "track": "leader",
            "topic": "system_design",
            "depth_level": 1,
            "title": "Protecting Revenue and Uptime With Tiered API Rate-Limiting Strategy",
            "caption": "Rate limiting isn't just a DDoS defense—it's a product reliability and monetization guardrail. Designing clear tier quotas, burst allowances, and graceful degradation prevents a single noisy enterprise customer from taking down your entire platform.",
            "tags": ["reliability", "api-strategy", "sla", "platform-engineering"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "API Reliability Starts at the Edge",
                    "subheadline": "Turning Rate Limiting Into a Platform Resilience and Monetization Lever",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "Why Noisy Neighbors Break SLAs",
                    "bullets": [
                        "A single misconfigured client retry loop can exhaust downstream database connections in seconds.",
                        "Without tenant isolation, free-tier traffic spikes degrade paid enterprise latency.",
                        "LLM & AI APIs amplify risk because unbounded requests translate directly into runaway GPU bills.",
                    ],
                    "callout": "Design principle: Isolate abusive or bursty tenants at the gateway before requests touch compute.",
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "Aligning Quotas With Business Tiers",
                    "bullets": [
                        "Expose transparent quota headers and usage dashboards so enterprise clients self-manage bursts.",
                        "Separate cost-heavy AI endpoints from lightweight read endpoints with independent budgets.",
                        "Define clear fail-open vs fail-closed policies with Security and Product before incidents occur.",
                    ],
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Architecture Review Prompts",
                    "bullets": [
                        "Verify every external and AI-backed API enforces per-tenant rate and spend caps.",
                        "Test rate-limiter failover during quarterly game days.",
                        "Treat 429 spike trends as early upsell signals for fast-growing customer accounts.",
                    ],
                },
            ],
        },
        # 6. FlashAttention-3 & GPU Kernel Efficiency (applied_ai_research, depth 3)
        {
            "source_url": "https://arxiv.org/abs/2407.08608",
            "source_title": "FlashAttention-3: Fast and Accurate Attention with Asynchrony and Low-Precision",
            "track": "ic",
            "topic": "applied_ai_research",
            "depth_level": 3,
            "title": "FlashAttention-3: Exploiting Hopper Asynchrony & FP8 for 75% GPU Utilization",
            "caption": "FlashAttention-2 left Hopper H100 hardware underutilized because matmul and softmax executed synchronously. FlashAttention-3 overlaps TMA async memory copies, warp-specialized WGMMA tensor ops, and incoherent FP8 quantization to reach ~740 TFLOPS.",
            "tags": ["flashattention", "cuda", "fp8", "transformers"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Inside FlashAttention-3",
                    "subheadline": "How Warp Specialization, Async TMA, and FP8 Unlock Hopper H100 Throughput",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "Why FlashAttention-2 Underused H100s",
                    "bullets": [
                        "FA-2 achieved ~35% theoretical peak on H100 compared to ~70% on A100.",
                        "Non-matmul softmax exponentials stalled Tensor Core pipelines synchronously.",
                        "Standard FP8 quantization suffered high numerical error from attention outlier channels.",
                    ],
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "Three Hardware-Aware Breakthroughs",
                    "bullets": [
                        "Producer-Consumer Warp Specialization: dedicated warps prefetch Q/K/V via TMA while others run WGMMA.",
                        "Ping-Pong Scheduling: overlaps softmax of tile N with GEMM of tile N+1.",
                        "Block quantization + Hadamard incoherent processing slashes FP8 error by 2.6x.",
                    ],
                    "callout": "Result: 1.5x–2.0x faster FP16 attention (~740 TFLOPS) and up to 1.2 PFLOPS in FP8.",
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Takeaways for AI Infra Engineers",
                    "bullets": [
                        "Hardware co-design now dominates long-context scaling (32k–128k+ tokens).",
                        "Upgrade PyTorch / vLLM / SGLang kernels when moving from A100 to H100/B200 clusters.",
                        "Validate FP8 accuracy on long-context needle benchmarks before flipping serving flags.",
                    ],
                },
            ],
        },
        {
            "source_url": "https://arxiv.org/abs/2407.08608",
            "source_title": "FlashAttention-3: Fast and Accurate Attention with Asynchrony and Low-Precision",
            "track": "leader",
            "topic": "applied_ai_research",
            "depth_level": 2,
            "title": "Why Software Kernel Upgrades Beat Buying More GPUs for Long-Context AI",
            "caption": "Many organizations upgrade to H100 GPUs yet still run older attention kernels designed for previous-generation hardware—leaving half their paid compute idle. Kernel advances like FlashAttention-3 turn long-context AI workloads from cost-prohibitive into viable.",
            "tags": ["gpu-roi", "ai-infrastructure", "long-context", "compute-strategy"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Unlocking Idle GPU Capacity",
                    "subheadline": "Why Modern Attention Kernels Matter More Than Raw Hardware Spend",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "The Hardware-Software Gap",
                    "bullets": [
                        "Moving to next-gen GPUs without updating serving kernels often yields only a fraction of rated speedups.",
                        "Long-context features (full codebases, 100-page contracts) scale quadratically in naive attention.",
                        "FlashAttention-3 + FP8 unlocks nearly 2x throughput on the exact same H100 nodes.",
                    ],
                    "callout": "Strategic takeaway: Software stack hygiene can defer millions in GPU cluster expansion.",
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "What This Enables for Product Teams",
                    "bullets": [
                        "Makes full-document analysis and multi-file code review fast enough for interactive workflows.",
                        "Reduces fine-tuning wall-clock time on long-sequence enterprise datasets.",
                        "Keeps self-hosted economics competitive with commercial token APIs.",
                    ],
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Quarterly Infra Audit",
                    "bullets": [
                        "Review GPU MFU (Model FLOPs Utilization) before approving new reserved-instance commitments.",
                        "Schedule quarterly runtime upgrades across vLLM, TensorRT-LLM, and PyTorch.",
                        "Benchmark FP8 serving quality against FP16 baselines on domain-specific evals.",
                    ],
                },
            ],
        },
        # 7. vLLM PagedAttention (ai_engineering, depth 3)
        {
            "source_url": "https://arxiv.org/abs/2309.06180",
            "source_title": "Efficient Memory Management for Large Language Model Serving with PagedAttention",
            "track": "ic",
            "topic": "ai_engineering",
            "depth_level": 3,
            "title": "PagedAttention & Continuous Batching: Virtual Memory for LLM KV Caches",
            "caption": "Static KV-cache pre-allocation wastes 60%–80% of GPU VRAM on fragmentation and reserved unused tokens. PagedAttention adapts OS virtual memory paging to KV blocks, enabling near-zero waste, prefix caching, and 2x–4x higher serving throughput.",
            "tags": ["vllm", "pagedattention", "kv-cache", "llm-serving"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Virtual Memory for LLMs",
                    "subheadline": "How PagedAttention Eliminates 60%+ KV-Cache Fragmentation in vLLM",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "The KV-Cache Memory Crisis",
                    "bullets": [
                        "Each active request stores growing Key/Value tensors across every attention layer.",
                        "Contiguous pre-allocation for max_seq_len wastes up to 75% of precious HBM.",
                        "Memory limits cap max concurrent batch size, starving Tensor Cores of work.",
                    ],
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "OS Paging Meets Transformer Serving",
                    "bullets": [
                        "Split KV cache into fixed-size blocks (e.g., 16 tokens) stored non-contiguously in VRAM.",
                        "A lightweight Block Table maps logical token positions to physical GPU blocks on demand.",
                        "Shared system prompts and beam search reuse physical blocks via copy-on-write!",
                    ],
                    "callout": "Pair with Continuous Batching + Prefix Caching for 3x–5x throughput on multi-turn chat.",
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Serving Optimization Checklist",
                    "bullets": [
                        "Put static instructions and few-shot examples first in prompts to maximize prefix cache hits.",
                        "Tune gpu_memory_utilization (0.88–0.92) and max_num_batched_tokens via load tests.",
                        "Monitor KV-cache saturation % and preemption rate—preemptions signal imminent p99 spikes.",
                    ],
                },
            ],
        },
        {
            "source_url": "https://arxiv.org/abs/2309.06180",
            "source_title": "Efficient Memory Management for Large Language Model Serving with PagedAttention",
            "track": "leader",
            "topic": "ai_engineering",
            "depth_level": 1,
            "title": "Prompt Caching & Modern Serving Engines: Slashing Enterprise LLM Costs by 60%",
            "caption": "As AI features scale from pilots to thousands of daily active users, inference bills quickly outpace training budgets. Adopting modern serving architectures with prefix caching lets teams serve 3x more users on the same GPU footprint.",
            "tags": ["unit-economics", "llm-serving", "prompt-caching", "ai-ops"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Mastering AI Unit Economics",
                    "subheadline": "How Prefix Caching & Modern Serving Cut Per-User LLM Costs Dramatically",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "Where Inference Spend Leaks",
                    "bullets": [
                        "Multi-turn agents resend the same system prompt and tool schemas dozens of times per session.",
                        "Naive model deployments waste over half of GPU memory reserving unused capacity.",
                        "Poor batching forces teams to over-provision GPUs for peak traffic windows.",
                    ],
                    "callout": "FinOps win: Prefix caching + continuous batching routinely cuts inference cost per 1M tokens by 50%–75%.",
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "Build vs API Decision Lens",
                    "bullets": [
                        "Use managed APIs with native prompt caching while traffic is spiky or under ~500M tokens/day.",
                        "Self-host open-weights on vLLM/SGLang when predictable volume, data residency, or custom latency SLAs dominate.",
                        "Track gross margin per AI-enabled workflow monthly.",
                    ],
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Immediate Cost Levers",
                    "bullets": [
                        "Audit top 5 LLM features for cache hit rate on repeated system prompts.",
                        "Route simple classification/extraction tasks to compact models instead of flagship endpoints.",
                        "Set per-feature token budgets and anomaly alerts in production observability.",
                    ],
                },
            ],
        },
        # 8. Kafka Tiered Storage (data_engineering, depth 3)
        {
            "source_url": "https://netflixtechblog.com/kafka-tiered-storage-architecture",
            "source_title": "Netflix TechBlog — Decoupling Compute & Storage with Kafka Tiered Storage",
            "track": "ic",
            "topic": "data_engineering",
            "depth_level": 3,
            "title": "Kafka Tiered Storage: Infinite Retention Without Broker Disk Bloat",
            "caption": "Classic Kafka ties retention directly to broker EBS volumes, making 30-day replays expensive and broker recovery painfully slow. KIP-405 Tiered Storage offloads closed log segments to S3/GCS/R2 while keeping hot tail reads in page cache.",
            "tags": ["kafka", "streaming", "tiered-storage", "event-driven"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Decoupling Kafka Storage & Compute",
                    "subheadline": "How KIP-405 Tiered Storage Enables Cheap Long-Term Replay & Fast Recovery",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "The Pain of Classic Broker Retention",
                    "bullets": [
                        "Storing 30 days of events across 3x replicated NVMe/EBS volumes explodes infrastructure cost.",
                        "Replacing a failed broker triggers massive inter-broker partition replication storms.",
                        "Backfill consumers reading cold offsets evict hot real-time data from OS page cache.",
                    ],
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "Two-Tier Segment Architecture",
                    "bullets": [
                        "Active & recent segments stay on local disk (e.g., 4–24 hours) for sub-10ms tailing reads.",
                        "Closed segments asynchronously ship to object storage (S3/R2/GCS) with remote index metadata.",
                        "Broker replacement only replays the tiny local window—cutting recovery from hours to minutes.",
                    ],
                    "code_snippet": "remote.storage.enable=true\nlocal.retention.ms=14400000      # 4h local NVMe\nretention.ms=2592000000          # 30d object store",
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Operational Watchouts",
                    "bullets": [
                        "Isolate historical backfill consumer groups with fetch quotas so remote reads don't saturate NICs.",
                        "Use compression (zstd/lz4) end-to-end to minimize object store PUT/GET volume.",
                        "Validate disaster recovery drills against remote segment metadata topics.",
                    ],
                },
            ],
        },
        {
            "source_url": "https://netflixtechblog.com/kafka-tiered-storage-architecture",
            "source_title": "Netflix TechBlog — Decoupling Compute & Storage with Kafka Tiered Storage",
            "track": "leader",
            "topic": "data_engineering",
            "depth_level": 2,
            "title": "Event Streaming Economics: Cutting Kafka Infrastructure Spend by 50%+",
            "caption": "Streaming backbones often grow into one of the most expensive line items on an engineering cloud bill because teams pay premium SSD rates just to keep replay history. Tiered storage aligns storage cost with access frequency while improving incident resilience.",
            "tags": ["streaming-roi", "kafka", "resilience", "finops"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Re-Architecting Streaming Costs",
                    "subheadline": "Why Tiered Storage Turns Kafka From a Storage Bottleneck Into an Elastic Backbone",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "The Infrastructure Anti-Pattern",
                    "bullets": [
                        "Paying for 3x replicated high-IOPS SSDs to hold 14–30 days of rarely read audit events.",
                        "Slow cluster scaling blocks product launches during seasonal traffic surges.",
                        "Data teams duplicate Kafka topics into separate S3 buckets just to enable ML backfills.",
                    ],
                    "callout": "Outcome: 40%–65% lower streaming storage costs + 10x faster cluster rebalancing.",
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "Business Capabilities Unlocked",
                    "bullets": [
                        "Re-train ML models or rebuild new microservices directly from months of production events.",
                        "Faster incident recovery when downstream consumers need to rewind after a bad deploy.",
                        "Eliminate fragile custom archival scripts between streaming and data lakes.",
                    ],
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Platform Roadmap Check",
                    "bullets": [
                        "Audit Kafka clusters where disk utilization—not CPU—is driving broker count.",
                        "Pilot tiered storage on your highest-volume clickstream or telemetry topics first.",
                        "Consolidate duplicate raw-event replay pipelines where tiered Kafka suffices.",
                    ],
                },
            ],
        },
        # 9. Zero-Downtime Postgres Partitioning (system_design, depth 3)
        {
            "source_url": "https://aws.amazon.com/blogs/database/postgresql-partitioning-zero-downtime/",
            "source_title": "AWS Architecture Blog — Zero-Downtime Table Partitioning in PostgreSQL",
            "track": "ic",
            "topic": "system_design",
            "depth_level": 3,
            "title": "Zero-Downtime PostgreSQL Partitioning for 1B+ Row Event Tables",
            "caption": "Once an append-only Postgres table crosses hundreds of gigabytes, B-tree indexes spill out of RAM and VACUUM falls behind. Here is the expand-and-contract playbook to migrate to declarative range partitions without taking downtime.",
            "tags": ["postgresql", "partitioning", "databases", "zero-downtime"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Partitioning 1B-Row Postgres Tables",
                    "subheadline": "A Zero-Downtime Expand-and-Contract Playbook for High-Write Workloads",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "Signs Your Table Outgrew Single Storage",
                    "bullets": [
                        "Active B-tree indexes exceed shared_buffers, spiking random disk I/O.",
                        "Autovacuum runs for hours and risks transaction ID wraparound alerts.",
                        "Deleting 90-day-old rows causes massive table bloat instead of instant DROP PARTITION.",
                    ],
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "Zero-Downtime Migration Steps",
                    "bullets": [
                        "Create a new partitioned parent table + monthly child partitions (pg_partman).",
                        "Dual-write new rows via logical replication or trigger, then backfill historical chunks in batches.",
                        "Verify row checksums and perform a sub-second transactional RENAME swap under a short lock_timeout.",
                    ],
                    "code_snippet": "SET lock_timeout = '2s';\nBEGIN;\n  ALTER TABLE events RENAME TO events_old;\n  ALTER TABLE events_part RENAME TO events;\nCOMMIT;",
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Design Rules to Remember",
                    "bullets": [
                        "Always include the partition key (e.g., created_at) in your primary key and hot queries.",
                        "Always pre-create future partitions and monitor pg_partman cron health.",
                        "DROP TABLE old_partition reclaims disk space in milliseconds with zero vacuum overhead.",
                    ],
                },
            ],
        },
        {
            "source_url": "https://aws.amazon.com/blogs/database/postgresql-partitioning-zero-downtime/",
            "source_title": "AWS Architecture Blog — Zero-Downtime Table Partitioning in PostgreSQL",
            "track": "leader",
            "topic": "system_design",
            "depth_level": 1,
            "title": "Scaling PostgreSQL Past 100M Users Before Prematurely Migrating to NoSQL",
            "caption": "When primary databases slow down, teams often propose costly 9-month NoSQL rewrites. In most cases, disciplined PostgreSQL partitioning, read replicas, and connection pooling extend runway by years at a fraction of the engineering risk.",
            "tags": ["database-strategy", "postgresql", "tech-debt", "scaling"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Don't Rewrite Your Database Too Early",
                    "subheadline": "How Boring PostgreSQL Scaling Patterns Save Quarters of Roadmap Velocity",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "The Premature Rewrite Trap",
                    "bullets": [
                        "Migrating core transactional data to a new database engine often freezes product delivery for 2–3 quarters.",
                        "Distributed NoSQL shifts complexity into application code: eventual consistency, joins, and backups.",
                        "90% of Postgres bottlenecks stem from unpartitioned event logs, missing indexes, or connection storms.",
                    ],
                    "callout": "Rule of thumb: Exhaust partitioning, PgBouncer, and read replicas before introducing a second operational DB.",
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "When a Second Store Actually Makes Sense",
                    "bullets": [
                        "Write throughput persistently exceeds single-primary vertical limits even after partitioning.",
                        "Dedicated OLAP analytics (BigQuery/ClickHouse) should be offloaded early from OLTP.",
                        "Keep transactions, vectors (pgvector), and metadata consolidated while under ~5 TB.",
                    ],
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "CTO Architecture Checklist",
                    "bullets": [
                        "Require a root-cause profiling report before approving any new database technology.",
                        "Schedule proactive table partitioning once append-only tables cross 50 GB.",
                        "Keep operational simplicity as a core competitive advantage for lean teams.",
                    ],
                },
            ],
        },
        # 10. Fine-Tuning vs Prompting & Distillation (ml_ds, depth 1)
        {
            "source_url": "https://openai.com/index/model-distillation-and-fine-tuning/",
            "source_title": "OpenAI — Prompt Engineering, RAG, and Model Distillation Playbook",
            "track": "ic",
            "topic": "ml_ds",
            "depth_level": 1,
            "title": "Prompting vs RAG vs Fine-Tuning: A Clear Decision Matrix for Engineers",
            "caption": "Fine-tuning is frequently misused to inject dynamic facts when RAG is the right tool—and underused when distilling a slow frontier prompt into a fast, cheap compact model. Here is the clean mental model.",
            "tags": ["fine-tuning", "distillation", "prompt-engineering", "llm-ops"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Prompt, RAG, or Fine-Tune?",
                    "subheadline": "A Practical Engineering Decision Matrix for Choosing the Right LLM Lever",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "Match the Tool to the Failure Mode",
                    "bullets": [
                        "Missing private or fresh facts? Use RAG—fine-tuning is terrible for mutable knowledge.",
                        "Inconsistent output format, tone, or domain reasoning? Use Few-Shot Prompting, then Fine-Tuning.",
                        "High quality but too slow/expensive? Distill frontier outputs into a compact 8B/Flash model.",
                    ],
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "The Distillation Flywheel",
                    "bullets": [
                        "Start in production with a frontier teacher model + strong eval harness.",
                        "Log 2,000–10,000 high-confidence teacher inputs/outputs verified by evals.",
                        "LoRA/SFT a compact student model to match 97%+ teacher quality at 10x lower cost.",
                    ],
                    "callout": "Golden rule: Never fine-tune before you have an automated offline eval suite.",
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Start Simple, Iterate With Data",
                    "bullets": [
                        "Ship v1 with structured prompts + RAG in days, not months.",
                        "Collect real production edge cases—synthetic data alone misses user messiness.",
                        "Re-benchmark distilled models whenever new base models release.",
                    ],
                },
            ],
        },
        {
            "source_url": "https://openai.com/index/model-distillation-and-fine-tuning/",
            "source_title": "OpenAI — Prompt Engineering, RAG, and Model Distillation Playbook",
            "track": "leader",
            "topic": "ml_ds",
            "depth_level": 1,
            "title": "Model Distillation: Turning Expensive AI Prototypes Into High-Margin Features",
            "caption": "Shipping v1 on a flagship frontier model validates customer demand quickly, but scaling it to millions of requests can crush gross margins. Model distillation gives leaders a repeatable path to 80%+ cost reduction without sacrificing product quality.",
            "tags": ["ai-strategy", "distillation", "gross-margin", "product-ai"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "From AI Prototype to High-Margin Scale",
                    "subheadline": "Using Model Distillation to Cut Production AI Spend by 5x–10x",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "The Two-Phase AI Product Lifecycle",
                    "bullets": [
                        "Phase 1 (Validate): Launch fast with flagship models to prove user value and capture real traces.",
                        "Phase 2 (Optimize): Distill proven high-volume workflows into compact, specialized models.",
                        "Skipping Phase 1 risks spending months training a custom model nobody uses.",
                    ],
                    "callout": "Margin impact: Distilled task-specific models commonly run 5x faster at 1/10th the token cost.",
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "Defensible Data Advantage",
                    "bullets": [
                        "Your proprietary user corrections and curated evaluation datasets are the true moat.",
                        "Avoid locking into bespoke pre-training when distillation on open or hosted models suffices.",
                        "Treat eval datasets as core IP with clear ownership and versioning.",
                    ],
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Leadership Playbook",
                    "bullets": [
                        "Approve flagship API usage during discovery—don't prematurely optimize pennies.",
                        "Trigger a distillation sprint once any single workflow exceeds $10k/month in token spend.",
                        "Measure AI ROI on unit margin + customer retention, not model parameter count.",
                    ],
                },
            ],
        },
        # 11. Multi-Agent Orchestration & Guardrails (applied_ai_research, depth 2)
        {
            "source_url": "https://www.anthropic.com/research/building-effective-agents",
            "source_title": "Anthropic Research — Building Effective AI Agents & Workflows",
            "track": "ic",
            "topic": "applied_ai_research",
            "depth_level": 2,
            "title": "Composable Workflows vs Autonomous Agents: When to Bound the Loop",
            "caption": "Unconstrained multi-agent loops burn tokens, drift off-task, and fail unpredictably in production. Start with deterministic composable patterns—routing, parallelization, and evaluator-optimizer loops—and reserve open-ended agency for genuinely ambiguous tasks.",
            "tags": ["ai-agents", "workflows", "guardrails", "structured-output"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Building Reliable AI Agents",
                    "subheadline": "Why Composable Workflows Beat Unconstrained Multi-Agent Swarms in Production",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "The 5 Core Composable Patterns",
                    "bullets": [
                        "Prompt Chaining: sequential steps with programmatic schema gates between calls.",
                        "Routing: classify intent once, then dispatch to specialized prompts or tools.",
                        "Evaluator-Optimizer: one LLM drafts, a separate rubric-driven critic verifies before release.",
                    ],
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "Hardening Autonomous Tool Loops",
                    "bullets": [
                        "Enforce strict JSON schemas on every tool input and validate side-effecting calls.",
                        "Cap max_steps, max_tokens, and wall-clock budgets per run to prevent runaway loops.",
                        "Write tool descriptions like API docs for a junior engineer—include edge cases and examples.",
                    ],
                    "code_snippet": "for step in range(MAX_STEPS):\n  action = llm.plan(state, tools, schema=ToolCall)\n  if action.is_final: return verify(action.output)\n  state.append(execute_sandboxed(action))",
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Agent Engineering Principles",
                    "bullets": [
                        "Reach for the simplest workflow that solves the problem before adding autonomy.",
                        "Log full tool-call traces so every failure is replayable in offline unit tests.",
                        "Require human-in-the-loop approval for irreversible mutations (deletes, emails, payments).",
                    ],
                },
            ],
        },
        {
            "source_url": "https://www.anthropic.com/research/building-effective-agents",
            "source_title": "Anthropic Research — Building Effective AI Agents & Workflows",
            "track": "leader",
            "topic": "applied_ai_research",
            "depth_level": 3,
            "title": "Governing Enterprise AI Agents: Autonomy Levels, Blast Radius, and Auditability",
            "caption": "Moving from chat assistants to action-taking AI agents changes your risk profile from 'bad text' to 'bad actions'. A tiered autonomy framework lets organizations ship high-value automation safely without getting stuck in compliance paralysis.",
            "tags": ["ai-governance", "agents", "enterprise-risk", "compliance"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Governing Action-Taking AI Agents",
                    "subheadline": "A Practical Autonomy & Risk Framework for Enterprise Engineering Leaders",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "Define 3 Tiers of Agent Autonomy",
                    "bullets": [
                        "Tier 1 (Read & Draft): Agent gathers context and drafts PRs/emails; human clicks submit.",
                        "Tier 2 (Bounded Action): Agent executes reversible actions within strict spend/scope limits.",
                        "Tier 3 (Autonomous): Full execution only after 99%+ eval accuracy and rollback automation.",
                    ],
                    "callout": "Governance rule: Permissions should belong to the invoking user—never grant agents blanket admin tokens.",
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "Non-Negotiable Production Controls",
                    "bullets": [
                        "Immutable audit trail recording every prompt, retrieved document, and tool invocation.",
                        "Deterministic policy engine (not just prompts) enforcing PII redaction and spend caps.",
                        "Kill switches per agent capability to pause faulty automation in seconds.",
                    ],
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "90-Day Agent Rollout Plan",
                    "bullets": [
                        "Start in Tier 1 across high-volume internal workflows (support triage, data ops).",
                        "Promote to Tier 2 only with live shadow-mode metrics proving human-level accuracy.",
                        "Partner Legal, Security, and Platform teams early on a single reusable agent gateway.",
                    ],
                },
            ],
        },
        # 12. Modern Data Quality & Data Contracts (data_engineering, depth 1)
        {
            "source_url": "https://www.databricks.com/blog/data-contracts-modern-data-stack",
            "source_title": "Modern Data Engineering — Shifting Data Quality Left With Data Contracts",
            "track": "ic",
            "topic": "data_engineering",
            "depth_level": 1,
            "title": "Data Contracts 101: Stopping Upstream Schema Breaks Before Pipelines Crash",
            "caption": "Downstream analytics and ML pipelines shouldn't discover an upstream column rename at 3 AM via PagerDuty. Schema registries, CI contract checks, and dead-letter quarantine tables shift data quality left to the producer boundary.",
            "tags": ["data-contracts", "data-quality", "dbt", "schema-evolution"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Shift Data Quality Left",
                    "subheadline": "How Data Contracts Stop Silent Upstream Schema Breakages in Production",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "Why Downstream Tests Aren't Enough",
                    "bullets": [
                        "App teams rename or repurpose a JSON field without knowing 14 ML models depend on it.",
                        "Downstream dbt tests only catch the breakage hours later after dashboards are already stale.",
                        "Silent semantic shifts (cents -> dollars) pass type checks yet corrupt revenue metrics.",
                    ],
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "Anatomy of a Working Data Contract",
                    "bullets": [
                        "Versioned schema (Protobuf / Avro / JSON Schema) validated directly in producer CI.",
                        "Explicit freshness SLA, nullability bounds, and semantic field definitions.",
                        "Quarantine/DLQ routing for malformed rows so valid records keep flowing uninterrupted.",
                    ],
                    "code_snippet": "contract: orders.v2\nowner: checkout-team\nsla_freshness_mins: 15\nfields:\n  amount_cents: { type: int64, min: 0, nullable: false }",
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Pragmatic Adoption Tips",
                    "bullets": [
                        "Start with your top 5 business-critical tables (orders, users, billing) — not everything.",
                        "Automate schema diff checks in GitHub PRs so contracts don't become stale wiki pages.",
                        "Pair every contract with an explicit owner Slack channel and deprecation window.",
                    ],
                },
            ],
        },
        {
            "source_url": "https://www.databricks.com/blog/data-contracts-modern-data-stack",
            "source_title": "Modern Data Engineering — Shifting Data Quality Left With Data Contracts",
            "track": "leader",
            "topic": "data_engineering",
            "depth_level": 3,
            "title": "Fixing Broken Executive Dashboards: Making Data Reliability a Shared Engineering SLA",
            "caption": "When leadership stops trusting weekly KPI dashboards, the root cause is rarely BI tooling—it's organizational disconnect between software producers and data consumers. Data contracts establish clear ownership and cut firefighting time dramatically.",
            "tags": ["data-governance", "data-reliability", "org-design", "kpis"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Restoring Trust in Company Data",
                    "subheadline": "Turning Data Reliability Into a Shared Software & Analytics Contract",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "The Organizational Root Cause",
                    "bullets": [
                        "Product engineers own API uptime SLAs, yet emit analytics events as an unowned side effect.",
                        "Data teams spend 40%+ of sprint capacity firefighting surprise upstream schema changes.",
                        "Every broken board metric erodes confidence in both BI and downstream AI initiatives.",
                    ],
                    "callout": "Org principle: Treat Tier-1 analytical datasets with the same breaking-change discipline as public APIs.",
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "Lightweight Governance That Sticks",
                    "bullets": [
                        "Designate 10–15 'Gold' company datasets with named producer owners and freshness SLAs.",
                        "Require a 30-day deprecation window before removing or altering contracted columns.",
                        "Publish a weekly Data Reliability score alongside Service Uptime in engineering reviews.",
                    ],
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "First 30 Days Action Plan",
                    "bullets": [
                        "Identify the 5 incidents that caused the most executive dashboard downtime last quarter.",
                        "Roll out automated CI schema checks on those 5 producer repos first.",
                        "Make data quality a prerequisite before feeding tables into customer-facing AI models.",
                    ],
                },
            ],
        },
        *get_cloud_and_ops_seed_posts(),
    ]
