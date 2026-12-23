# Round 56 · Exact P3 firmware and a pre-bind measurement

The earlier eight-SMU scan omitted the P3 build 0.58.6.0. The [new comparison](round56-images.tsv) uses both SMU entries from each archived C03 and P3 image, ABL0–4, UMC and the nested GOP. This compares archived releases. The running reference reports P3.00, but the complete flash contents were not read back.

* The 65,536-byte UMC firmware bodies match byte for byte, as do the decompressed ABL0 bodies. A different UMC firmware binary cannot explain the difference between these two releases. Parameters and execution paths could still differ.
* Both SMU bodies, ABL1–4 and GOP differ. The exact P3 and C03 SMU bodies contain none of the eight 32-bit literals tested in [the comparison script](round56-images.py). The sole positive in the matrix is the known ABL1 timing word on each platform. This test misses computed addresses and indirect copies.
* No historical pre-bind scratch snapshot surfaced in the BC-250 logs checked. The apparent consecutive 0x57, 0x58, 0x59 values at legacy ROM +0x72bd, +0x72ce and +0x72df belong to fixed-stride font records. They provide no evidence for register writes.

## Reference capture

The [reader](round56-prebind.py) is for an already unbound BC-250 before the first amdgpu load on a future maintenance boot. It requires PCI memory decode enabled, device 1002:13fe in D0, active runtime power and a 512 KiB BAR5. It makes two read-only observations and rechecks the driver and PCI state. It cannot detect a previous load followed by unload. Confirm the boot history independently. No driver should be removed to obtain a sample. No startup hook was installed.

Run the reader with Python 3 and BAR read permission only when those conditions already hold. Keep the boot ID and compare with a subsequent normal driver-bound capture from the same boot. A scratch 7 completion bit already set with populated inputs places the handoff before Linux amdgpu. Populated inputs with the bit clear separate input setup from completion. All four zero require a later comparison. All ones or inconsistent samples cannot establish timing. An MP0 mailbox sample alone cannot prove graphics initialization.

The [fixture test](round56-test.py) checks seven offsets, unchanged BAR data and nine rejection cases. The local machine refused capture because amdgpu was loaded. Its 13fd function remains unbound after stock discovery failed with -22. No reference reconfiguration, module change or flash was performed.
