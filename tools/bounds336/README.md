# Private RADV texture range checks

The incremental Mesa 26.0.3 patch applies after the private R321 sampling changes. It assumes the private raw descriptor layout. Mesa AMD common ac_descriptors.c stores byte size in descriptor word 2. A valid row pitch must cover the width. The guard checks the exclusive end in texels against the byte size divided by four. For two-level blending both selected levels must fit. Rejection uses the existing zero fallback.

Run the arithmetic check in this directory with assertions enabled.

```sh
sed -e 's/^static nir_def \*$/static bool/' -e 's/return nir_iand/return *nir_iand/' guard.inc >check.inc
cc -std=c11 -O1 -Wall -Werror bounds.c -o bounds
./bounds
```

The test substitutes unsigned scalar operations for NIR builders and checks the result against a wider arithmetic expression. It does not execute GPU code. The comparison covers texture extent and pitch, selected mip base, and raw buffer length. The guard assumes the descriptor itself is readable and its address and size describe a valid allocation. It cannot validate page tables, submission ordering or allocation lifetime.
