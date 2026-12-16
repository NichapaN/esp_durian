# esp_durian

Tap a durian, listen, and estimate whether it is still firm. Target board: Seeed XIAO ESP32-S3 Sense.

**Status: research prototype.** The board detects taps and streams audio. It does **not** classify
ripeness yet. Offline analysis shows tap audio carries information about firmness
([docs/findings.md](docs/findings.md)), but no model is on the device.

## What works

| Item | State |
|---|---|
| Tap detection on the board (onboard PDM mic) | works |
| Centroid and peak frequency per tap, over serial | works |
| Onboard LED (GPIO21, active low) | works |
| Live audio stream to PC with waveform and spectrogram | stream verified; plot window not yet checked |
| Green/red LEDs on GPIO4 (D3) and GPIO5 (D4) | driven by firmware, never seen lighting |
| Recording labelled taps (`tools/record.py`) | **untested** |
| Ripeness / firmness verdict | not implemented |

## Quick start

Needs Python 3.10+ and a data-capable USB-C cable. From the project folder:

    python start.py --view     # finds the board, offers to flash it if needed, opens the live viewer
    python flash.py            # or: just build and load, then check the reply

Both create `.venv-tools/` and install what they need on first run. The first build also downloads the
ESP32 toolchain, which is large. Use `python3` on Linux/macOS; `--port` overrides auto-detection.
If upload cannot connect, hold BOOT, press RESET, release BOOT.

## Recording

    .venv-tools/Scripts/python tools/record.py <port> ripe fruit07    # label, fruit id -> data/<label>/

(`.venv-tools/bin/python` on Linux/macOS. `start.py` prints the port.)

## Serial commands

115200 baud, newline terminated.

| Command | Effect |
|---|---|
| `thr N` | tap trigger level, peak sample (default 3000) |
| `range LO HI` | pass band for the spectral centroid in Hz; unset = `UNCALIBRATED` |
| `dump 1` / `dump 0` | print each tap clip as CSV |
| `stream 1` / `stream 0` | raw int16 16 kHz mono; classifier paused, no text replies |
| `scan` | blink header pins D0-D10 to find LEDs. Drives D8-D10, which the SD slot shares |
| `led` | blink the onboard LED |

LED after a tap: pass = solid 2 s, fail = three fast blinks, uncalibrated = one slow blink.
Settings are lost on reset.

The centroid `range` rule is a placeholder. It performed poorly against the dataset's ripeness labels.

## Layout

| Path | What |
|---|---|
| `start.py`, `flash.py` | find the board, load the firmware |
| `src/main.cpp` | firmware |
| `tools/` | live viewer, clip recorder, board discovery |
| `analysis/` | offline study on the Zenodo recordings |
| `docs/findings.md` | results and their limits |

## Reproduce the analysis

1. Download `dataset_clean_sound.zip` (1.6 GB) and `durian_characteristics_cleaned.csv` from
   [Zenodo 18603796](https://zenodo.org/records/18603796) into `data/zenodo/`, and unzip the audio into `data/zenodo/sound/`.
2. With Python 3.12, from the project root:

        py -3.12 -m venv .venv
        .venv/Scripts/python -m pip install -r requirements-analysis.txt
        .venv/Scripts/python analysis/prep.py     # tap clips -> data/taps.npz
        .venv/Scripts/python analysis/eval.py     # ripeness labels
        .venv/Scripts/python analysis/firm.py     # measured firmness

   `band.py`, `decay.py`, `decay2.py` and `pos.py` in `analysis/` are the follow-up studies.

## Data credit

*Multi-Modal Sensor Data for Durian Fruit Maturity Classification and Ripeness Assessment*,
University of the Philippines Mindanao, [doi:10.5281/zenodo.18603796](https://doi.org/10.5281/zenodo.18603796),
CC BY 4.0.

`dataset_clean_sound/` is a backup of the 281 iPhone recordings and `metadata.csv` from that dataset, with the audio
unchanged. The Android recordings are left out: for 105 of the 175 fruit, the same Android recording is saved under
more than one ripeness label. The firmness table, images and other files are only on Zenodo.
