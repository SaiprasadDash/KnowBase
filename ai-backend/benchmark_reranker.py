
import time
from fastembed.rerank.cross_encoder import TextCrossEncoder

query = "convolutional neural networks"

documents = [
    "Convolutional neural networks are deep learning models commonly used for image recognition.",
    "CNN architectures use convolutional and pooling layers to extract spatial features.",
    "Neural networks learn patterns from training data through optimization.",
    "Transformers use attention mechanisms to process sequential information.",
] * 7

model = TextCrossEncoder(
    model_name="BAAI/bge-reranker-base",
    cuda=False,
    threads=8,
)

for batch_size in [4, 8, 16, 32, 64]:
    print(f"\nTesting batch size: {batch_size}")

    # Warm-up
    list(model.rerank(query, documents, batch_size=batch_size))

    times = []

    for run in range(3):
        start = time.perf_counter()

        scores = list(
            model.rerank(
                query,
                documents,
                batch_size=batch_size,
            )
        )

        elapsed = (time.perf_counter() - start) * 1000
        times.append(elapsed)

        print(f"Run {run + 1}: {elapsed:.2f} ms")

    print(f"Average: {sum(times) / len(times):.2f} ms")
