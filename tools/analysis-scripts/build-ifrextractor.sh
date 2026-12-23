#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
export RUSTUP_HOME="$ROOT/tools/rustup"
export CARGO_HOME="$ROOT/tools/cargo"
export CARGO_TARGET_DIR="$ROOT/tools/ifrextractor-target"
export PATH="$CARGO_HOME/bin:$PATH"
rustup toolchain install 1.100.0 --profile minimal
rustup default 1.100.0
cargo build --release --locked --manifest-path "$ROOT/sources/IFRExtractor-RS/Cargo.toml"
"$CARGO_TARGET_DIR/release/ifrextractor" --version
