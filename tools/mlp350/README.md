# Tiled dense inference on the 4700S

The worker reuses the [digit classifier shader](../digits215/digits.comp). The local launcher supplies the private Vulkan driver, checks the PCI device and queue, monitors kernel progress and cooling, and permits each submission separately. The worker alone cannot initialize a board. Each dispatch evaluates both dense stages on the GPU. The host checks all 1,344 results per dispatch and 64 guard words. It stages the checked GPU activations between dispatches.

The adapter accepts contiguous FP32 SafeTensors layers fc1.weight, fc1.bias through fcN.weight, fcN.bias. Weights are output by input. Hidden layers use ReLU and the last layer returns raw scores. Each JSON row contains 1–64 features. Hidden widths are 1–64, final widths 1–10 and batches 1–32 rows. Inputs and model files are limited to 64 KiB each with a 32 KiB header limit. Numeric inputs and parameters must be finite with magnitude at most 65,536.

Each hidden layer costs one pass up to 32 neurons or two passes up to 64. If the last hidden layer is wider than 32, add one final pass. This uses paired ReLU outputs for a signed linear result and includes the final bias once. The total must fit six passes. A 64 → 64 → 48 → 32 → 10 model needs five.

The packing protocol has changed since Round 337. The first byte gives the pass count. Each set bit in the second byte marks the second half of a layer, with pass zero in the low bit. Each pass has 2,410 padded FP32 parameters. The 2,048 input floats follow the first block. Run the offline layout checks in a scratch directory with model.py and edge.py. The optional worker argument exercises the software Vulkan reference when a CPU ICD is selected.

```sh
python3 -I edge.py
# With a software Vulkan ICD and a compiled worker
python3 -I edge.py ./mlp cpu-check first
```

These checks write synthetic edge case files in the current directory. The training example uses the same record format as [Round 337](../mlp337/). Save the binary training output as trained.bin and run python3 -I convert.py to create wide.safetensors. Dataset and trained weights are excluded.
