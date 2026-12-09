from typing import Any


def get_cloud_and_ops_seed_posts() -> list[dict[str, Any]]:
    """
    16 practical dual-track posts (8 IC + 8 Leader) covering:
    - Practical DevOps / MLOps / AIOps (LLMOps observability, K8s GPU autoscaling,
      GitOps canary rollouts for models/prompts, AIOps root-cause triage)
    - Leading Cloud Providers: AWS, Azure, and GCP (architecture comparison,
      Zero-Secret Workload Identity Federation, multi-cloud Data/AI FinOps,
      Managed AI Endpoints vs Self-Hosted Kubernetes)
    """
    return [
        # 13. LLMOps & AIOps Observability (devops_mlops, IC L2 / Leader L2)
        {
            "source_url": "https://opentelemetry.io/blog/2024/llm-observability/",
            "source_title": "OpenTelemetry — Practical GenAI & LLMOps Observability in Production",
            "track": "ic",
            "topic": "devops_mlops",
            "depth_level": 2,
            "title": "LLMOps Observability: OpenTelemetry Spans, Eval Gates & Token Budgets",
            "caption": "HTTP 200 OK tells you almost nothing about an AI service that silently hallucinated or looped 14 tool calls. Instrumenting OpenTelemetry GenAI semantic conventions captures prompt versions, retrieval chunks, token costs, and automated eval scores in one trace.",
            "tags": ["llmops", "opentelemetry", "observability", "mlops"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Observability for Production AI",
                    "subheadline": "Tracing Prompts, Retrieval, Tool Latencies, and Token Spend with OpenTelemetry",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "Why Classic APM Misses AI Bugs",
                    "bullets": [
                        "An LLM endpoint returns HTTP 200 in 1.2s while outputting broken JSON or stale context.",
                        "Agent retries and silent prompt bloat can 5x daily token spend before billing alerts fire.",
                        "Without trace-level prompt + retrieval snapshots, engineers cannot reproduce failures.",
                    ],
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "Practical OTel GenAI Span Pattern",
                    "bullets": [
                        "Emit structured spans for retrieve -> rerank -> llm_call -> tool_exec with trace_id.",
                        "Attach gen_ai.request.model, prompt_version, input/output tokens, and cache_hit_rate.",
                        "Run async LLM-as-judge evals on 5% of live traces to alert on faithfulness regressions.",
                    ],
                    "code_snippet": "with tracer.start_as_current_span('gen_ai.chat') as span:\n  span.set_attribute('gen_ai.system', 'vertex_ai')\n  span.set_attribute('prompt.version', 'rag-v4.2')\n  span.set_attribute('gen_ai.usage.output_tokens', out_tok)",
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Day-1 LLMOps Checklist",
                    "bullets": [
                        "Version prompts in Git alongside code and tag every trace with the exact commit SHA.",
                        "Block PR merges with automated CI eval gates on a 100-case golden dataset.",
                        "Scrub PII at the OpenTelemetry Collector before traces ever reach your logging backend.",
                    ],
                },
            ],
        },
        {
            "source_url": "https://opentelemetry.io/blog/2024/llm-observability/",
            "source_title": "OpenTelemetry — Practical GenAI & LLMOps Observability in Production",
            "track": "leader",
            "topic": "devops_mlops",
            "depth_level": 2,
            "title": "Why AI Uptime Needs Quality SLAs — Not Just 99.9% HTTP Availability",
            "caption": "Traditional SRE dashboards stay green even when a model update degrades answer accuracy by 20% or doubles per-query cloud cost. Establishing unified LLMOps observability gives engineering and product leaders real-time visibility into quality, latency, and unit spend.",
            "tags": ["llmops", "ai-reliability", "sre", "observability"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Beyond 99.9% HTTP Uptime",
                    "subheadline": "Why Production AI Requires Quality, Latency, and Cost SLAs in One Dashboard",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "The Blind Spot in Standard Monitoring",
                    "bullets": [
                        "A model provider silently updates weights or a prompt tweak slips through—status stays 200 OK.",
                        "Support tickets spike days later because no automated quality alert caught the drift.",
                        "Finance sees an unexpected 3x token bill at month-end with no per-feature attribution.",
                    ],
                    "callout": "Operating model: Require quality score, p95 TTFT, and cost-per-task on every AI service review.",
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "Standardize on OpenTelemetry Early",
                    "bullets": [
                        "Avoid proprietary tracing lock-in across AWS, Azure, and GCP workloads.",
                        "Route OTel spans cleanly into Datadog, Grafana, Cloud Trace, or Azure Monitor.",
                        "Combine technical traces with thumbs-up/down user feedback to prioritize roadmap fixes.",
                    ],
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Leadership Launch Gate",
                    "bullets": [
                        "No customer-facing AI feature ships without automated CI evals and daily cost caps.",
                        "Review weekly drift & hallucination rates alongside p99 latency in SRE reviews.",
                        "Enforce centralized PII redaction in telemetry pipelines before scaling traffic.",
                    ],
                },
            ],
        },
        # 14. Kubernetes GPU Autoscaling (devops_mlops, IC L3 / Leader L2)
        {
            "source_url": "https://kubernetes.io/blog/gpu-autoscaling-karpenter-gke/",
            "source_title": "Kubernetes & Cloud Native — Practical GPU Autoscaling on EKS, AKS & GKE",
            "track": "ic",
            "topic": "devops_mlops",
            "depth_level": 3,
            "title": "Kubernetes GPU Autoscaling: Karpenter, MIG & Scale-to-Zero Without 8-Min Cold Starts",
            "caption": "Leaving A100/H100 node groups pinned at peak capacity burns tens of thousands monthly, yet naive HPA triggers 8-minute GPU cold starts. Combining Karpenter / GKE Autopilot, NVIDIA MIG slicing, and image streaming cuts GPU spend by 55%+.",
            "tags": ["kubernetes", "gpu-autoscaling", "karpenter", "mlops"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Practical K8s GPU Autoscaling",
                    "subheadline": "Cutting Idle GPU Burn on EKS, AKS, and GKE Without Painful Cold Starts",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "Why CPU-Style HPA Fails on GPUs",
                    "bullets": [
                        "Pulling a 12 GB PyTorch + CUDA image + 30 GB model weights takes 5–10 minutes cold.",
                        "Scaling on GPU utilization % lags badly—scale on queue depth or KV-cache pressure instead.",
                        "Small embedding/reranker pods waste an entire 80 GB GPU unless sliced with MIG or MPS.",
                    ],
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "4 High-Impact K8s GPU Patterns",
                    "bullets": [
                        "Use KEDA + Prometheus metrics (vllm:num_requests_waiting) for sub-minute scale decisions.",
                        "Pre-warm model weights on local NVMe/FSx/Cloud Storage FUSE + enable SOCI / image streaming.",
                        "Provision Spot GPU nodes via Karpenter (EKS) or Spot node pools (GKE/AKS) with on-demand fallback.",
                    ],
                    "code_snippet": "triggers:\n  - type: prometheus\n    metadata:\n      query: sum(vllm_num_requests_waiting)\n      threshold: '8'",
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Cluster Hardening Tips",
                    "bullets": [
                        "Partition dev/eval workloads with NVIDIA MIG (e.g., 1g.10gb slices) before adding nodes.",
                        "Keep 1 warm standby replica for interactive traffic; scale batch/eval pools strictly to zero.",
                        "Add GPU health-check DaemonSets (DCGM) to cordon XID-failing cards automatically.",
                    ],
                },
            ],
        },
        {
            "source_url": "https://kubernetes.io/blog/gpu-autoscaling-karpenter-gke/",
            "source_title": "Kubernetes & Cloud Native — Practical GPU Autoscaling on EKS, AKS & GKE",
            "track": "leader",
            "topic": "devops_mlops",
            "depth_level": 2,
            "title": "Stopping the $40k/Month Idle GPU Leak Across Cloud Kubernetes Clusters",
            "caption": "Engineering teams often provision dedicated GPU clusters during an AI launch and leave them running 24/7 at 15% average utilization. Practical Kubernetes autoscaling, Spot fallback, and dev environment auto-sleep immediately recover 40%–65% of GPU spend.",
            "tags": ["finops", "kubernetes", "gpu-cost", "devops"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Fixing the Idle GPU Leak",
                    "subheadline": "How Practical Kubernetes Autoscaling Cuts Cloud AI Infrastructure Spend in Half",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "Where GPU Budgets Quietly Burn",
                    "bullets": [
                        "Dev, staging, and notebook GPU instances left running overnight and all weekend (70% idle time).",
                        "Interactive inference clusters sized for peak Tuesday noon traffic 24 hours a day.",
                        "Small classifier or embedding models hogging full H100/A100 cards due to missing GPU sharing.",
                    ],
                    "callout": "Quick win: Auto-sleeping non-prod GPUs + Spot batch pools saves 45%–60% in week one.",
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "Balancing Commitment vs Elasticity",
                    "bullets": [
                        "Cover baseline 24/7 steady traffic with 1-year Reserved / Committed Use Discounts.",
                        "Handle daytime bursts with autoscaled On-Demand or Spot GPU pools across multiple zones.",
                        "Review GPU utilization and cost-per-1M-tokens per squad every month.",
                    ],
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Platform Engineering Actions",
                    "bullets": [
                        "Enforce 30-minute idle auto-shutdown on all developer GPU notebooks and sandboxes.",
                        "Require queue-based autoscaling (KEDA/Karpenter/GKE Autopilot) before approving more quota.",
                        "Maintain multi-SKU fallback (L4 / L40S / A100 / H100) to survive regional GPU stockouts.",
                    ],
                },
            ],
        },
        # 15. GitOps & Progressive Canary Rollouts for ML/Prompts (devops_mlops, IC L2 / Leader L1)
        {
            "source_url": "https://www.cncf.io/blog/gitops-canary-rollouts-ml-models/",
            "source_title": "CNCF Engineering — GitOps & Progressive Delivery for ML Models and Prompts",
            "track": "ic",
            "topic": "devops_mlops",
            "depth_level": 2,
            "title": "GitOps for ML & Prompts: Shadow Traffic, Canary Rollouts & Instant Rollbacks",
            "caption": "Updating a model checkpoint, retrieval config, or system prompt directly in production is an outage waiting to happen. Treating models and prompts as immutable GitOps artifacts with Argo Rollouts + automated shadow/canary gates makes AI releases boring and safe.",
            "tags": ["gitops", "argo-rollouts", "ci-cd", "mlops"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Safe CI/CD for Models & Prompts",
                    "subheadline": "GitOps, Shadow Mirroring, and Automated Canary Rollbacks with Argo Rollouts",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "Why AI Deployments Break Differently",
                    "bullets": [
                        "Unit tests pass, yet a new embedding model or prompt breaks downstream tool-call JSON.",
                        "Model latency shifts non-linearly under real production prompt length distributions.",
                        "Manual dashboard edits ('click-ops') make it impossible to roll back cleanly during incidents.",
                    ],
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "4-Stage Progressive Release Pipeline",
                    "bullets": [
                        "Stage 1 (CI Gate): Pin model digest + prompt YAML in Git; run offline eval suite on PR.",
                        "Stage 2 (Shadow): Mirror 5% live traffic asynchronously to compare outputs with zero user risk.",
                        "Stage 3 (Canary): Shift 5% -> 25% -> 100% traffic; auto-abort if p95 latency or JSON errors spike.",
                    ],
                    "code_snippet": "strategy:\n  canary:\n    steps:\n      - setWeight: 5\n      - analysis: { templates: [{ templateName: llm-eval-gate }] }\n      - setWeight: 25",
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "DevOps Meets MLOps Rules",
                    "bullets": [
                        "Never mutate production prompts via an unversioned admin text box—always open a PR.",
                        "Bundle model version, tokenizer, prompt template, and retrieval index ID as one release.",
                        "Practice one-command rollback so on-call engineers can revert bad AI releases in < 60s.",
                    ],
                },
            ],
        },
        {
            "source_url": "https://www.cncf.io/blog/gitops-canary-rollouts-ml-models/",
            "source_title": "CNCF Engineering — GitOps & Progressive Delivery for ML Models and Prompts",
            "track": "leader",
            "topic": "devops_mlops",
            "depth_level": 1,
            "title": "Ending 'Click-Ops' in AI: Bringing Software Release Discipline to Models & Prompts",
            "caption": "When prompts and ML models are edited directly in cloud consoles without version control or canary testing, a single Friday tweak can silently degrade customer conversion all weekend. Applying GitOps turns AI iteration into a fast, auditable engineering muscle.",
            "tags": ["devops-culture", "gitops", "release-safety", "ai-ops"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Shipping AI Without Breaking Prod",
                    "subheadline": "Why GitOps and Canary Rollouts Double AI Team Release Velocity Safely",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "The Hidden Risk of Ad-Hoc AI Tweaks",
                    "bullets": [
                        "Unversioned prompt edits in vendor consoles leave zero audit trail when customers complain.",
                        "Fear of silent regressions slows teams down to monthly big-bang releases.",
                        "Regulated industries require exact reproducibility of which model+prompt served a decision.",
                    ],
                    "callout": "Velocity paradox: Automated eval gates + canary rollbacks let teams ship 5x more often with fewer incidents.",
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "Unifying Software & ML Platform Teams",
                    "bullets": [
                        "Reuse existing CI/CD, GitOps (ArgoCD/Flux), and observability stacks instead of buying siloed tools.",
                        "Define a single 'Definition of Done' for both microservice code and AI prompt/model updates.",
                        "Track change failure rate and rollback time across AI features just like core APIs.",
                    ],
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "30-Day Engineering Standard",
                    "bullets": [
                        "Move every production prompt and model config into version-controlled Git repositories.",
                        "Mandate shadow or 5% canary rollout for every model upgrade or frontier API switch.",
                        "Audit rollback readiness during monthly engineering readiness reviews.",
                    ],
                },
            ],
        },
        # 16. AIOps in Production: Root-Cause Triage & Alert Correlation (devops_mlops, IC L3 / Leader L3)
        {
            "source_url": "https://aws.amazon.com/blogs/devops/aiops-incident-triage-and-root-cause-analysis/",
            "source_title": "AWS DevOps — Practical AIOps: Alert Correlation & Automated Incident Triage",
            "track": "ic",
            "topic": "devops_mlops",
            "depth_level": 3,
            "title": "Practical AIOps: Cutting MTTR With Topology-Aware Alert Correlation & Runbook Agents",
            "caption": "Dumping 400 raw Prometheus alerts into an LLM produces noisy summaries, not root causes. Real AIOps groups cascading symptoms along your service dependency graph, correlates the exact recent deploy or config diff, and drafts a verified remediation plan.",
            "tags": ["aiops", "sre", "incident-response", "mttr"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "AIOps That Actually Works",
                    "subheadline": "Topology-Aware Alert Correlation, Deploy Diffing, and Safe Runbook Automation",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "Why Naive 'Chat With Logs' Fails On-Call",
                    "bullets": [
                        "A single database lock spike triggers 60 downstream microservice alerts simultaneously.",
                        "Raw log streams blow past LLM context windows and bury the first-domino error.",
                        "Hallucinated remediation commands during a Sev-1 outage erode SRE trust instantly.",
                    ],
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "3-Layer Production AIOps Architecture",
                    "bullets": [
                        "1. Correlation: Cluster alerts using OpenTelemetry service-dependency graph + time window.",
                        "2. Evidence Gatherer: Auto-fetch recent Git/Terraform/K8s diffs, pod OOM logs, and p99 graphs.",
                        "3. Grounded Triage Agent: Synthesize top-2 hypotheses with citations + linked verified runbooks.",
                    ],
                    "callout": "Golden rule: AIOps agents execute READ-ONLY diagnostics autonomously; humans approve every mutation.",
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Building Trustworthy AIOps",
                    "bullets": [
                        "Start by auto-posting a 30-second incident brief inside the Slack incident channel.",
                        "Measure Time-to-Diagnose (MTTD) reduction and false-positive alert suppression rate.",
                        "Keep runbooks in Git Markdown next to Terraform so AIOps context never goes stale.",
                    ],
                },
            ],
        },
        {
            "source_url": "https://aws.amazon.com/blogs/devops/aiops-incident-triage-and-root-cause-analysis/",
            "source_title": "AWS DevOps — Practical AIOps: Alert Correlation & Automated Incident Triage",
            "track": "leader",
            "topic": "devops_mlops",
            "depth_level": 3,
            "title": "AIOps Without the Hype: Slashing On-Call Burnout and Sev-1 MTTR Safely",
            "caption": "SRE teams drown in alert fatigue while leadership worries about autonomous bots touching production infrastructure. The highest-ROI AIOps deployments focus on automated triage, noise suppression, and deploy correlation—cutting diagnosis time by 50%+ with zero autonomous blast radius.",
            "tags": ["aiops", "sre-leadership", "mttr", "resilience"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Pragmatic AIOps for SRE Leaders",
                    "subheadline": "How Automated Triage Cuts On-Call Burnout Without Risky Autonomous Mutations",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "Where On-Call Time Really Goes",
                    "bullets": [
                        "Engineers spend 65% of an incident hunting across Grafana, CloudWatch, Git, and Slack.",
                        "Alert storms wake up 5 teams for a single upstream dependency failure.",
                        "Tribal knowledge trapped in senior SREs' heads slows incident recovery for newer hires.",
                    ],
                    "callout": "Measured impact: Read-only AI triage assistants routinely cut Mean Time to Diagnose by 40%–60%.",
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "Safe Rollout Roadmap",
                    "bullets": [
                        "Phase 1: Alert deduplication + auto-generated incident context packets in Slack/PagerDuty.",
                        "Phase 2: Automated post-mortem timeline drafting from incident chat & deploy logs.",
                        "Phase 3: Human-approved one-click remediations (pod restart, canary rollback, quota bump).",
                    ],
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "KPIs to Track",
                    "bullets": [
                        "Track noisy pages per on-call engineer per week alongside Sev-1/Sev-2 MTTR.",
                        "Fix missing service ownership tags and OTel tracing first—AIOps is only as good as telemetry.",
                        "Keep human-in-the-loop approval mandatory for all production state changes.",
                    ],
                },
            ],
        },
        # 17. AWS vs Azure vs GCP Practical Architecture Comparison (cloud_platforms, IC L2 / Leader L2)
        {
            "source_url": "https://cloudblog.withgoogle.com/topics/architecture/multicloud-ai-data-patterns/",
            "source_title": "Cloud Architecture Review — AWS vs Azure vs GCP for Data & AI Platforms",
            "track": "ic",
            "topic": "cloud_platforms",
            "depth_level": 2,
            "title": "AWS vs Azure vs GCP for Data & AI: A No-Fluff Engineering Comparison",
            "caption": "Every hyperscaler now has full-stack Kubernetes, lakehouse, and GenAI offerings—but their developer ergonomics, networking primitives, and managed AI strengths differ sharply. Here is the practical side-by-side map across AWS, Azure, and GCP.",
            "tags": ["aws", "azure", "gcp", "cloud-architecture"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "AWS vs Azure vs GCP for AI & Data",
                    "subheadline": "A Practical Engineering Comparison Across Compute, Lakehouses, and GenAI",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "Core Stack Mapping Side-by-Side",
                    "bullets": [
                        "AWS: S3 + Glue/Iceberg + Redshift/EMR + EKS (Karpenter) + Bedrock & SageMaker.",
                        "Azure: ADLS Gen2 + Microsoft Fabric/Databricks + AKS + Azure AI Foundry (OpenAI PTUs).",
                        "GCP: GCS + BigQuery/BigLake + GKE Autopilot + Vertex AI (Gemini + TPU/GPU clusters).",
                    ],
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "Where Each Cloud Shines Technically",
                    "bullets": [
                        "AWS: Deepest service breadth, rock-solid S3/IAM ecosystem, best-in-class Karpenter EKS scaling.",
                        "Azure: Tightest Entra ID (SSO), M365/Copilot data integration, and private Azure OpenAI endpoints.",
                        "GCP: Unmatched BigQuery serverless analytics, global VPC networking, GKE maturity & Vertex AI.",
                    ],
                    "callout": "Portability tip: Standardize on Kubernetes + Terraform + Apache Iceberg + OpenTelemetry.",
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Avoiding Multi-Cloud Pain",
                    "bullets": [
                        "Keep data gravity in ONE primary cloud—cross-cloud queries pay steep egress & latency penalties.",
                        "Abstract model APIs behind a thin AI Gateway (LiteLLM/Envoy) to route across Bedrock, Azure & Vertex.",
                        "Master each cloud's native IAM & private networking instead of lowest-common-denominator wrappers.",
                    ],
                },
            ],
        },
        {
            "source_url": "https://cloudblog.withgoogle.com/topics/architecture/multicloud-ai-data-patterns/",
            "source_title": "Cloud Architecture Review — AWS vs Azure vs GCP for Data & AI Platforms",
            "track": "leader",
            "topic": "cloud_platforms",
            "depth_level": 2,
            "title": "Choosing AWS, Azure, or GCP for Enterprise AI: Strategy Over Hype",
            "caption": "Choosing a cloud provider for AI isn't just about model leaderboards—it hinges on where your enterprise data already lives, existing enterprise discount commitments, identity compliance, and team skills. Here is the pragmatic executive lens.",
            "tags": ["cloud-strategy", "aws", "azure", "gcp"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "AWS, Azure, or GCP for AI?",
                    "subheadline": "An Executive Decision Framework Grounded in Data Gravity, Cost, and Governance",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "Match Cloud Choice to Enterprise Reality",
                    "bullets": [
                        "Choose AWS when your operational apps and S3 data lakes already run on AWS (Bedrock + EKS).",
                        "Choose Azure when M365, Entra ID, and enterprise OpenAI/Fabric compliance dominate.",
                        "Choose GCP when serverless BigQuery analytics, Vertex AI / Gemini, and GKE velocity lead.",
                    ],
                    "callout": "Strategic rule: Follow data gravity first—moving petabytes costs far more than calling an external model API.",
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "Smart Multi-Cloud vs Accidental Complexity",
                    "bullets": [
                        "Good multi-cloud: Primary cloud for apps/data + API-level model routing for best-in-class LLMs.",
                        "Bad multi-cloud: Running active-active Kubernetes clusters across two clouds with a small team.",
                        "Use committed cloud spend (EDP / MACC / CUD) to burn down Bedrock, Azure OpenAI, or Vertex bills.",
                    ],
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Executive Cloud Checklist",
                    "bullets": [
                        "Confirm regional data residency and zero-data-retention (ZDR) contractual terms per cloud.",
                        "Invest in open formats (Iceberg, Parquet, OTel) to preserve long-term negotiating leverage.",
                        "Avoid duplicating platform teams across clouds unless regulatory mandates require it.",
                    ],
                },
            ],
        },
        # 18. Zero-Secret Cloud Auth: Workload Identity Federation (cloud_platforms, IC L3 / Leader L2)
        {
            "source_url": "https://azure.microsoft.com/en-us/blog/workload-identity-federation-zero-secrets/",
            "source_title": "Cloud Security Engineering — Killing Static Keys With Workload Identity Federation",
            "track": "ic",
            "topic": "cloud_platforms",
            "depth_level": 3,
            "title": "Zero-Secret Cloud DevOps: OIDC Workload Identity Across AWS, Azure & GCP",
            "caption": "Long-lived AWS_ACCESS_KEY_IDs, Azure Service Principal secrets, and GCP JSON key files are the #1 cause of cloud breaches. Short-lived OIDC Workload Identity Federation eliminates static credentials across GitHub Actions, Kubernetes pods, and cross-cloud pipelines.",
            "tags": ["cloud-security", "oidc", "iam", "devops"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Kill Static Cloud Keys Forever",
                    "subheadline": "Practical OIDC Workload Identity Across AWS IRSA, Azure Workload ID & GCP WIF",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "How OIDC Federation Works Under the Hood",
                    "bullets": [
                        "GitHub Actions or a K8s pod requests a short-lived signed JWT from its local OIDC issuer.",
                        "Cloud STS verifies the JWT signature and subject claim (repo/branch/namespace/serviceAccount).",
                        "Cloud returns temporary scoped credentials (15–60 min TTL)—zero secrets stored anywhere!",
                    ],
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "The 3 Hyperscaler Primitives",
                    "bullets": [
                        "AWS: EKS Pod Identity / IRSA + IAM OIDC Identity Provider for GitHub/GitLab CI.",
                        "Azure: Entra Workload Identity Federation on Managed Identities (AKS + Pipelines).",
                        "GCP: Workload Identity Federation (WIF) + GKE Workload Identity Pools (zero JSON keys).",
                    ],
                    "code_snippet": "# GitHub Actions -> AWS / GCP / Azure (Zero Secrets!)\npermissions:\n  id-token: write\n  contents: read\n- uses: google-github-actions/auth@v2\n  with: { workload_identity_provider: projects/.../providers/gh }",
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Hardening Checklist",
                    "bullets": [
                        "Restrict OIDC trust policies to exact repo + main/release branch (never wildcard `repo:org/*`).",
                        "Disable service account key creation org-wide via GCP Org Policy / AWS SCP / Azure Policy.",
                        "Audit remaining static keys weekly until count hits zero across prod and CI.",
                    ],
                },
            ],
        },
        {
            "source_url": "https://azure.microsoft.com/en-us/blog/workload-identity-federation-zero-secrets/",
            "source_title": "Cloud Security Engineering — Killing Static Keys With Workload Identity Federation",
            "track": "leader",
            "topic": "cloud_platforms",
            "depth_level": 2,
            "title": "Eliminating the #1 Cloud Breach Vector: Mandating Keyless Workload Identity",
            "caption": "Leaked static cloud credentials in CI pipelines or developer laptops remain one of the fastest paths to ransomware and cryptomining bills. Mandating keyless OIDC federation across AWS, Azure, and GCP improves security AND cuts secret-rotation toil simultaneously.",
            "tags": ["cloud-security", "zero-trust", "compliance", "devsecops"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Zero-Secret Cloud Security",
                    "subheadline": "Why Keyless Identity Federation Cuts Breach Risk and Secret-Rotation Overhead",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "Why Static Keys Break Both Security & Velocity",
                    "bullets": [
                        "90-day manual key rotation schedules cause recurring CI/CD outages and engineering toil.",
                        "One leaked GCP JSON key or AWS IAM key can spin up $100k of rogue GPUs in hours.",
                        "SOC2, ISO 27001, and enterprise security questionnaires increasingly flag long-lived keys.",
                    ],
                    "callout": "Win-win: Keyless OIDC takes ~1 day per CI repo to adopt and eliminates credential rotation forever.",
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "Practical Org-Wide Rollout",
                    "bullets": [
                        "Week 1–2: Migrate GitHub Actions / GitLab CI pipelines to OIDC across AWS, Azure, and GCP.",
                        "Week 3–4: Enforce Pod Identity / Workload Identity across EKS, AKS, and GKE clusters.",
                        "Day 45: Turn on preventive cloud guardrails blocking creation of new static IAM keys.",
                    ],
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Security Review Metric",
                    "bullets": [
                        "Track 'Percentage of prod workloads using keyless identity' on monthly engineering scorecards.",
                        "Require least-privilege, per-service roles instead of shared team-wide admin roles.",
                        "Set automated budget anomaly alerts on every cloud account as a second line of defense.",
                    ],
                },
            ],
        },
        # 19. Cloud Data & AI FinOps: Egress, NAT Gateways & Storage Tiering (cloud_platforms, IC L2 / Leader L1)
        {
            "source_url": "https://aws.amazon.com/blogs/architecture/cloud-finops-network-egress-optimization/",
            "source_title": "Multi-Cloud FinOps — Eliminating Hidden Network Egress & Compute Waste",
            "track": "ic",
            "topic": "cloud_platforms",
            "depth_level": 2,
            "title": "Cloud FinOps in Practice: Fixing Cross-AZ Egress, NAT Gateway & Storage Leaks",
            "caption": "Compute gets all the attention, yet network egress, NAT Gateway processing fees, and un-tiered object storage silently consume 15%–30% of data-intensive cloud bills across AWS, Azure, and GCP. Here are the concrete Terraform-level fixes.",
            "tags": ["finops", "aws", "azure", "gcp", "networking"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Stop Hidden Cloud Network Waste",
                    "subheadline": "Fixing NAT Gateways, Cross-AZ Data Transfer, and Storage Tiering on AWS, Azure & GCP",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "Top 3 Silent Cloud Bill Multipliers",
                    "bullets": [
                        "NAT Gateway tax: Routing S3/GCS/container pulls through NAT costs ~$0.045/GB unnecessarily.",
                        "Cross-AZ chatty services: Kafka, Spark shuffles, and K8s pods crossing zones pay ~$0.02/GB round-trip.",
                        "Un-tiered storage: Keeping terabytes of 6-month-old checkpoints and logs in Standard class.",
                    ],
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "Immediate Infrastructure Fixes",
                    "bullets": [
                        "Add free S3/DynamoDB Gateway Endpoints (AWS), Private Google Access (GCP), or Service Endpoints (Azure).",
                        "Enable Kubernetes Topology Aware Routing so services prefer same-AZ replicas first.",
                        "Turn on S3 Intelligent-Tiering / GCS Autoclass / Azure Lifecycle rules + R2 for high-egress media.",
                    ],
                    "code_snippet": "resource \"aws_vpc_endpoint\" \"s3\" {\n  vpc_id            = aws_vpc.main.id\n  service_name      = \"com.amazonaws.us-east-1.s3\"\n  vpc_endpoint_type = \"Gateway\"   # $0/hr, $0/GB!\n}",
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "FinOps Automation Habit",
                    "bullets": [
                        "Enforce mandatory team/service/env Terraform tags so every dollar maps to an owner.",
                        "Run weekly cleanup of unattached EBS/Persistent Disks, old snapshots, and idle load balancers.",
                        "Check Cost Explorer / Cloud Billing 'Data Transfer' breakdown once a quarter.",
                    ],
                },
            ],
        },
        {
            "source_url": "https://aws.amazon.com/blogs/architecture/cloud-finops-network-egress-optimization/",
            "source_title": "Multi-Cloud FinOps — Eliminating Hidden Network Egress & Compute Waste",
            "track": "leader",
            "topic": "cloud_platforms",
            "depth_level": 1,
            "title": "Cloud FinOps for Data & AI Leaders: Recovering 25% of Cloud Spend Without Slowing Teams",
            "caption": "Blanket cost-cutting mandates freeze product velocity, while ignoring cloud waste erodes SaaS gross margins. Practical FinOps focuses on unit economics, zero-friction architectural leaks (egress, idle dev environments, storage lifecycle), and squad-level cost visibility.",
            "tags": ["finops", "gross-margin", "cloud-cost", "engineering-leadership"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Recovering 25% of Cloud Spend",
                    "subheadline": "High-Leverage FinOps Levers Across AWS, Azure, and GCP That Never Slow Delivery",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "Why Cost Audits Fail When Done Only by Finance",
                    "bullets": [
                        "Monthly lump-sum AWS/Azure/GCP invoices hide which feature or data pipeline drove the spike.",
                        "Developers have zero feedback loop when a misconfigured NAT or query doubles monthly spend.",
                        "Total bill growth looks scary even when cost-per-active-customer is actually improving.",
                    ],
                    "callout": "North-star shift: Manage 'Cost per 1,000 queries / active users' alongside raw cloud spend.",
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "Top 4 Zero-Pain FinOps Wins",
                    "bullets": [
                        "Eliminate NAT/egress leaks with private VPC endpoints and $0-egress object storage (R2) for media.",
                        "Auto-sleep dev/staging clusters and GPU notebooks outside business hours.",
                        "Layer 1-year Savings Plans / CUDs on predictable baseline compute (30%–45% instant discount).",
                    ],
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Quarterly FinOps Cadence",
                    "bullets": [
                        "Require 95%+ resource tagging coverage via CI/Terraform policy.",
                        "Send automated weekly Slack cost-anomaly digests directly to owning squad channels.",
                        "Celebrate FinOps savings in engineering demos just like major feature launches.",
                    ],
                },
            ],
        },
        # 20. Managed AI Endpoints vs Self-Hosted Kubernetes (cloud_platforms, IC L1 / Leader L2)
        {
            "source_url": "https://aws.amazon.com/blogs/machine-learning/managed-genai-vs-self-hosted-kubernetes/",
            "source_title": "Cloud AI Engineering — Bedrock, Azure AI Foundry & Vertex AI vs Self-Hosted K8s",
            "track": "ic",
            "topic": "cloud_platforms",
            "depth_level": 1,
            "title": "Managed AI APIs (Bedrock / Azure Foundry / Vertex) vs Self-Hosted vLLM on K8s",
            "caption": "Should your team call serverless cloud model endpoints, reserve Provisioned Throughput Units (PTUs), or run open-weights on vLLM inside EKS/AKS/GKE? Here is the clear engineering crossover guide based on traffic shape, latency, and customization.",
            "tags": ["bedrock", "vertex-ai", "azure-ai", "vllm"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "Serverless APIs vs Self-Hosted LLMs",
                    "subheadline": "When to Use Bedrock, Azure AI Foundry, or Vertex AI vs vLLM on Kubernetes",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "The 3 Cloud AI Serving Tiers",
                    "bullets": [
                        "Tier 1 (Pay-per-Token Serverless): Bedrock, Vertex AI, Azure OpenAI — zero ops, instant scale.",
                        "Tier 2 (Provisioned Throughput / PTU): Reserved tokens/sec for predictable p99 SLAs at high volume.",
                        "Tier 3 (Self-Hosted K8s): vLLM / SGLang on EKS/AKS/GKE for custom fine-tunes & full control.",
                    ],
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "Practical Engineering Crossover Signals",
                    "bullets": [
                        "Stay serverless when traffic is bursty, < 50 RPS, or you need frontier closed models.",
                        "Move to PTUs when rate-limit 429s hit interactive UX during peak business hours.",
                        "Self-host on K8s when serving LoRA fine-tunes, strict air-gapped VPCs, or high steady volume.",
                    ],
                    "callout": "Architecture tip: Put a unified AI Gateway in front so switching tiers requires zero app code changes.",
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Avoid Over-Engineering Day 1",
                    "bullets": [
                        "Never start a new product by building custom GPU Kubernetes infra before proving demand.",
                        "Enable native prompt caching + batch APIs (50% cheaper) for offline jobs first.",
                        "Benchmark total cost including SRE engineer hours—not just raw hourly GPU rental.",
                    ],
                },
            ],
        },
        {
            "source_url": "https://aws.amazon.com/blogs/machine-learning/managed-genai-vs-self-hosted-kubernetes/",
            "source_title": "Cloud AI Engineering — Bedrock, Azure AI Foundry & Vertex AI vs Self-Hosted K8s",
            "track": "leader",
            "topic": "cloud_platforms",
            "depth_level": 2,
            "title": "Build vs Buy for Cloud AI Hosting: The True TCO of Managed APIs vs Self-Hosted GPUs",
            "caption": "Self-hosting open models looks cheaper on a raw GPU-hour spreadsheet, until you factor in 24/7 idle headroom, multi-region failover, and 2–3 specialized MLOps engineers. Understanding the real crossover point saves startups and enterprises from premature infra bets.",
            "tags": ["build-vs-buy", "tco", "cloud-ai", "mlops"],
            "slides": [
                {
                    "slide_number": 1,
                    "type": "cover",
                    "headline": "The Real TCO of Cloud AI Hosting",
                    "subheadline": "When Managed Cloud APIs Beat Self-Hosted GPUs — And When to Flip the Switch",
                },
                {
                    "slide_number": 2,
                    "type": "content",
                    "heading": "Hidden Costs of Self-Hosting Too Early",
                    "bullets": [
                        "Full-time GPU MLOps + SRE staffing easily adds $400k–$700k/year in fixed overhead.",
                        "Regional GPU capacity shortages require multi-zone failover engineering to maintain SLAs.",
                        "Frontier model generations improve every 4–6 months—locking into bespoke infra slows adoption.",
                    ],
                    "callout": "TCO rule of thumb: Managed APIs usually win below ~$25k–$40k/month in steady token spend.",
                },
                {
                    "slide_number": 3,
                    "type": "content",
                    "heading": "When Self-Hosting Delivers Major ROI",
                    "bullets": [
                        "High-volume, steady 24/7 workloads running distilled 8B–70B models on optimized vLLM.",
                        "Strict regulatory, healthcare, or defense workloads requiring dedicated VPC isolation.",
                        "Differentiated proprietary fine-tuned models central to core product IP.",
                    ],
                },
                {
                    "slide_number": 4,
                    "type": "takeaway",
                    "heading": "Hybrid Cloud AI Strategy",
                    "bullets": [
                        "Use managed cloud endpoints (Bedrock/Azure/Vertex) for 80% of use cases and rapid R&D.",
                        "Reserve self-hosted K8s GPUs only for proven, high-volume or custom-tuned workloads.",
                        "Negotiate enterprise cloud spend commitments across both data and AI services together.",
                    ],
                },
            ],
        },
    ]
