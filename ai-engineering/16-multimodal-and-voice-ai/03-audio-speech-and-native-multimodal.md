---
module: "16 — Multimodal & Voice AI"
topic: "Audio, Speech & Native Multimodal Models"
subtopic: "Whisper ASR, WER & Entity Accuracy, Neural Audio Codecs (RVQ), Streaming TTS & Native Speech Models"
prerequisites: ["../16-multimodal-and-voice-ai/01-vision-language-models-and-document-ai.md", "../08-transformer-and-nlp-foundations/02-tokenization-deep-dive.md"]
difficulty: intermediate
tags: ["asr", "whisper", "tts", "rvq", "neural-audio-codec", "wer", "speech-to-speech", "multimodal"]
status: unread
---
# Audio, Speech & Native Multimodal Models

```mermaid
flowchart LR
    subgraph "Cascaded Pipeline (Inspectable & Modular)"
      A1["Raw Audio (16 kHz)"] --> STT["Whisper / Streaming ASR"] -->|"Text Transcript (Affect Lost)"| LLM["Text LLM + Guardrails + Tools"] -->|"Text Stream"| TTS["Streaming TTS"] --> SPK1["PCM Audio"]
    end
    subgraph "Native Audio-Token Model (Low Latency & Affect-Aware)"
      A2["Raw Audio"] --> COD["Audio Encoder / RVQ Codec Tokens"] --> MM["Unified Multimodal Transformer (GPT-4o / Gemini Live)"] --> DEC["Codec / Vocoder"] --> SPK2["Expressive Audio"]
    end
```

## 1. The Problem & Intuition

Raw audio sampled at $16\text{–}44.1\text{ kHz}$ produces $16{,}000\text{–}44{,}100$ scalar samples per second—a 10-second clip contains up to 441,000 numbers, far too long for sample-level transformer self-attention.

Historically, AI systems bridged this gap with a **cascaded pipeline** (`ASR -> Text LLM -> TTS`). While modular, easy to guardrail, and cheap to mix-and-match, every boundary loses information: **transcription throws away tone, sarcasm, hesitation, background noise, and exact timing**, while stacking three sequential model latencies ($1\text{–}3\text{ s}$).

**Native multimodal audio models** (GPT-4o Realtime, Gemini Live) eliminate the text bottleneck by encoding continuous spectrograms or discrete **neural audio codec tokens** directly into the transformer stream—preserving acoustic emotion, handling overlapping speech naturally, and slashing response latency.

## 2. First-Principles Mechanics & Math

### Whisper ASR (Weakly Supervised Spectrogram-to-Text)
Whisper treats speech recognition as sequence-to-sequence translation over a 2D time-frequency image:
1. Resample audio to **$16\text{ kHz}$ mono**, pad/chunk into **30-second windows**, and compute an **80-channel log-mel spectrogram** using $25\text{ ms}$ windows with a $10\text{ ms}$ hop ($100\text{ frames/s} \implies 3{,}000$ frames per 30 s).
2. Two 1D convolution layers (stride 2 on the second) downsample frames to **$50\text{ Hz}$** ($1{,}500$ audio encoder tokens per 30 s, $20\text{ ms}$ per token).
3. A Transformer encoder-decoder predicts multilingual text tokens autoregressively, conditioned on task/language tokens and optional vocabulary biasing prompts.

### Measuring ASR: WER vs. Entity Accuracy
Standard **Word Error Rate (WER)** counts Substitutions ($S$), Deletions ($D$), and Insertions ($I$) over $N$ reference words:

$$
\text{WER} = \frac{S + D + I}{N}
$$

**Production reality:** Overall WER is misleading! Misrecognizing *"the"* vs *"a"* barely affects an AI agent, whereas mishearing a drug name (*"metformin"* $\to$ *"metoprolol"*), customer SKU, or confirmation digit breaks the task completely. Production audio evals therefore pair WER (or CER for character-based scripts) with **Domain Entity / Keyword Accuracy** and **Diarization Error Rate (DER)** for multi-speaker audio (`pyannote.audio` ECAPA-TDNN x-vectors, or preferably dual-channel recording where agent and customer sit on separate tracks).

### Neural Audio Codecs & Residual Vector Quantization (RVQ)
To let a transformer *generate* speech or music natively as discrete tokens, continuous audio embeddings must be quantized without destroying fidelity. **EnCodec** and **SoundStream** use a convolutional encoder with stride $M$ (e.g., $24\text{ kHz} / 320 = 75\text{ Hz}$ latent frames) followed by **Residual Vector Quantization (RVQ)** across $Q$ sequential codebooks of size $V$:

