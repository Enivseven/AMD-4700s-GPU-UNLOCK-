# Public SVC 0x28 ABI cross-check

Date: 2026-12-14

## Sources checked

1. PSPReverse's pinned `svc_syscall_table.txt` describes PSP SVC `0x28` as “Send message to SMU and get result,” says `r0` returns a status code, but leaves the argument registers unspecified and lists SEV—not ABL—as a known caller. This is a general PSP interface description, not a complete ABL ABI or a handler disassembly.
2. ASUS server manuals' PSP Boot error-code tables identify `0x3f` as PSP sending an SMU message which the SMU reports as an error; `0x58` as an unsupported PSP-SMU message; `0x59` as an error/data corruption in the SMU response; and `0x5c` as AGESA BL not setting PSP-SMU reserved addresses through an SVC call. These are vendor-documented error names from other AMD platforms, not observations on 4700S/BC-250.

## What the cross-check adds

It independently supports the interpretation that SVC `0x28` is a PSP-mediated message/response interface with status/error handling, and that ABL has a separate SVC role for establishing reserved memory used by PSP/SMU. This fits the ABL call pattern found locally: `r0` is the message number, the other registers carry request/result pointers or arguments, and the return status is checked or logged.

It does not specify the argument structure for the 4700S/BC ABL calls, prove which message IDs are supported by their SMU, identify the actual SVC receiver, or establish that a graphics message performs the BC PMFW `0x0100b00c`/`0x0100b034` handshake. The ASUS POST codes cannot be projected onto the 4700S without evidence its firmware uses the same codes.

## Sources

- PSPReverse documentation, `svc_syscall_table.txt`, pinned revision `c70d3520b02b3be73937c9068327de2cdb5dd430`: https://github.com/PSPReverse/psp-docs/blob/c70d3520b02b3be73937c9068327de2cdb5dd430/svc_syscall_table.txt
- ASUS RS720A-E12-RS24U manual, PSP Boot error-code table (codes 0x3f, 0x58, 0x59, 0x5c): https://dlcdnets.asus.com/pub/ASUS/E22453_RS720A-E12-RS24U_UM_V2_WEB.pdf?model=RS720A-E12-RS24U#page=26

No firmware or hardware was accessed or changed as part of this source cross-check.

Follow-up: direct disassembly of three public Cezanne PSP Stage-2 binaries now shows SVC `0x28` dispatching a three-word message/argument/result tuple to a generic SMU request helper. The request shape matches the 4700S and BC ABL callsites. This supports a mediated PSP-to-SMU route as a design pattern, but does not identify the 4700S receiver or establish any GPU wake effect. Full bounded trace: `logs/abl/czn-svc28-abi-crosscheck-2026-12-14.md`.
