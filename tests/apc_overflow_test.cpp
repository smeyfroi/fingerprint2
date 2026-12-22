// The real src/ApcMiniController.cpp against stubs (tests/apc_stub/): an overflow of the MIDI ring
// during a hold never changes the pad. The ring drops the newest events, so it can keep a press
// and lose its release (reliability audit, section 3: 1 Note On and 254 control changes).
#include <cstdio>
#include <memory>

#include "ApcMiniController.h"

namespace {
int failures = 0;
void check(bool ok, const char* what) {
  if (!ok) { std::fprintf(stderr, "apc_overflow_test FAILED: %s\n", what); ++failures; }
}

constexpr int PAD = 20;
constexpr int RING = 255;   // the events that the ring holds: kMidiEventBufferSize less 1

struct Rig {
  std::shared_ptr<ofxMarkSynth::Synth> synth { std::make_shared<ofxMarkSynth::Synth>() };
  ApcMiniController apc;

  Rig() { stub::nowMs = 1000; apc.onSynthDidLoad(synth); }
  void send(MidiStatus status, int a, int b) {
    ofxMidiMessage m;
    m.status = status;
    m.pitch = m.control = a;
    m.velocity = m.value = b;
    apc.newMidiMessage(m);
  }
  void press() { send(MIDI_NOTE_ON, PAD, 127); }
  void release() { send(MIDI_NOTE_OFF, PAD, 0); }
  void fader(int count) { for (int i = 0; i < count; ++i) send(MIDI_CONTROL_CHANGE, 48, i % 128); }
  // Frames of 40 ms, past the hold time.
  void run(int ms) { for (int t = 0; t < ms; t += 40) { apc.update(); stub::nowMs += 40; } }
  bool previewing() { return synth->getPerformanceNavigator().previewing; }
};
} // namespace

int main() {
  {
    Rig rig;
    check(rig.apc.isConnected(), "the stub APC connects");
    rig.press();
    rig.run(1000);
    check(rig.synth->applied == 1, "a held pad applies once");
  }
  {
    Rig rig;
    rig.press();
    rig.run(200);
    rig.release();
    rig.run(1000);
    check(rig.synth->applied == 0, "a short press applies nothing");
  }
  { // the press and 254 control changes fill the ring, and the release is lost
    Rig rig;
    rig.press();
    rig.fader(RING - 1);
    rig.release();
    rig.run(1000);
    check(rig.synth->applied == 0, "a press that survives an overflow without its release applies nothing");
    check(!rig.previewing(), "and its preview goes");
  }
  { // the hold began before the overflow
    Rig rig;
    rig.press();
    rig.run(120);
    rig.fader(RING);
    rig.release();
    rig.run(1000);
    check(rig.synth->applied == 0, "a hold from before the overflow applies nothing");
  }
  { // a full ring that dropped nothing is no overflow
    Rig rig;
    rig.press();
    rig.fader(RING - 1);
    rig.run(1000);
    check(rig.synth->applied == 1, "a full ring that lost no event keeps the hold");
  }
  { // the safeguard ends with the drain
    Rig rig;
    rig.press();
    rig.fader(RING);
    rig.release();
    rig.run(1000);
    rig.press();
    rig.run(1000);
    check(rig.synth->applied == 1, "a new press after the overflow holds as usual");
  }
  if (failures == 0) std::puts("apc_overflow_test: all checks passed");
  return failures == 0 ? 0 : 1;
}
