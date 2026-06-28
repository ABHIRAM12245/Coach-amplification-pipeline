# CoachClips — Architecture Overview

This document provides a deep dive into the reasoning architecture behind CoachClips. It is intended for AI engineers and developers looking to understand the multi-agent pipeline and how we solve the "Long-Context Narrative Problem".

## The Problem: Long-Context Dilution

Coaching sessions are long (often 60+ minutes), featuring a nuanced buildup of tension, exploration, and eventual breakthroughs.
If you simply pass a 60-minute transcript to a standard LLM and ask for "the best highlight", the model suffers from the "Lost in the Middle" phenomenon. It either:
1. Picks the first slightly interesting thing it reads.
2. Hallucinates a summary that doesn't map to precise timestamps.
3. Completely misses the subtle buildup to a breakthrough.

## The Solution: Hierarchical Reasoning Pipeline

To solve this, CoachClips uses a **Map-Reduce** style hierarchical reasoning architecture, breaking the problem down into manageable chunks before synthesizing a global narrative.

### 1. Semantic Chunking (`backend/conversation_analysis/chunker.py`)
Instead of slicing the transcript by arbitrary time limits (e.g., every 5 minutes), we chunk by **character count with overlap**. This ensures that natural conversations are not abruptly severed, and the LLM has enough context padding to understand the flow.

### 2. Local Insight Extraction (`backend/conversation_analysis/chunk_analyzer.py`)
Each chunk is passed to the `chunk_analyzer` independently.
- **Input:** A 5-8 minute segment of the transcript.
- **Output:** A structured JSON list of `insights`.
- **Goal:** Identify micro-moments of tension, coach interventions, or client realizations, assigning them an `impact_score`.

### 3. Global Story Engine (`backend/story_engine/engine.py`)
This is the core differentiator. We take all the high-value `insights` generated from the 12+ chunks and feed them into the **Story Engine**.
- **Input:** A flattened, chronological list of every micro-insight found across the entire session.
- **Output:** A defined `narrative_arc` (Problem -> Intervention -> Breakthrough -> Resolution) and the final `selected_highlights`.
- **Goal:** The Story Engine looks at the *entire* session mathematically. It knows that an insight at minute 45 (the breakthrough) is more important than an insight at minute 5 (the introduction), and it selects timestamps that best tell that story.

## Resilience & Fault Tolerance

AI models (especially smaller local models like `qwen3:4b`) are prone to schema hallucinations and timeouts. Our `llm_provider` layer includes significant defensive engineering:

1. **Provider Adapters (`backend/llm_provider/provider.py`)**: 
   - `OpenAIAdapter`: Uses standard JSON mode.
   - `OllamaAdapter`: Force-injects strict system prompt suffixes banning markdown and conversational text.
2. **Robust JSON Parsing**: 
   - If `json.loads` fails, we strip markdown fences.
   - If that fails, we use a custom balanced-brace extractor.
   - If that fails, we strip hidden control characters.
3. **Schema Self-Healing**: 
   - If the LLM returns JSON but hallucinates keys (e.g. `start_time` instead of `start_seconds`), our pipeline gracefully checks multiple alias keys.
   - If required keys are missing, we inject safe defaults (e.g., `[]` for missing lists) rather than crashing the pipeline.
4. **Deterministic Fallbacks**: 
   - If the Story Engine completely fails, the pipeline degrades gracefully to a mathematical fallback, selecting the highest-scoring timestamps deterministically to guarantee a final video render.

## Video Rendering

Once the timestamps are finalized, we use FFmpeg to generate the final deliverable.
1. **Vertical Crop**: We extract a 9:16 slice from the center of the video (optimized for TikTok/Shorts/Reels).
2. **Burned-in Subtitles**: Using the precise word-level timestamps generated during the Whisper transcription phase, we generate an `.ass` subtitle file (with custom TikTok-style typography and colors) and burn it directly into the video frames.
