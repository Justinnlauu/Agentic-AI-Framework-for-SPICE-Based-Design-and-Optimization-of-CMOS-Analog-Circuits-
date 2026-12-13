# Analog Circuit Benchmarks

Store versioned, clean circuit specifications (`spec.yaml`) and parameterized Spectre testbenches (`dut.scs`, `tb.scs`) here, organized by complexity tier:

- `tier1/` — Basic building blocks (2T / cascode current mirror, common-source stage, differential pair)
- `tier2/` — Core op-amps & comparators (5T OTA, two-stage Miller op-amp, StrongARM comparator)
- `tier3/` — High-speed / wideband & multi-stage systems (10G optical RX TIA + limiting amplifier, bandgap reference)

> **Rule:** Never commit raw Spectre outputs (`.raw`, `.psf`, `.log`, `.out`, waveforms, plots) or proprietary PDK model files here. Live optimization runs belong in gitignored `optimization/`.
