#!/usr/bin/env python3
"""Fail-closed notice for an unimplemented 4700S GPU enablement experiment."""
import sys

print("NOT IMPLEMENTED: this script does not read or write hardware registers.")
print("The former version only printed a hypothetical SMN-aperture calculation.")
print("That calculation was not verified as a usable host access path.")
print("Static analysis shows the BC B00C/B034 sequence is a guarded power-state transition,")
print("with captured-state and follow-up dependencies; it is not a proven cold-start initializer.")
print("No complete, version-correct 4700S GPU-start payload has been established.")
print("No firmware image is generated, and no board or flash is touched.")
sys.exit(2)
