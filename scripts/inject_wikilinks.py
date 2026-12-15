#!/usr/bin/env python3
"""Write the generated ``## Related Concepts`` block into every question file.

Links come from CROSS_LINK_MAP where a question has a hand-picked entry. Every other
question gets the closest questions from *other* topics, ranked by TF-IDF similarity
of their titles and bodies. No question is ever skipped.

The block sits between RELATED:START and RELATED:END markers and is rebuilt on each
run, so renamed questions never leave stale links behind.

Usage:
    python3 scripts/inject_wikilinks.py            # write the blocks
    python3 scripts/inject_wikilinks.py --check    # exit 1 if any block is stale
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from collections import Counter
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))

from lib_content import REPO_ROOT, Question, all_questions, load_topics

START = "<!-- RELATED:START -->"
END = "<!-- RELATED:END -->"
LINKS_PER_QUESTION = 3
TITLE_WEIGHT = 5

BLOCK_RE = re.compile(re.escape(START) + r".*?" + re.escape(END) + r"\n*", re.DOTALL)
# The section as written before markers existed: the heading and its list items.
UNMARKED_RE = re.compile(r"^## Related (?:Concepts|Questions)\n\n(?:- .*\n)+\n*", re.M)
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
WORD_RE = re.compile(r"[a-z][a-z0-9]+")

_STOPWORD_TEXT = (
    "the and for with that this from are was were has have had not but you your its it's into than then "
    "what how why when where which who does did can could should would will may might must one two more "
    "most less such each every also only use used uses using between across over under per via they them "
    "their there these those being been because while about after before both any all some other same "
    "short answer detail example interview tips"
)
STOPWORDS = frozenset(_STOPWORD_TEXT.split())

# Hand-picked links (question ID -> related question IDs). These win over computed
# links. A question that is not listed here gets computed links instead, so adding
# an entry is an optional refinement and never a requirement.
CROSS_LINK_MAP: dict[int, list[int]] = {
    # LLM Fundamentals (core)
    1: [77, 152, 159],
    2: [33, 78, 108],
    12: [74, 121, 27],
    13: [36, 53, 121],
    14: [53, 63, 108],
    51: [17, 197, 103],
    52: [34, 158, 60],
    53: [63, 115, 128],
    54: [33, 78, 108],
    55: [78, 77, 109],

    # Prompt Engineering (core)
    3: [66, 24, 136],
    15: [27, 117, 59],
    16: [46, 136, 60],
    17: [24, 131, 173],
    18: [136, 52, 119],
    56: [135, 91, 81],
    57: [91, 186, 10],
    58: [135, 184, 111],
    59: [174, 42, 117],
    60: [34, 139, 7],

    # Rag And Vector Databases (core)
    4: [62, 32, 121],
    19: [93, 194, 27],
    20: [21, 122, 32],
    21: [127, 20, 178],
    22: [124, 86, 12],
    61: [53, 126, 86],
    62: [32, 167, 121],
    63: [53, 115, 22],
    64: [137, 113, 122],
    65: [129, 119, 137],

    # Ai Agents And Mcp (core)
    5: [190, 31, 24],
    23: [3, 66, 26],
    24: [17, 92, 131],
    25: [53, 115, 132],
    26: [139, 200, 70],
    66: [3, 16, 70],
    67: [131, 190, 5],
    68: [37, 132, 82],
    69: [190, 154, 138],
    70: [85, 83, 132],

    # Fine Tuning And Adaptation (core)
    6: [28, 73, 120],
    27: [15, 117, 12],
    28: [78, 147, 144],
    29: [175, 46, 149],
    30: [16, 46, 29],
    71: [27, 141, 194],
    72: [40, 46, 145],
    73: [6, 145, 146],
    74: [12, 153, 28],
    75: [29, 175, 149],

    # Ai System Design (core)
    7: [163, 77, 31],
    31: [138, 154, 7],
    32: [36, 62, 152],
    33: [1, 2, 159],
    34: [52, 158, 60],
    76: [104, 143, 77],
    77: [1, 163, 156],
    78: [1, 28, 55],
    79: [162, 37, 95],
    80: [77, 1, 156],

    # Llmops And Production Ai (core)
    8: [82, 68, 139],
    35: [81, 41, 198],
    36: [161, 32, 7],
    37: [79, 155, 165],
    38: [167, 168, 32],
    81: [56, 164, 41],
    82: [8, 68, 161],
    83: [162, 32, 85],
    84: [81, 41, 166],
    85: [70, 83, 162],

    # Evaluation And Testing (core)
    9: [87, 19, 176],
    39: [42, 168, 177],
    40: [72, 179, 171],
    41: [81, 166, 173],
    42: [39, 177, 59],
    86: [22, 178, 61],
    87: [93, 9, 176],
    88: [174, 171, 117],
    89: [175, 42, 168],
    90: [184, 180, 10],

    # Ai Safety And Governance (core)
    10: [187, 90, 57],
    43: [181, 56, 91],
    44: [182, 170, 161],
    45: [187, 10, 184],
    46: [29, 30, 72],
    91: [57, 56, 43],
    92: [24, 186, 190],
    93: [87, 19, 176],
    94: [189, 132, 10],
    95: [188, 79, 123],

    # Interview Experience (core)
    11: [193, 35, 198],
    47: [191, 17, 24],
    48: [192, 41, 8],
    49: [196, 79, 160],
    50: [194, 153, 74],
    96: [17, 68, 191],
    97: [93, 87, 19],
    98: [41, 8, 37],
    99: [34, 29, 55],
    100: [196, 79, 160],

    # LLM Fundamentals
    101: [13, 144, 121], # Tokenization -> BPE, Precision, Embeddings
    102: [12, 114, 105], # Causal vs Bidirectional -> Encoder/Decoder, Multi-turn, Positional Encoding
    103: [51, 142, 163], # Logits/Softmax -> Sampling, LR Scheduling, SLO Latency
    104: [143, 156, 107], # Attention Mask -> Batching/Grad Accum, Chunked Prefill, Linear Attn
    105: [14, 102, 108], # Positional Encoding -> RoPE, Causal Attn, SWA
    106: [157, 150, 147], # MoE -> Parallelism, ZeRO, GGUF
    107: [109, 159, 104], # Linear Attn -> Mamba SSM, PagedAttention, Attention Mask
    108: [152, 156, 128], # SWA -> Prefix Caching, Chunked Prefill, Contextual Compression
    109: [107, 159, 157], # Mamba SSM -> Linear Attn, PagedAttention, Parallelism
    110: [128, 176, 178], # Diff Attention -> Contextual Compression, NLI Hallucination, RAG Evals

    # Prompt Engineering
    111: [135, 164, 191], # Priming -> System Prompt, SemVer Prompts, SDK vs Frameworks
    112: [184, 173, 195], # Negative Prompting -> Jailbreaking, Assertion Evals, Hallucination Defense
    113: [118, 174, 136], # Meta-Prompting -> APE, Synthetic Evals, Plan-and-Solve
    114: [132, 138, 154], # Multi-turn -> State Machine, MCP Progress, Streaming Sockets
    115: [128, 152, 156], # Context Truncation -> Compression, Prefix Cache, Chunked Prefill
    116: [122, 127, 153], # Directional Stimulus -> Semantic Search, RRF, Router
    117: [118, 168, 175], # Active Prompting -> APE, Continuous Eval, Human Evals
    118: [113, 166, 177], # APE -> Meta-Prompting, GitHub Actions CI, Verbosity Bias
    119: [136, 139, 200], # Graph of Thoughts -> Plan & Solve, DAG Orchestrator, Multi-Agent Architecture
    120: [145, 146, 194], # Soft Prompts -> LoRA Merging, DoRA, RAG vs Fine-tuning

    # RAG and Vector Databases
    121: [101, 147, 167], # Embedding Dim -> Tokenization, GGUF, Semantic Drift
    122: [127, 188, 194], # Semantic Search -> RRF, RBAC Pre-Filter, RAG vs Fine-tuning
    123: [188, 185, 169], # Metadata Filter -> RBAC Filter, Data Lineage, Enterprise Gateway
    124: [126, 129, 178], # Multi-Rep -> Parent-Doc Retriever, RAPTOR, RAG Evals
    125: [124, 181, 199], # Doc Parsing -> Multi-Rep Retrieval, Indirect Injection, System Design
    126: [124, 152, 178], # Parent-Doc -> Multi-Rep, Prefix Cache, RAG Evals
    127: [122, 178, 199], # RRF -> Semantic Search, RAG Evals, Multi-Tenant System Design
    128: [115, 152, 178], # Compression -> Context Truncation, Prefix Cache, RAG Evals
    129: [119, 124, 199], # RAPTOR -> Graph of Thoughts, Multi-Rep, System Design
    130: [136, 176, 178], # Self-RAG -> Plan-and-Solve, NLI Hallucination, Ragas Evals

    # AI Agents and MCP
    131: [135, 140, 190], # Tool Schema -> Agent System Prompt, Sandbox Security, MCP Audit
    132: [139, 169, 200], # State Machine -> DAG Orchestrator, LLM Gateway, Staff Multi-Agent
    133: [184, 190, 200], # HITL -> Jailbreaking, MCP Audit, Staff Multi-Agent
    134: [138, 154, 163], # Sync vs Async -> MCP Streaming, Connection Pooling, TTFT SLO
    135: [131, 164, 191], # Agent System Prompt -> Tool Schema, SemVer Prompts, Coding Interview
    136: [119, 139, 200], # Plan & Solve -> Graph of Thoughts, DAG Orchestrator, Staff Multi-Agent
    137: [127, 181, 199], # Agentic Search -> RRF, Indirect Injection, System Design
    138: [134, 154, 190], # MCP Streaming -> Async Execution, Connection Pooling, MCP Audit
    139: [132, 136, 200], # DAG Orchestrator -> State Machine, Plan & Solve, Staff Multi-Agent
    140: [131, 190, 200], # Sandbox -> Tool Schema, MCP Audit, Staff Multi-Agent

    # Fine-Tuning and Adaptation
    141: [145, 149, 194], # Instruction Formatting -> LoRA, ORPO, RAG vs Fine-tuning
    142: [103, 143, 150], # LR Scheduling -> Logits, Grad Accumulation, DeepSpeed ZeRO
    143: [142, 144, 150], # Grad Accum -> LR Scheduling, Mixed Precision, DeepSpeed ZeRO
    144: [101, 143, 147], # BF16 -> Tokenization, Grad Accum, GGUF
    145: [120, 146, 194], # Weight Merging -> Soft Prompts, DoRA, RAG vs Fine-tuning
    146: [145, 149, 150], # DoRA -> Weight Merging, ORPO, DeepSpeed ZeRO
    147: [121, 144, 148], # GGUF -> Embedding Dim, Mixed Precision, AWQ
    148: [147, 157, 159], # AWQ -> GGUF, Tensor Parallelism, PagedAttention
    149: [141, 146, 175], # ORPO -> Instruction Formatting, DoRA, Human Evals
    150: [106, 143, 157], # DeepSpeed ZeRO -> MoE, Grad Accum, Tensor Parallelism

    # AI System Design
    151: [153, 154, 169], # Load Balancing -> Router, Connection Pooling, LLM Gateway
    152: [108, 126, 159], # Prefix Cache -> SWA, Parent-Doc, PagedAttention
    153: [116, 151, 169], # LLM Router -> Directional Stimulus, Load Balancing, Gateway
    154: [134, 138, 163], # Connection Pooling -> Async Execution, MCP Streaming, SLO
    155: [165, 169, 196], # Graceful Degradation -> Provider Fallback, Gateway, System Design
    156: [104, 108, 159], # Chunked Prefill -> Attention Mask, SWA, PagedAttention
    157: [106, 150, 196], # Parallelism (TP/PP) -> MoE, DeepSpeed ZeRO, System Design
    158: [107, 159, 196], # Medusa -> Linear Attention, PagedAttention, System Design
    159: [107, 152, 156], # PagedAttention -> Linear Attn, Prefix Cache, Chunked Prefill
    160: [152, 159, 199], # Global Architecture -> Prefix Cache, PagedAttention, Multi-Tenant RAG

    # LLMOps and Production AI
    161: [162, 163, 170], # Logging -> Cost Attribution, SLO Monitoring, Confidential Telemetry
    162: [153, 161, 169], # Cost Attribution -> Router, Logging, LLM Gateway
    163: [134, 154, 161], # SLO Monitoring -> Async Tools, Connection Pooling, Logging
    164: [111, 135, 166], # SemVer Prompts -> Priming, Agent Prompt, CI/CD Evals
    165: [155, 169, 196], # Fallback -> Graceful Degradation, Gateway, System Design
    166: [118, 164, 173], # CI/CD Evals -> APE, SemVer Prompts, Assertion Evals
    167: [121, 168, 178], # Semantic Drift -> Embedding Dim, Continuous Eval, Ragas Evals
    168: [117, 167, 175], # Continuous Eval -> Active Prompting, Semantic Drift, Human Evals
    169: [123, 151, 162], # LLM Gateway -> Metadata Filter, Load Balancing, Cost Attribution
    170: [161, 182, 188], # Confidential Telemetry -> Structured Logging, PII Masking, RBAC

    # Evaluation and Testing
    171: [172, 173, 178], # EM vs F1 -> BLEU/ROUGE, Assertion Evals, Ragas Evals
    172: [171, 176, 178], # BLEU/ROUGE -> EM vs F1, NLI Hallucination, Ragas Evals
    173: [112, 166, 171], # Assertion Evals -> Negative Prompting, CI/CD Evals, EM vs F1
    174: [113, 168, 178], # Synthetic Evals -> Meta-Prompting, Continuous Eval, Ragas Evals
    175: [117, 149, 179], # Human Evals -> Active Prompting, ORPO, Elo Rating
    176: [110, 130, 178], # NLI Hallucination -> Diff Attention, Self-RAG, Ragas Evals
    177: [118, 175, 179], # Verbosity Bias -> APE, Human Evals, Elo Rating
    178: [124, 126, 176], # Ragas Evals -> Multi-Rep, Parent-Doc, NLI Hallucination
    179: [175, 177, 192], # Elo Rating -> Human Evals, Verbosity Bias, AI Portfolio
    180: [181, 184, 197], # Red Teaming -> Indirect Injection, Jailbreaking, Live Coding Debug

    # AI Safety and Governance
    181: [125, 137, 186], # Indirect Injection -> Doc Parsing, Agentic Search, Data Exfiltration
    182: [161, 170, 188], # PII Masking -> Structured Logging, Confidential Telemetry, RBAC
    183: [181, 185, 186], # Copyright -> Indirect Injection, Data Lineage, Data Exfiltration
    184: [112, 133, 187], # Jailbreaking -> Negative Prompting, HITL, Llama Guard
    185: [123, 170, 188], # Data Lineage -> Metadata Filter, Confidential Telemetry, RBAC
    186: [181, 183, 190], # Data Exfiltration -> Indirect Injection, Copyright, MCP Audit
    187: [184, 188, 189], # Llama Guard -> Jailbreaking, RBAC Filter, NeMo Guardrails
    188: [123, 170, 185], # RBAC Filter -> Metadata Filter, Confidential Telemetry, Data Lineage
    189: [132, 139, 187], # NeMo Guardrails -> State Machine, DAG Orchestrator, Llama Guard
    190: [131, 138, 140], # MCP Audit -> Tool Schema, MCP Streaming, Sandbox Security

    # Interview Experience
    191: [111, 135, 197], # SDK vs Frameworks -> Priming, Agent System Prompt, Live Coding Debug
    192: [166, 178, 198], # AI Portfolio -> CI/CD Evals, Ragas Evals, Production Rigor
    193: [191, 194, 198], # Core Roles -> SDK vs Frameworks, RAG vs Fine-tuning, Production Rigor
    194: [120, 122, 141], # RAG vs Fine-tuning -> Soft Prompts, Semantic Search, Instruction Format
    195: [112, 176, 178], # Hallucination Defense -> Negative Prompting, NLI Hallucination, Ragas Evals
    196: [151, 157, 199], # System Design Interview -> Load Balancing, Parallelism, Multi-Tenant RAG
    197: [173, 180, 191], # Live Coding Debug -> Assertion Evals, Red Teaming, SDK vs Frameworks
    198: [166, 192, 193], # Production Rigor -> CI/CD Evals, AI Portfolio, Core Roles
    199: [123, 127, 159], # Multi-Tenant RAG System -> Metadata Filter, RRF, PagedAttention
    200: [119, 136, 139], # Staff Multi-Agent System -> Graph of Thoughts, Plan & Solve, DAG Orchestrator

    # AI Safety and Governance (model-level and regulatory risk)
    201: [91, 185, 202],  # Model Inversion -> System Prompt Exfiltration, Data Lineage, Data Poisoning
    202: [201, 203, 185], # Data Poisoning -> Model Inversion, Model Supply Chain, Data Lineage
    203: [202, 185, 140], # Model Supply Chain -> Data Poisoning, Data Lineage, Sandbox Security
    204: [205, 183, 185], # EU AI Act Tiers -> NIST AI RMF, Copyright, Data Lineage
    205: [204, 93, 201],  # NIST AI RMF -> EU AI Act Tiers, Hallucination, Model Inversion
}


def terms(question: Question) -> Counter[str]:
    """Weighted word counts for one question, ignoring code and generated links."""
    body = re.sub(r"```.*?```", " ", strip_block(question.body), flags=re.DOTALL)
    text = f"{question.title} " * TITLE_WEIGHT + body
    return Counter(w for w in WORD_RE.findall(text.lower()) if len(w) > 2 and w not in STOPWORDS)


def tfidf_vectors(questions: list[Question]) -> dict[int, dict[str, float]]:
    """Unit-length TF-IDF vector per question ID."""
    counts = {q.id: terms(q) for q in questions}
    doc_freq = Counter(word for c in counts.values() for word in c)
    vectors = {}
    for qid, count in counts.items():
        vector = {w: (1 + math.log(n)) * math.log(len(counts) / doc_freq[w]) for w, n in count.items()}
        norm = math.sqrt(sum(v * v for v in vector.values())) or 1.0
        vectors[qid] = {w: v / norm for w, v in vector.items()}
    return vectors


def related_ids(questions: list[Question], curated: dict[int, list[int]]) -> dict[int, list[int]]:
    """Related question IDs for every question: curated when available, else computed."""
    known = {q.id for q in questions}
    unknown = sorted({i for qid, ids in curated.items() for i in (qid, *ids)} - known)
    if unknown:
        raise SystemExit(f"CROSS_LINK_MAP refers to question IDs that do not exist: {unknown}")

    vectors = tfidf_vectors(questions)
    related = {}
    for q in questions:
        if q.id in curated:
            related[q.id] = curated[q.id]
            continue
        mine = vectors[q.id]
        scored = []
        for other in questions:
            if other.topic_dir == q.topic_dir:
                continue  # the topic index already links questions within a topic
            theirs = vectors[other.id]
            score = sum(weight * theirs.get(word, 0.0) for word, weight in mine.items())
            scored.append((-round(score, 9), other.id))
        related[q.id] = [qid for _, qid in sorted(scored)[:LINKS_PER_QUESTION]]
    return related


def render_block(targets: list[Question]) -> str:
    items = "\n".join(
        f"- [[{t.title}]] (`#{t.id}`): [{t.title}](../{t.topic_dir}/{t.filename})" for t in targets
    )
    return f"{START}\n\n## Related Concepts\n\n{items}\n\n{END}\n"


def strip_block(text: str) -> str:
    """Remove the generated section, with or without markers."""
    return UNMARKED_RE.sub("", BLOCK_RE.sub("", text))


def footer_offset(text: str) -> int | None:
    """Offset of the last ``---`` line outside code fences, or None.

    Examples contain multi-document YAML, so the first ``---`` may be inside a fence.
    """
    offset = 0
    found = None
    fence = None
    for line in text.splitlines(keepends=True):
        match = FENCE_RE.match(line)
        if fence is None and match:
            fence = match.group(1)
        elif fence is not None and line.strip().startswith(fence) and not line.strip().strip(fence[0]):
            fence = None
        elif fence is None and line.rstrip() == "---":
            found = offset
        offset += len(line)
    return found


def apply_block(content: str, body: str, block: str) -> str:
    """Return ``content`` with the block placed above the footer rule of ``body``."""
    header = content[: len(content) - len(body)]
    body = strip_block(body)
    cut = footer_offset(body)
    if cut is None:
        return header + body.rstrip() + "\n\n" + block
    return header + body[:cut] + block + "\n" + body[cut:]


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--check", action="store_true", help="report stale blocks without writing")
    args = parser.parse_args()

    questions = all_questions(load_topics(REPO_ROOT))
    by_id = {q.id: q for q in questions}
    stale = []
    for qid, target_ids in related_ids(questions, CROSS_LINK_MAP).items():
        question = by_id[qid]
        content = question.path.read_text(encoding="utf-8")
        updated = apply_block(content, question.body, render_block([by_id[i] for i in target_ids]))
        if updated == content:
            continue
        stale.append(question.path.relative_to(REPO_ROOT))
        if not args.check:
            question.path.write_text(updated, encoding="utf-8")

    if args.check and stale:
        for path in stale:
            print(f"stale: {path}")
        print(f"{len(stale)} Related Concepts blocks are stale. Run: python3 scripts/inject_wikilinks.py")
        return 1
    verb = "checked" if args.check else f"updated {len(stale)} of"
    print(f"Related Concepts: {verb} {len(questions)} question files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
