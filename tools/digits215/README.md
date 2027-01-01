# Handwritten digit inference on Vulkan

The classifier uses 64 inputs, 32 ReLU units and 10 output scores. Training runs on CPU. The Vulkan compute shader evaluates both dense layers and the host checks every activation and score against an independent scalar calculation, then takes the highest score. Labels stay on the host.

## Build and CPU reference

Use the [UCI Optical Recognition of Handwritten Digits dataset](https://archive.ics.uci.edu/dataset/80/optical+recognition+of+handwritten+digits) by E. Alpaydin and C. Kaynak. The dataset, weights and generated files are excluded from this directory. The preparation script verifies the archive SHA-256 and uses the original training and test partitions.

From this directory on a little-endian Linux system with Python 3, a C compiler, Vulkan headers and loader, glslang and SPIRV-Tools installed, run

```sh
curl -fLsS -o digits.zip https://archive.ics.uci.edu/static/public/80/optical+recognition+of+handwritten+digits.zip
python3 -I prepare.py
cc -O3 -Wall -Wextra -Werror -ffp-contract=off train.c -lm -o train
./train
bash build.sh
```

The measured CPU result was 1,724 correct out of 1,797 held-out samples. The tested weights had SHA-256 `39d0c7f430123f5caf8bd2933117f1ae34db72e9ab592b9bca998498a38a80dd`. Floating-point differences during training can change the weights on other hosts.

## Device checks

This client assumes the experimental render node and private Mesa setup are already working. It never loads a kernel module. The client alone has no temperature monitor. The hardware runs used an external monitor, a two-second fence timeout, a separate process timeout and kernel health checks. A timeout cannot protect against a system freeze. Avoid running on an unstable machine.

The 4700S mode requires PCI 1002:13fd as the first Vulkan device and a dedicated compute queue. The BC-250 mode checks 1002:13fe and allows a graphics-capable compute queue. The CPU reference above does not need software Vulkan. Local lavapipe failed with an LLVM compilation error.

```sh
./digits probe first
./digits gpu first >first.log 2>&1
python3 -I check.py first.log 4700S first
```

The complete evaluation used `./digits gpu all` only after a healthy first batch. Use `python3 -I check.py all.log 4700S all` to validate the captured output against the recorded run. The BC-250 control used `./digits bc250 all`. The checker expects the tested queue topology and accuracy. Results are correctness checks, not throughput measurements. The client waits 150 ms between batches.
