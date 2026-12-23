# SVC 0x28 cross-check against the AMD-SP ABL loader

Date: 2026-12-14

The locally preserved `dayzerosec/AMD-SP-Loader` repository, pinned at commit `0d9e7d40fbdb234c15840c2dfa9ef0feabf65276`, contains `data/syscalls.json`. Its decimal syscall key `40` (hex `0x28`) is named `_SVC_SMU_MSG`; the argument list is empty. The loader README explicitly warns that names prefixed with `_` are unofficial/guessed and that the syscall dictionary needs further reverse engineering. Thus this is a second community static label consistent with PSPReverse's more descriptive `Send message to SMU and get result`, but it is not an authoritative ABI or implementation.

The local 4700S/BC ABL disassemblies independently show actual calls to SVC `0x28`; the call arguments are visible at each ABL call site. For example, the graphics helper puts message ID `0x0b` in `r0`, caller mode in `r1`, and a result-buffer pointer in `r2`. The dictionary does not describe these registers, prove the receiver, or establish which message IDs that service accepts. In particular, it does not demonstrate that SVC `0x28` executes the BC PMFW-local `0x0100b00c`/`0x0100b034` handshake.

The AMD copyright Cezanne `bl_syscall_public.h` linked from that repository does not list a public SVC `0x28` macro. That header covers a different public Boot Loader interface and does not invalidate the community ABL annotation; it illustrates that syscall tables are interface/context-specific and incomplete.

Sources:
- Pinned repository: https://github.com/dayzerosec/AMD-SP-Loader/tree/0d9e7d40fbdb234c15840c2dfa9ef0feabf65276
- Dictionary: https://github.com/dayzerosec/AMD-SP-Loader/blob/0d9e7d40fbdb234c15840c2dfa9ef0feabf65276/data/syscalls.json
- Loader caveat: https://github.com/dayzerosec/AMD-SP-Loader/blob/0d9e7d40fbdb234c15840c2dfa9ef0feabf65276/README.md
- Cezanne public header: https://github.com/sameershaik/coreboot_beagle-xM/blob/main/src/vendorcode/amd/fsp/cezanne/include/bl_uapp/bl_syscall_public.h

No firmware or hardware was accessed or changed.
