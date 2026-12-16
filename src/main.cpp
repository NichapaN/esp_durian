// Durian tap detector: XIAO ESP32-S3 Sense, onboard PDM mic. NOT a trained classifier yet:
// it computes the spectral centroid of each tap and reports UNCALIBRATED until a band is set.
// Verdict LEDs: onboard GPIO21 (active LOW); optional external green GPIO4 / red GPIO5.
// Serial commands: see README.md.
#include <Arduino.h>
#include <driver/i2s.h>
#include <arduinoFFT.h>

constexpr int GREEN = 4, RED = 5;          // D3, D4 on the XIAO header
constexpr int FS = 16000, BLK = 256, PRE = 1024, CLIP = 8192, NFFT = 4096;

// Legacy I2S driver (Arduino-esp32 2.x). In PDM RX mode ws_io_num carries the PDM clock.
static size_t rd(void *b, size_t n, TickType_t t = portMAX_DELAY) { size_t got = 0; i2s_read(I2S_NUM_0, b, n, &got, t); return got; }
static int16_t clip[CLIP], blk[BLK];
static double re[NFFT], im[NFFT];
int thr = 3000;                  // onset: peak |sample| in a block. ponytail: fixed level, no noise-floor tracking
float lo = 0, hi = 0;            // pass band (Hz) on centroid; 0/0 = uncalibrated
bool dump = false, stream = false;  // stream: raw int16 16 kHz mono over serial (see tools/view.py)

void setup() {
  Serial.setTxBufferSize(4096);
  Serial.begin(115200);
  pinMode(GREEN, OUTPUT); pinMode(RED, OUTPUT);
  i2s_config_t c = {};
  c.mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_RX | I2S_MODE_PDM);
  c.sample_rate = FS; c.bits_per_sample = I2S_BITS_PER_SAMPLE_16BIT;
  c.channel_format = I2S_CHANNEL_FMT_ONLY_LEFT; c.communication_format = I2S_COMM_FORMAT_STAND_I2S;
  c.dma_buf_count = 8; c.dma_buf_len = BLK;
  i2s_pin_config_t pins = {};
  pins.mck_io_num = pins.bck_io_num = pins.data_out_num = I2S_PIN_NO_CHANGE;
  pins.ws_io_num = 42; pins.data_in_num = 41;        // CLK, DATA
  if (i2s_driver_install(I2S_NUM_0, &c, 0, NULL) != ESP_OK || i2s_set_pin(I2S_NUM_0, &pins) != ESP_OK) {
    Serial.println("I2S init failed"); for (;;) { digitalWrite(RED, !digitalRead(RED)); delay(100); }
  }
  Serial.println("ready. cmds: dump 1|0, range lo hi, thr n");
}

void cmd() {
  String s = Serial.readStringUntil('\n'); s.trim();
  if (s == "scan") {   // blink each free XIAO S3 header pin 3 s (toggles, so either LED polarity shows)
    const int gp[] = {1, 2, 3, 4, 5, 6, 43, 44, 7, 8, 9};   // D0..D10; D8-D10 (7,8,9) are also the Sense SD slot
    for (int i = 0; i < 11; i++) {
      Serial.printf("D%d = GPIO%d\n", i, gp[i]); pinMode(gp[i], OUTPUT);
      for (int k = 0; k < 12; k++) { digitalWrite(gp[i], k & 1); delay(250); }
      digitalWrite(gp[i], 0); pinMode(gp[i], INPUT);
    }
    Serial.println("scan done"); return;
  }
  if (s == "stream 1") { stream = true; return; }   // no text reply: the link carries only audio now
  if (s == "led") {    // onboard user LED, GPIO21, active LOW: 5 blinks
    pinMode(21, OUTPUT);
    for (int k = 0; k < 10; k++) { digitalWrite(21, k & 1); delay(300); }   // k even = LOW = on
    digitalWrite(21, 1); Serial.println("led done"); return;
  }
  if (s == "stream 0") stream = false;
  if (s.startsWith("dump")) dump = s.endsWith("1");
  else if (s.startsWith("thr")) thr = s.substring(3).toInt();
  else if (s.startsWith("range")) { sscanf(s.c_str(), "range %f %f", &lo, &hi); }
  Serial.printf("dump=%d thr=%d range=%.0f..%.0f\n", dump, thr, lo, hi);
}