$$
\begin{aligned}
k_1 &= \arg\min_k \|z - e^{(1)}_k\|_2, & r_1 &= z - e^{(1)}_{k_1} \\
k_q &= \arg\min_k \|r_{q-1} - e^{(q)}_k\|_2, & r_q &= r_{q-1} - e^{(q)}_{k_q} \quad (q = 2 \dots Q) \\
\hat{z} &= \sum_{q=1}^Q e^{(q)}_{k_q}
\end{aligned}
$$

Codebook 1 captures coarse semantics/prosody; deeper residual codebooks ($q = 2 \dots Q$) restore fine acoustic detail and timbre. Output bitrate and token rate scale as:

$$
\text{Token Rate} = f_{\text{frame}} \times Q \;\;(\text{tokens/s}), \qquad
\text{Bitrate} = f_{\text{frame}} \times Q \times \lceil \log_2 V \rceil \;\;(\text{bps})
$$

Modern speech codecs (e.g., **Mimi** in Moshi, **SNAC**) split semantic vs. acoustic codebooks or run lower frame rates ($12.5\text{–}25\text{ Hz}$) with delay patterns so a single transformer step predicts aligned audio streams efficiently.

### Streaming TTS & Spoken Text Normalization
Low-latency TTS (`Cartesia`, `ElevenLabs Flash`, `Deepgram Aura`, `gpt-4o-mini-tts`) streams raw **PCM** bytes chunks before full-sentence synthesis completes, optimizing **Time-To-First-Byte (TTFB)** ($<150\text{ ms}$) and **MOS** (Mean Opinion Score). Critically, LLMs must "write for the ear": strip markdown (`**bold**`), bullet symbols, and URLs, and normalize numbers/currencies (`"$1,250.50"` $\to$ `"one thousand two hundred fifty dollars and fifty cents"`) via SSML or deterministic text normalizers.

## 3. Worked Numerical Example

**Part A — RVQ Neural Codec Bitrate & Token Rate (EnCodec @ 24 kHz):**
Suppose EnCodec downsamples $24{,}000\text{ Hz}$ mono audio by stride $M = 320$, producing frame rate:
$$f_{\text{frame}} = \frac{24{,}000}{320} = 75\text{ frames/s}$$
With $Q = 8$ RVQ codebooks, each of size $V = 1{,}024$ ($\log_2 1{,}024 = 10\text{ bits/code}$):
- **Bitrate:** $75 \times 8 \times 10 = \mathbf{6{,}000\text{ bps}\;(6\text{ kbps})}$ — compared to uncompressed 16-bit 24 kHz PCM ($24{,}000 \times 16 = 384\text{ kbps}$), a **$64\times$ compression**!
- **Discrete Token Load:** $75 \times 8 = \mathbf{600\text{ tokens/s}}$, or **$36{,}000$ tokens per minute of audio** (which is why codecs using $12.5\text{–}25\text{ Hz}$ frame rates or multi-codebook parallel delay patterns are vital to keep long audio inside LLM context windows).

**Part B — WER vs. Entity Accuracy:**
Reference (12 words, 2 entities): `"Please transfer five hundred dollars to account ending in four eight two"`
ASR Output: `"Please transfer five hundred dollars to account ending in for ate too"`
- Substitutions $S = 3$ (`four`$\to$`for`, `eight`$\to$`ate`, `two`$\to$`too`), $D=0, I=0, N=12$.
- $\text{WER} = 3 / 12 = 25\%$ (or even if wrapped in a 60-word polite paragraph, $\text{WER} = 3 / 60 = 5\%$, looking "great" on dashboards!), while **Account-Digit Entity Accuracy = 0/3 = 0%**—total transaction failure!

## 4. Minimal Code Pattern

```python
from __future__ import annotations

import re
import torch
import torch.nn as nn

class ResidualVectorQuantizer(nn.Module):
    """Minimal multi-stage RVQ showing how continuous audio frames become discrete tokens."""
    def __init__(self, num_quantizers: int = 8, codebook_size: int = 1024, dim: int = 128):
        super().__init__()
        self.codebooks = nn.ModuleList([nn.Embedding(codebook_size, dim) for _ in range(num_quantizers)])

    def forward(self, z: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        # z: [Batch, Frames, Dim]
        residual = z
        quantized_sum = torch.zeros_like(z)
        indices = []
        for cb in self.codebooks:
            # Nearest-neighbor L2 lookup in codebook
            dists = torch.cdist(residual, cb.weight)            # [B, F, V]
            idx = dists.argmin(dim=-1)                          # [B, F]
            q = cb(idx)                                         # [B, F, D]
            residual = residual - q
            quantized_sum = quantized_sum + q
            indices.append(idx)
        return quantized_sum, torch.stack(indices, dim=-1)      # [B, F, Q]

def normalize_for_tts(text: str) -> str:
    """Write for the ear: strip markdown/URLs so TTS never reads 'asterisk' or 'h-t-t-p-s'."""
    text = re.sub(r"https?://\S+", "the link on your screen", text)
    text = re.sub(r"[*_`#>-]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()

