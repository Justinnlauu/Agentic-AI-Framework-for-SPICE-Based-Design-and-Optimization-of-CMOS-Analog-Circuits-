# FYP Presentation Guide (Plain-English Walkthrough)

> A practical, jargon-light script and slide outline for presenting this Final Year Project to professors, examiners, or classmates.

---

## 1. The 30-Second Elevator Pitch

> "Designing analog chips like amplifiers or voltage references is still mostly done by hand — an engineer tweaks transistor widths and lengths, runs a SPICE simulation, checks if the circuit met the target specs, and repeats that loop dozens or hundreds of times. For my Final Year Project, I built an AI design assistant that connects directly to industry-standard Cadence Spectre and Virtuoso. You give it a circuit and a spec sheet; it uses built-in analog design rules to size the transistors, simulates every change in real Cadence Spectre, checks if every transistor is operating safely, draws the schematic in Virtuoso, and writes a complete engineering report with all the verification graphs."

---

## 2. Suggested 6-Slide Structure (5–7 Minute Presentation)

### Slide 1 — The Problem (Why Analog IC Design Is Slow)
- Digital chips have automated synthesis tools (write code → get layout). **Analog chips don't.**
- Changing one transistor width affects gain, speed, power, voltage headroom, and stability **all at the same time**.
- Beginners and junior engineers spend days doing trial-and-error in Cadence ADE L.
- Existing black-box optimizers (like random search or basic Bayesian optimization) waste hundreds of simulations because they don't know basic circuit physics.

### Slide 2 — What We Built (The Big Picture)
- A **closed-loop AI analog circuit designer** that talks directly to **Cadence Spectre** (for real circuit simulation) and **Cadence Virtuoso** (for schematics and waveforms).
- Instead of guessing blindly, the agent uses **16 modular "skills"** — basically digital cheat-sheets encoding standard analog textbook rules (like $g_m/I_D$ sizing, Miller compensation, current mirror matching, and subthreshold zero-TC balancing).
- Every single design is backed by **real Cadence simulation files**, **Virtuoso schematics**, and an **automated 2-tab verification report** (Markdown, HTML, and Google Docs).

### Slide 3 — How It Works (4 Simple Steps)
Explain the loop in plain words:
1. **Read the Spec:** Start with a target checklist (`spec.yaml`) — e.g., Gain $\ge 60\text{ dB}$, Bandwidth $\ge 10\text{ MHz}$, Power $\le 300\ \mu\text{W}$.
2. **Simulate & Measure:** Run Cadence Spectre on the current transistor sizes and automatically extract all numbers (gain, speed, power, noise, PSRR, and whether every transistor is safely in saturation).
3. **Diagnose & Adjust (Using Physics Skills):** If a spec fails, pick the exact knob that fixes it (for example: *"gain is too low → lengthen channel $L$ to raise output resistance"*, or *"power is too high → reduce bias current"*). Keep a memory log so the agent never repeats failed guesses.
4. **Verify, Draw & Report:** Once all specs pass, check robustness ($\pm 5\%$ sizing sensitivity and `tt / ss / ff` process corners), build clean modular schematics in Virtuoso, and generate the full report with all spec-matched graphs.

### Slide 4 — How We Measure Success (No Hand-Waving)
Examiners love quantitative proof. Highlight **3 simple numbers**:
1. **Spec Violation Score (`SVS`):** `0.0000` means **100% of hard specs passed** (not "close enough" — zero violations).
2. **Design Health Score (`DHS`, 0–100):** Passing specs isn't enough if a transistor is barely in saturation or huge in area. DHS scores headroom, silicon area, power margin, bound safety, and robustness.
3. **Benchmark Comparison (560 trials vs. baselines):**
   - Our physics-guided agent hit **100% pass rate** in an average of **2.9 simulations**.
   - Standard Bayesian optimization only hit **65% pass rate** and needed **21.1 simulations** (~7× slower).
   - Random search hit **42.5% pass rate** in **37.6 simulations** (~13× slower).

### Slide 5 — Real Silicon Results on TSMC 65 nm (13 Circuits)
Show the progression from simple building blocks up to research-grade circuits — **all 13/13 passed (`SVS = 0.0000`)** on live Cadence Spectre 23.1 (TSMC 65 nm GP):
- **4 Elementary Stages:** Diode-load, Common-Source, Source Follower, Common-Gate.
- **3 Biasing Circuits:** Current Mirror, Cascode Mirror, and 3-module Beta-Multiplier.
- **5 Amplifiers:** Differential Pair, 3-module Telescopic Op-Amp, 3-module Folded-Cascode Op-Amp, 3-module Miller Op-Amp, and a 3-module 10 GHz Optical Receiver TIA.
- **Final Benchmark — Picowatt 2T Voltage Reference (compared against IEEE ICS 2026 Table 2):**
  - **Power:** `142.5 pW` (at `0.60 V`)
  - **Minimum Supply (`Min VDD`):** `0.36 V` (lower than published 65 nm / 55 nm / 130 nm benchmarks)
  - **Temperature Stability (`-40 °C` to `+85 °C`):** `20.4 ppm/°C` untrimmed
  - **Line Sensitivity:** `0.034 %/V` (~14× tighter than the 65 nm paper benchmark `0.47 %/V`)
  - **PSRR @ 100 Hz:** `-91.7 dB` | **Startup Time:** `0.73 ms` (self-starting) | **Active Area:** `39.4 µm²`

### Slide 6 — Live Demo / Takeaway
- Open any generated 2-tab `circuit_report.html` (or Google Doc) to show:
  - **Tab 1:** Block diagram, Virtuoso schematics (top + sub-modules), all spec-matched waveforms (Bode / DC / PSRR / Startup / Noise), and transistor operating-point table.
  - **Tab 2:** Complete iteration-by-iteration change log showing *why* the agent changed each transistor size.

---

## 3. Likely Examiner Questions (and Simple, Honest Answers)

1. **"Did the AI hallucinate or fake any simulation results?"**
   - *"No. Every number in our tables and graphs comes directly from parsing real Cadence Spectre PSF output files (`run.raw`). The AI only chooses transistor parameters; Spectre is the sole source of truth."*
2. **"Why not just use a standard optimizer like Bayesian optimization or genetic algorithms?"**
   - *"Because analog simulations are expensive and constraints are tightly coupled. In our 560-trial benchmark, standard Bayesian optimization took ~7× more simulations and still failed 35% of the time, while encoding basic textbook circuit physics got us to 100% pass rate in ~3 evaluations."*
3. **"Does this handle process variations (PVT corners), not just nominal?"**
   - *"Yes. Every circuit runs a ±5% sizing robustness check, and our amplifiers and final 2T voltage reference are also verified across `tt`, `ss`, and `ff` silicon corners. On the 2T reference, we also observed the real physical tradeoff noted in the literature: untrimmed `tt` hits `20.4 ppm/°C`, while `ss/ff` shifts TC due to independent native vs. standard threshold implants, which is why published chips add 1-point trimming for mass production."*
4. **"What about layout and parasitics (PEX)?"**
   - *"Right now our scope covers schematic-level sizing, Virtuoso OA schematic generation with `0` Check-and-Save errors, and pre-layout Spectre signoff. Post-layout PEX and Monte Carlo mismatch are the natural next step."*
