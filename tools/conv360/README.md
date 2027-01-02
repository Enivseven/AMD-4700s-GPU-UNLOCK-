# Small convolutional networks on the 4700S

This adapter extends the [Round 350 dense worker](../mlp350/). It keeps the worker, GPU shader, per-submission authorization and output validation unchanged. The host expands shared filters to a sparse weight matrix. The GPU computes the dot products, bias and ReLU. Host code stages intermediate tiles and independently checks the results. This prioritizes correctness over performance and spends extra work on zeros.

## Model format

SafeTensors files use contiguous finite FP32 weights and biases. Each convolution uses the tensor pair conv1.weight and conv1.bias, then conv2.weight and conv2.bias if present, with consecutive indices. Weights have shape [output channels, input channels, kernel height, kernel width]. The operation is 2D cross-correlation with symmetric zero padding followed by ReLU. Each input and output has at most 64 total features. Channels, height and width are flattened in that order. The dense suffix starts at fc1 and ends with a linear output. At least one dense layer is required. The existing six-pass and 32-example limits apply.

Example SafeTensors metadata for six 4×4 filters with stride two over 8×8 grayscale input follows.

```json
{"__metadata__":{"architecture":"conv2d-relu-v1","input_chw":"1,8,8","conv1.stride":"2"}}
```

Per-layer stride accepts 1 through 4 and defaults to 1. Padding accepts 0 through 3, must be smaller than each kernel dimension, and defaults to zero. All metadata values are strings. Grouping, dilation, pooling, and arbitrary graphs are unsupported.

## Offline validation

Run `python3 -I layout.py` in this directory. The test compares expanded results with an input-centric calculation and checks invalid model rejection.

The optional training example expects 1,797 rows of 65 unsigned bytes on stdin. The first 64 bytes are 8×8 pixels ranging from 0 to 16, followed by a digit label. Use the same row order for training and evaluation. The first 1,500 rows train the model. The remainder are evaluated directly.

```sh
cc -std=c11 -O2 -ffp-contract=off train.c -lm -o train
./train < digits.bin > trained.bin
python3 -I convert.py
```

The converter emits conv.safetensors. The separate direct convolution scores occupy the final 2,970 little-endian FP32 values in trained.bin. The model input is a JSON list of up to 32 flattened rows, with pixels divided by 16. The dataset and local hardware launcher are not included.