def stream_tts_playback(client, spoken_text: str, audio_sink) -> None:
    clean = normalize_for_tts(spoken_text)
    with client.audio.speech.with_streaming_response.create(
        model="gpt-4o-mini-tts",
        voice="alloy",
        input=clean,
        instructions="Warm, concise, natural conversational pacing.",
        response_format="pcm",
    ) as resp:
        for chunk in resp.iter_bytes(chunk_size=4096):
            audio_sink.write(chunk)  # Begin playback immediately on first PCM bytes
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Dimension | Cascaded (`STT -> LLM -> TTS`) | Native Speech-to-Speech (`GPT-4o Realtime / Gemini Live`) |
|---|---|---|
| **Latency** | Higher ($\sim 600\text{–}1{,}200\text{ ms}+$ across 3 stages) | Lower ($\sim 300\text{–}700\text{ ms}$ single forward stream) |
| **Prosody, Emotion, Sarcasm** | Discarded at the ASR text boundary | Preserved directly from acoustic tokens |
| **Observability & Guardrails** | Easy—inspect text transcript with Presidio/Llama Guard before tools/TTS | Harder—fewer deterministic text hooks before audio emits |
| **Domain Vocabulary Biasing** | Mature—custom keyterm/phonetic boosting in Deepgram/Whisper prompts | Less granular phonetic/keyterm boosting per customer |
| **Cost & Vendor Lock-In** | Mix-and-match cheap open/best-of-breed models | Expensive audio-token billing; tighter API lock-in |

**What Breaks First in Production:**
- **Whisper Silence Hallucinations:** Feeding silence or background hum to Whisper causes it to emit memorized YouTube outro phrases (*"Thanks for watching! Please subscribe."*). Always gate audio through **VAD (e.g., Silero VAD)** before sending frames to Whisper!
- **Mixed-Track Diarization Collapse:** Running `pyannote` diarization on a single mixed call-center recording fails during overlapping barge-ins. Always record agent and customer on **separate stereo/SIP channels**.
- **Biometric & Consent Violations:** Voiceprints are biometric data under **GDPR Special Category** and **Illinois BIPA**; never deploy voice cloning without explicit verified owner consent, call-recording disclosures, and PCI pause-and-resume for credit card numbers.

## 6. Interview Angles

### Q1 (Easy): How does Whisper convert raw audio into text, and why is low aggregate WER insufficient to evaluate an enterprise ASR pipeline?
- **Answer:** Whisper resamples audio to 16 kHz mono, computes an 80-channel log-mel spectrogram ($25\text{ ms}$ window, $10\text{ ms}$ hop), downsamples via two 1D convolutions to 50 Hz frames, and runs a Transformer encoder-decoder over 30-second windows. Aggregate **WER** ($(S+D+I)/N$) weights common stop words (*"the", "uh", "is"*) equally with mission-critical entities. A system with 4% overall WER can still fail 40% of support calls if it mangles product names, medical dosages, or alphanumeric confirmation codes. Production pipelines must track **Entity/Keyword Accuracy** on domain test sets alongside WER, and use keyterm biasing prompts plus noise/channel separation.
- **Cross-questions to expect:**
  - *Why does Whisper hallucinate phrases like "Subtitles by..." during silence?* — It was trained on weakly supervised web video captions where silent segments often aligned with credits/outros; fix by running VAD segmentation before Whisper and tuning `no_speech_prob` / `logprob_threshold`.
  - *Batch vs. streaming ASR tradeoffs?* — Streaming delivers ~100–500 ms partial transcripts needed for interactive voice agents, while batch sees full bidirectional context for higher final accuracy on meetings/podcasts.
- **Trap:** Benchmarking only on clean LibriSpeech audio instead of noisy 8 kHz telephony, diverse accents, and crosstalk.

