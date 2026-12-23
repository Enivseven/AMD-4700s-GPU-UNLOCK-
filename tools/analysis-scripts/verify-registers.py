#!/usr/bin/env python3
"""Disabled historical probe: PCI config space is not an SMN window.

Original preserved at archive/unverified-register-prototypes/verify-registers.py.txt
(SHA-256 1a8ef0662d7290baa96de8e63484160b159ccf0d42aa0e675bef036c4b56150f).
The original attempted reads beyond PCI config space and could not verify the
named SMN registers. See logs/fuse-bypass-prototype-audit.md.
"""
raise SystemExit("Disabled: invalid SMN read prototype; see logs/fuse-bypass-prototype-audit.md")
