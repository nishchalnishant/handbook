---
module: "Interview Question Bank"
topic: "Revision Questions"
subtopic: "Deep learning"
prerequisites: ["README.md"]
difficulty: "intermediate"
tags: ["interview-prep", "deep-learning", "question-bank"]
status: "unread"
---
# 4. Deep learning

★ = asked very often. Deeper notes: [deep learning core](../ml/05-deep-learning-core/README.md) and its [interview questions](../ml/05-deep-learning-core/_interview-questions.md).

**Q1 [Easy] ★ How does backpropagation work?** Forward pass computes the loss; the backward pass applies the chain rule layer by layer, reusing upstream gradients, so all gradients cost about one extra forward pass.

**Q2 [Easy] ★ Why ReLU over sigmoid or tanh?** Sigmoid and tanh saturate, so gradients vanish in deep nets. ReLU keeps gradient 1 for positive inputs and is cheap. Downside: dead ReLUs; fixes are Leaky ReLU, GELU (used in transformers) or SiLU.

**Q3 [Medium] ★ Vanishing and exploding gradients: causes and fixes.** Repeated multiplication through many layers. Fixes: good initialisation (He for ReLU, Xavier for tanh), normalisation, residual connections, gradient clipping, gated units in RNNs.

**Q4 [Medium] ★ BatchNorm vs LayerNorm.** BatchNorm normalises each feature across the batch; depends on batch size, different behaviour at train and inference. LayerNorm normalises across features per example; batch-independent, so transformers use it (RMSNorm in modern LLMs).

**Q5 [Medium] ★ SGD vs Adam vs AdamW.** SGD with momentum: simple, often generalises well. Adam: per-parameter adaptive rates, fast convergence. AdamW decouples weight decay from the gradient update, which is the default for transformers.

**Q6 [Medium] Learning rate schedules and warmup.** Warmup avoids unstable early updates when Adam's statistics are poor; then cosine or linear decay. The learning rate is the most important hyperparameter.

**Q7 [Medium] ★ Dropout: what and why the scaling?** Randomly zeroes activations in training to reduce co-adaptation. Inverted dropout scales the survivors by 1/(1−p) at training time so inference needs no change.

**Q8 [Medium] Weight initialisation.** Keep activation variance stable across layers: He (variance 2/n_in) for ReLU, Xavier for tanh. All-zero weights make every unit identical.

**Q9 [Medium] ★ Cross-entropy vs MSE for classification.** Cross-entropy with softmax gives well-behaved gradients (predicted minus true); MSE with sigmoid saturates and learns slowly.

**Q10 [Medium] CNN basics.** Convolutions share weights and exploit locality, so far fewer parameters than dense layers; pooling adds some translation invariance.

**Q11 [Medium] RNN and LSTM, and why transformers replaced them.** RNNs process tokens one by one, struggle with long dependencies and can't parallelise over time. LSTMs add gates. Transformers attend to all positions at once and parallelise training.

**Q12 [Medium] ★ Transfer learning and fine-tuning strategy.** Start from a pretrained model; freeze early layers when data is small; use a lower learning rate for the backbone; unfreeze gradually.

**Q13 [Medium] Mixed precision training.** FP16/BF16 for most maths, FP32 master weights; loss scaling for FP16 to avoid underflow. BF16 has FP32's range and needs no loss scaling.

**Q14 [Medium] Batch size effects.** Bigger batches: smoother gradients, better GPU use, may generalise worse and need learning rate scaling. Gradient accumulation simulates big batches on small memory.

**Q15 [Hard] ★ Your loss is NaN. How do you debug?** Check the data for NaN/inf, lower the learning rate, add gradient clipping, check log/divide-by-zero, use stable softmax/log-sum-exp, check FP16 overflow; overfit one batch first to prove the pipeline works.

**Q16 [Medium] ★ Training loss isn't going down. What do you check?** Overfit a tiny batch; check labels and preprocessing; learning rate; model.train() vs eval(); zero_grad placement; loss matches the output (logits vs probabilities).

**Q17 [Medium] Embeddings.** Dense learned vectors where similar items are close; learned from a task or contrastively (as in sentence embeddings).

**Q18 [Hard] Data parallel vs model parallel training.** Data parallel: copy the model, split the batch, all-reduce gradients (DDP). Model/tensor/pipeline parallel and FSDP/ZeRO shard parameters, gradients and optimiser state when the model doesn't fit.

**Q19 [Medium] Early stopping and checkpoints.** Stop when validation stops improving for N epochs; keep the best checkpoint, not the last.

**Q20 [Medium] Autoencoders, VAEs, GANs in one line each.** Autoencoder: compress and reconstruct. VAE: probabilistic latent space you can sample. GAN: generator vs discriminator game; sharp samples, unstable training, mode collapse.
