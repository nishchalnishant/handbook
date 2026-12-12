---
module: "16 — Multimodal & Voice AI"
topic: "Multimodal and Voice AI"
subtopic: "Module overview"
prerequisites: ["../15-safety-security-and-governance/README.md", "../08-transformer-and-nlp-foundations/04-transformer-block-internals.md", "../05-rag-systems/01-rag-architecture-and-when-to-use-it.md"]
difficulty: "intermediate"
tags: [multimodal, vision, audio, speech, voice-agents, overview]
status: unread
---
# Module 16: Multimodal and Voice AI

Text is only one way information reaches a model. Invoices arrive as scans, product questions arrive as photos, meetings arrive as audio, and customers increasingly want to talk to a system rather than type at it. This module covers how models handle those inputs and outputs, what each choice costs in tokens, latency and accuracy, and where the failure modes differ from text-only systems.

The lessons move from understanding to generation to real-time interaction. You will see how vision-language models turn pixels into tokens, how image and video generators work under the hood, how speech is turned into text and back, and how to build a voice agent that feels responsive while it calls tools. Throughout, the emphasis is on the engineering trade-offs an interviewer will probe: token budgets, latency budgets, and how to measure quality when the answer is an image or a spoken sentence.

## Lessons

| Lesson | What it covers | Difficulty |
|---|---|---|
| [Vision-Language Models and Document AI](01-vision-language-models-and-document-ai.md) | Patch tokens, CLIP versus SigLIP, projector designs such as LLaVA, Q-Former and resamplers, tiling and token cost, structured extraction with schema validation | Intermediate |
| [Image and Video Generation and Understanding](02-image-and-video-generation-and-understanding.md) | Diffusion denoising, latent diffusion and VAEs, classifier-free guidance, flow matching, factorised video attention and its cost | Advanced |
| [Audio, Speech and Native Multimodal](03-audio-speech-and-native-multimodal.md) | Log-mel features, CTC and encoder-decoder ASR, transducers, word error rate and entity accuracy, neural audio codecs | Intermediate |
| [Real-Time Voice Agents](04-real-time-voice-agents.md) | Latency budgets, voice activity detection and turn detection, cascaded versus speech-to-speech pipelines, sentence-level TTS streaming, barge-in | Advanced |

## Prerequisites and next module

You should understand the transformer block and how attention scales with sequence length ([transformer block internals](../08-transformer-and-nlp-foundations/04-transformer-block-internals.md)), and you should know how retrieval pipelines decide what enters the context ([RAG architecture](../05-rag-systems/01-rag-architecture-and-when-to-use-it.md)). Voice and vision systems raise privacy and consent questions quickly, so read [Module 15: Safety, Security and Governance](../15-safety-security-and-governance/README.md) alongside the voice lessons.

**Where to next:** [Module 17: AI System Design Cases](../17-ai-system-design-cases/README.md) (starting with the [system design framework](../17-ai-system-design-cases/01-ai-system-design-framework-and-math.md)) puts these components into full production architectures, including a [real-time voice agent](../17-ai-system-design-cases/05-case-real-time-voice-agent.md) and a [multimodal extraction pipeline](../17-ai-system-design-cases/07-case-document-extraction-and-multimodal-pipeline.md).
