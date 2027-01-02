# Small FP32 model adapter

This is the host adapter and Vulkan worker used for two checked 4700S model runs. The shader is shared with [the digit model](../digits215/digits.comp). The worker is part of a supervised application. It needs the board-specific Vulkan driver, kernel health checks, and submission supervisor. These files alone do not configure a GPU or provide a standalone inference runtime.

## Model contract

SafeTensors files use little-endian F32 tensors. Exactly four tensors are accepted, plus optional string metadata.

| Tensor | Shape |
| --- | --- |
| fc1.weight | H × F |
| fc1.bias | H |
| fc2.weight | O × H |
| fc2.bias | O |

The first affine layer takes F features and produces H values. ReLU precedes the second affine layer, which produces O raw scores. F ranges from 1 to 64, H from 1 to 32 and O from 1 to 10. The JSON input is an array of 1 to 32 rows, each with F numbers. No automatic normalization is performed. The digit example uses 64 grayscale values divided by 16. The output contains logits and zero-based classes. A tie selects the first index.

The adapter accepts regular files up to 64 KiB each, headers up to 32 KiB and finite values of magnitude at most 65,536. It transposes and zero-pads weights into the existing fixed storage layout. Padded output channels are excluded from class selection. Python can validate and pack weights offline using the following call from this directory.

```python
from model import load
packed, rows, outputs = load("model.safetensors", "inputs.json")
assert len(packed) == 17832
```

The local launcher checks every activation and score against a scalar calculation before releasing results. Unsupported layouts and numerical mismatches stop the request. This adapter does not support arbitrary graphs, other activation functions or language models.