### Q2 (Medium): Explain how Residual Vector Quantization (RVQ) enables LLMs to generate audio natively, and what token-budget tradeoff it creates.
- **Answer:** Raw audio waveforms have tens of thousands of samples per second, making direct autoregressive prediction intractable. Neural codecs (EnCodec, SoundStream) downsample audio with convolutional encoders (e.g., to $50\text{–}75\text{ Hz}$ frames) and apply **RVQ**: stage 1 quantizes the continuous embedding against codebook 1 and computes the residual error; stage 2 quantizes that residual against codebook 2, repeating across $Q$ stages. Summing the selected codebook vectors reconstructs the frame. While this compresses audio $\sim 50\text{–}64\times$ in bitrate ($f \times Q \times \log_2 V$), it creates $f \times Q$ discrete tokens per second (e.g., $75 \times 8 = 600$ tokens/s). Models must therefore use lower frame rates ($12.5\text{–}25\text{ Hz}$ semantic-acoustic codecs) or delayed parallel prediction patterns across codebooks so context length doesn't explode.
- **Cross-questions to expect:**
  - *What information do the first vs. later RVQ codebooks capture?* — Early codebooks capture coarse semantic/phonetic content and pitch; deeper residual codebooks encode fine high-frequency acoustic texture and speaker timbre.
  - *What is the alternative to discrete RVQ tokens for audio input?* — Feeding continuous log-mel spectrogram / encoder embeddings directly via a projector (similar to LLaVA patches for vision) on the input side, reserving RVQ or flow-matching vocoders for audio output.
- **Trap:** Confusing audio *bitrate* (kbps) with transformer *token rate* (tokens/s)—even a low 6 kbps RVQ stream consumes hundreds of transformer tokens per second unless codebooks are predicted in parallel or collapsed.

### Q3 (Hard): You are architecting a voice assistant for a regulated healthcare/banking call center. Should you deploy a Cascaded (`STT -> LLM -> TTS`) pipeline or a Native Speech-to-Speech model? Justify your choice.
- **Answer:** For a **regulated healthcare or banking contact center**, a **Cascaded streaming pipeline** is usually the stronger default today despite higher baseline latency (~650–900 ms vs. ~350–500 ms for native S2S). Why: (1) **Deterministic Guardrails & Compliance:** You get an inspectable text stream between LLM and TTS to run PII/PCI redaction, NLI grounding, read-back validation, and regulatory disclaimers before audio is spoken. (2) **Domain Vocabulary & Determinism:** Specialized streaming ASR (Deepgram/AssemblyAI) accepts custom phonetic keyterms for drug/bank names, and mature text LLMs execute strict schema-validated tool calls reliably. (3) **Cost & Modularity:** You can swap fast small LLMs or specialized low-TTFB TTS (`Cartesia`/`Aura`) per language. Use **Native S2S** selectively where emotional prosody, singing/paralinguistics, or sub-400 ms conversational responsiveness outweighs strict deterministic auditing—or run a **hybrid** where a native model handles front-end conversation while delegating regulated tool/compliance checks to text-grounded services.
- **Cross-questions to expect:**
  - *How can you close the latency gap in a cascaded pipeline?* — Stream everything in parallel: streaming ASR partials, semantic endpointing, fast small-model TTFT, and sentence/clause-level streaming TTS playback.
  - *Where does cascaded architecture fundamentally lose to native S2S?* — Recognizing speaker frustration/sarcasm from vocal tone, handling rapid crosstalk/backchannels ("uh-huh"), and non-speech audio understanding.
- **Trap:** Picking Native Speech-to-Speech purely because "it's newer and lower latency" without explaining how you enforce PII redaction, deterministic tool schemas, and exact regulatory script adherence on raw audio tokens.

## 7. Takeaways & Connections

- **ASR quality is domain-specific:** Track Entity/Keyword Accuracy alongside WER, gate silence with VAD to prevent Whisper hallucinations, and use separate audio channels instead of mixed-track diarization when possible.
- **RVQ turns continuous waveforms into discrete token streams:** Sequential residual codebooks balance compression against acoustic fidelity, trading off token-rate budget vs. parallel prediction complexity.
- **Cascaded vs. Native S2S is a control-vs-affect tradeoff:** Cascaded pipelines win on guardrails, keyterm accuracy, tooling, and cost; native audio models win on latency, prosody, and vocal nuance.
- **Next & Related:**
  - [Real-Time Voice Agents](../16-multimodal-and-voice-ai/04-real-time-voice-agents.md) — Sub-800 ms latency budgets, semantic turn detection, barge-in, and telephony
  - [Vision-Language Models & Document AI](../16-multimodal-and-voice-ai/01-vision-language-models-and-document-ai.md) — Shared patching/projection concepts for spectrograms
  - [Case: Real-Time Voice Agent](../17-ai-system-design-cases/05-case-real-time-voice-agent.md) — End-to-end production architecture case
