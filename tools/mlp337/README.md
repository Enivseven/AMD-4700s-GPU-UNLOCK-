# Chained dense inference

This research worker uses the same [Vulkan compute shader](../digits215/digits.comp) as the earlier digit classifier. The local launcher supplies a private AMD driver, submission permits, kernel progress verification and thermal monitoring. The worker alone cannot initialize a board. The input protocol differs from R328.

The SafeTensors file contains consecutive pairs named fc1.weight, fc1.bias through fcN.weight, fcN.bias. N can be 2 through 7. Weights are FP32 matrices in output-by-input order. Biases are FP32 vectors. Intermediate activations use ReLU. The last layer emits raw scores. Each JSON row contains 1 to 64 features, hidden widths are 1 to 32, final widths 1 to 10 and batch size 1 to 32. The 64 KiB file cap and 32 KiB header cap still apply. The adapter rejects nonfinite values and magnitudes above 65,536.

From this directory the following host call validates and packs a model.

```python
from model import load
packed, rows, outputs = load("model.safetensors", "inputs.json")
passes = packed[0]
assert len(packed) == 1 + 4 * (2048 + passes * 2410)
```

The first byte counts passes. Each pass has 2,410 padded FP32 parameters. The 2,048 input floats follow the first parameter block. Intermediate passes use a zero second matrix. After each fence the worker compares all hidden values and outputs with a host calculation and checks input bytes and 64 guard words. It copies the validated GPU hidden values through host-visible memory for the next pass. The final pass evaluates the last two layers together. This is a correctness experiment with CPU validation and staging overhead.

The optional training example expects 1,797 records in dataset order on standard input, each with 64 single-byte features in 0–16 and one class byte in 0–9. Compile train.c with contraction disabled and link libm. It trains on the first 1,500 examples and writes four FP32 weight/bias pairs followed by the held-out raw scores in native little-endian binary. The binary stream requires a SafeTensors header around the parameter region before use. Dataset and weights are excluded.

Save the training output as trained.bin and run python3 -I convert.py in the same directory to write deep.safetensors. The converter excludes all held-out scores.