// Onboard LED (GPIO21, active LOW) as verdict: pass = solid 2 s, fail = 3 fast blinks, uncalibrated = 1 slow blink
void indicate(bool uncal, bool pass) {
  int n = uncal ? 1 : pass ? 1 : 3, on = uncal ? 600 : pass ? 2000 : 120, off = uncal ? 0 : 120;
  pinMode(21, OUTPUT);
  for (int i = 0; i < n; i++) { digitalWrite(21, 0); delay(on); digitalWrite(21, 1); delay(off); }
}

void classify() {
  // Hann-windowed FFT of the 4096 samples after the pre-trigger; centroid over 100..4000 Hz
  for (int i = 0; i < NFFT; i++) { re[i] = clip[PRE + i] * (0.5 - 0.5 * cos(2 * PI * i / (NFFT - 1))); im[i] = 0; }
  ArduinoFFT<double> fft(re, im, NFFT, FS);
  fft.compute(FFTDirection::Forward); fft.complexToMagnitude();
  double num = 0, den = 0, pk = 0; int pki = 0;
  for (int k = 100 * NFFT / FS; k < 4000 * NFFT / FS; k++) {
    double f = (double)k * FS / NFFT; num += f * re[k]; den += re[k];
    if (re[k] > pk) { pk = re[k]; pki = k; }
  }
  float cen = den > 0 ? num / den : 0, peakHz = (float)pki * FS / NFFT;
  bool uncal = (hi <= lo), pass = cen >= lo && cen <= hi;
  Serial.printf("TAP centroid=%.0f peak=%.0f Hz -> %s\n", cen, peakHz, uncal ? "UNCALIBRATED" : pass ? "PASS" : "FAIL");
  indicate(uncal, pass);
  for (int n = 0; n < (uncal ? 3 : 1); n++) {        // uncalibrated: blink both so it's never mistaken for a verdict
    digitalWrite(GREEN, uncal || pass); digitalWrite(RED, uncal || !pass);
    delay(uncal ? 150 : 2000);
    if (uncal) { digitalWrite(GREEN, 0); digitalWrite(RED, 0); delay(150); }
  }
  digitalWrite(GREEN, 0); digitalWrite(RED, 0);
}

void loop() {
  if (Serial.available()) cmd();
  static int16_t hist[PRE]; static int hn = 0;
  if (rd(blk, sizeof blk) < sizeof blk) return;
  int pk = 0; for (int i = 0; i < BLK; i++) pk = max(pk, abs((int)blk[i]));
  if (stream) {   // forward whole blocks only (keeps byte alignment); LED blinks on taps without blocking
    static uint32_t tapAt = 0;
    if (Serial.availableForWrite() >= (int)sizeof blk) Serial.write((uint8_t *)blk, sizeof blk);
    if (pk >= thr) tapAt = millis();
    pinMode(21, OUTPUT); digitalWrite(21, !(tapAt && millis() - tapAt < 100));   // active LOW
    return;
  }
  if (pk < thr) {                                  // idle: keep last PRE samples as pre-trigger
    memmove(hist, hist + BLK, (PRE - BLK) * 2); memcpy(hist + PRE - BLK, blk, BLK * 2); hn = 1;
    return;
  }
  memcpy(clip, hist, PRE * 2); memcpy(clip + PRE, blk, BLK * 2);
  int n = PRE + BLK;
  while (n < CLIP) { rd(clip + n, BLK * 2); n += BLK; }
  if (dump) { Serial.print("CLIP"); for (int i = 0; i < CLIP; i++) { Serial.print(','); Serial.print(clip[i]); } Serial.println(); }
  classify();
  delay(500); while (rd(blk, sizeof blk, 0) > 0) {}   // let the ring die away, flush
  memset(hist, 0, sizeof hist);
}
