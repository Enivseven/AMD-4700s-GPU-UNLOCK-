#!/usr/bin/env python3
"""Disabled, unverified historical prototype.

The original is preserved at
archive/unverified-register-prototypes/fuse-bypass-4700s.py.txt
(SHA-256 da02c966a0a10c9ee52601c66e53e448e9bf3df5c6d28a049bd637a5eac144c7).
It incorrectly treated PCI configuration space as a byte-addressable SMN
register window and attempted writes using that invalid mapping. It was never
validated on hardware. See logs/fuse-bypass-prototype-audit.md.
"""
raise SystemExit("Disabled: invalid and unverified hardware-write prototype; see logs/fuse-bypass-prototype-audit.md")
