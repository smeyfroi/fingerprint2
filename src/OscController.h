#pragma once

#include <array>
#include <map>
#include <cstdint>
#include <memory>
#include <string>
#include <vector>

#include "ofParameter.h"
#include "ofEvent.h"
#include "ofxOsc.h"
#include "gui/panels/IntentSurfaceInfo.h"

#include "MemoryReadyPolicy.h"
#include "OscGuardedReceiver.h"
#include "OscSendThread.h"
// For kAudibleAlphaEpsilon: the iPad's "audible" boundary IS the Korg's.
#include "NanoKontrol2Controller.h"

namespace ofxMarkSynth {
  class Synth;
  class AgencyControllerMod;
}

/// Receives OSC from a TouchOSC iPad surface and drives MarkSynth parameters,
/// and echoes current state back so the surface stays in sync (e.g. when a new
/// config loads, or another controller / the GUI moves a parameter).
///
/// Surface <-> parameter map. All values are normalised 0..1 on the wire and
/// scaled to each parameter's [min,max] here, exactly like the MIDI controllers:
///   /layer/<i>/alpha    fader   -> layer i composite alpha
///   /layer/<i>/pause    toggle  -> layer i pause
///   /layer/<i>/name     (out)   -> layer i name (relabels the surface strip)
///   /layer/<i>/state    (out)   -> int 0..7, the strip's R/M/S lamps packed as
///                                   kStripExists|kStripParked|kStripAudible —
///                                   the same three facts the nanoKONTROL2 lights
///                                   (see the constants below). Delta-tracked and
///                                   pushed the instant it changes, unlike alpha
///                                   and pause; safe to push promptly because no
///                                   interactive widget binds it, so it can never
///                                   fight the performer's finger.
///   /master/alpha       fader   -> master composite alpha
///   /intent/<i>         fader   -> intent pole i (0..6: Dense Sparse Still Agitated
///                                   Persistent Ephemeral Chaotic)
///   /intent/strength    fader   -> master intent strength
///   /synth/agency       fader   -> "LiveAgency"
///   /synth/audiogain    fader   -> "AudioResp"
///   /synth/motiongain   fader   -> "VideoResp"
///   /agency/level       (out)   -> overall agency level (read-only meter)
///   /agency/<i>/budget  (out)   -> agency controller i budget (read-only meter)
///   /agency/<i>/armed   (out)   -> agency controller i armed (budget >= threshold)
///   /agency/<i>/name    (out)   -> agency controller i name
///   /agency/<i>/force   button  -> force-trigger agency controller i
///   /mix/heading        (out)   -> "GROUPS" (chains manifest) or "LAYERS"
///   /input/<i>/gain     fader   -> audio source i analysis-path trim, 0..1 on the
///                                   wire = -kInputTrimRangeDb..+kInputTrimRangeDb
///   /input/<i>/reset    button  -> trim back to the session file's value
///   /input/<i>/name|db|active (out) source id, "+1.5 dB" readout, slot shown
///   /input/<i>/level    (out)   -> post-trim analysis RMS, streamed with agency
///   /loop/record        button  -> LOOP starts a loop, STOP LOOP closes it, NEW LOOP
///                                   replaces it
///                                   (the session's 'loopOf' lane; see Looper.hpp)
///   /loop/stop          button  -> STOP the loop, or PLAY the held one from its top
///   /loop/level         fader   -> the loop's level in the musician's monitor
///   /loop/active        (out)   -> 1 when the session has a looper lane
///   /loop/state         (out)   -> int 0 empty, 1 recording, 2 looping, 3 stopped
///   /loop/length        (out)   -> "12.3 s": captured so far, or the loop's length
///   /loop/pos           (out)   -> playhead 0..1 (while recording: of the 60 s maximum)
///
/// Fingerprints (the PRINTS tab; the artist's desk, see ofxMarkSynth docs/dev/fingerprints.md).
/// The settings are the desk's, shared with the GUI's Fingerprints section:
///   /fingerprint/<i>/fire   button -> fire the fingerprint in slot i with the desk's settings
///   /fingerprint/stop       button -> stop the ones playing
///   /fingerprint/size       fader  -> its size, 0..1 on the wire = the least size..its own size
///   /fingerprint/opacity    fader  -> how strong its ink is laid
///   /fingerprint/carrier i  button -> 0 auto, k the k-th drawn layer of the world now playing
///   /fingerprint/place i    button -> a cell of the 5 x 5 square over the canvas, row-major from
///                                   the top left; under 0, where it was drawn. Two floats in
///                                   place of the int are x and y as fractions of the canvas
///   /fingerprint/asdrawn    button -> back to where it was drawn
///   /fingerprint/<i>/active|name|length (out) slot shown, its name, "6.9 s"
///   /fingerprint/<i>/playing (out)  -> how far through it is, 0..1; 0 when it is not playing
///   /fingerprint/carriers   (out)   -> ONE msg: int chosen (0 auto), then 8 names ("AUTO"
///                                   first, "" for no layer), then 8 ints (0 none, 1 shows,
///                                   2 hidden)
///   /fingerprint/place      (out)   -> int: the cell chosen, -1 where it was drawn
///   /fingerprint/status     (out)   -> one line: how many are loaded or playing, or asleep
///
/// Set-pages grid surface (the SET tab; only live while the Synth has a set):
///   /grid/press  i i    button  -> press the cell at (x, y=0..7) if assigned
///   /grid/release i i   button  -> the finger lifts: held 400 ms applies the cell,
///                                   a shorter press only shows its preview
///   /grid/page   i      button  -> switch to 1-based page i (clamped)
///   /grid/home   trig   button  -> load the set's designated home config
///   /grid/cells  (out)          -> ONE msg, 64 int32 (row-major y=0..7, x=0..7):
///                                   the cell's authored 0xRRGGBB, undimmed; 0 for
///                                   an unassigned pad. The surface styles it from
///                                   /grid/state, so a screen gets its own tiers.
///   /grid/state  (out)          -> ONE msg, 64 int32: kPad* tier + kPadActive*
///   /grid/labels (out)          -> ONE msg, 64 strings: pad name, ASCII, <= 2
///                                   lines joined by '\n'
///   /grid/quadrants (out)       -> int current quadrant (0 NW 1 NE 2 SW 3 SE, -1
///                                   none), then 4 quadrant names
///   /grid/now    (out)          -> one line: quadrant | pad | page
///   /grid/pages  (out)          -> int page count, int 1-based current page,
///                                   then one name per page
///
/// The receiver is polled on the main thread from update(). ofxOscReceiver does
/// its own socket threading and getNextMessage() is synchronous, so unlike the
/// MIDI controllers no lock-free ring buffer is needed. The iPad's address is
/// learned from the first inbound packet, so there is no hard-coded client IP.
/// A datagram that is not OSC is dropped and counted (OscGuardedReceiver.h). A
/// message with a value that is not a finite number is ignored whole. update()
/// says both in the log, at most once in kIgnoredLogIntervalMs each.
///
/// Outbound messages are built here on the main thread (the synth reads must
/// stay on it) but sent from OscSendThread, so no socket call runs on the
/// render thread.
///
/// Works alongside MidiController (LC XL3), ApcMiniController and
/// NanoKontrol2Controller.
class OscController {
public:
  static constexpr int kReceivePort = 8000;  // iPad  -> here
  static constexpr int kSendPort    = 9000;  // here  -> iPad
  static constexpr int kSurfaceLayers = 7;   // layer strips on the surface (hardware-bounded)
  static constexpr int kAgencySlots   = 8;   // agency-controller slots (LIVE tab, 4x2)
  static constexpr int kInputSlots    = 4;   // audio-source trims on the LIVE tab
  static constexpr int kFingerprintSlots = 12;  // fingerprint buttons on the PRINTS tab (4 x 3)
  static constexpr int kCarrierSlots  = 8;   // AUTO and up to 7 drawn layers
  static constexpr int kPlaceGrid     = 5;   // the place square is this many cells a side
  static constexpr float kInputTrimRangeDb = 12.0f;  // fader spans +/- this
  // The level meter's full scale: the top of the RMS window the calibrated
  // configs map (AudioDataSource MaxRms ~0.4), so a full meter = "as loud as
  // the analysis expects anything to get".
  static constexpr float kInputMeterFullRms = 0.4f;
  static constexpr int kMaxSurfacePages = 16;  // page buttons on the SET tab (set max)
  // Characters per line the surface's name labels hold before wrapping.
  static constexpr std::size_t kStripNameLineChars = 10;
  static constexpr std::size_t kPadNameLineChars = 10;
  static constexpr uint64_t kIndicatorIntervalMs = 200;   // 5 Hz read-only indicator stream
  static constexpr uint64_t kFullSyncIntervalMs  = 2000;  // re-push all control state every ~2 s
  static constexpr uint64_t kIdleGuardMs         = 1500;  // ...but only while the surface is quiet
  static constexpr double   kSlowUpdateWarnMs    = 4.0;   // update() longer than this logs a breakdown
  static constexpr uint64_t kIgnoredLogIntervalMs = 10000; // what the app did not take is said this often at most
  // The surface pings /sync every 2 s. With nothing from it for this long it counts as gone and
  // the IPAD lamp goes out: 2 pings can be lost on the way before the lamp is wrong.
  static constexpr uint64_t kSurfaceSilenceMs    = 5000;

  // === Per-strip R/M/S state (/layer/<i>/state) ===
  // The nanoKONTROL2's per-strip cue grammar, packed into one int so the iPad can
  // read all three lamps from a single message: R lit = the strip EXISTS, M lit =
  // the chain is PARKED, S lit = the chain is AUDIBLE. The values a surface
  // actually sees: 0 = no strip here, 1 = armed and waiting (running but silent —
  // the state the crossover gesture is aiming at), 5 = playing, 3 = parked,
  // 7 = parked with its picture still held on screen.
  //
  // Alpha and pause already travel separately, but only on the three
  // sendCurrentState() occasions — up to ~2 s stale, and suppressed entirely
  // while the performer is touching the surface — and the iPad would have to
  // derive the three states from two interactive widgets' values to read them.
  // This address carries the resolved answer instead, so the surface renders it
  // directly.
  static constexpr int kStripExists  = 1 << 0;   // R
  static constexpr int kStripParked  = 1 << 1;   // M
  static constexpr int kStripAudible = 1 << 2;   // S
  // Deliberately the Korg's own threshold, not a copy: the two surfaces must
  // agree on where audible begins, or the same strip would read differently on
  // the iPad and on the hardware.
  static constexpr float kAudibleAlphaEpsilon = NanoKontrol2Controller::kAudibleAlphaEpsilon;

  // Set-pages grid (tab 2). All 8 rows are cell rows (y=7 released 2026-07-31 —
  // paging moved to hardware/GUI pager buttons; this surface already had its own
  // explicit page/home buttons, which stay).
  static constexpr int kGridCols = 8;
  static constexpr int kGridRows = 8;
  static constexpr int kGridCellCount = kGridCols * kGridRows;  // 64
  // A memoryDependent cell is READY once the MemoryBank has collected this many
  // textures; until then its colour is dimmed (mirrors ApcMiniController's policy
  // so the iPad and the pads agree). No pulsing — the dim IS the "not ready" cue.
  static constexpr int kMemoryReadyThreshold = MemoryReadyPolicy::kReadyThreshold;
  static constexpr float kMemoryDimFactor = MemoryReadyPolicy::kDimFactor;
  // At-rest cells dim to the same tier as the APC pads (mirrors
  // ApcMiniController::kSetCellRestDimFactor, 2026-08-30) so the ACTIVE pad —
  // the last-landed press — reads as LIT at its full authored colour. This
  // surface receives colour only (no border/white layer; it never had a
  // loaded-config indicator), so full-vs-dim IS the whole played-pad affordance.
  static constexpr float kSetCellRestDimFactor = 0.55f;
  // Snapshot/scene cells scoped to a NOT-loaded family (Cell::config carries
  // the stem; the engine refuses the press) dim to the same foreign tier as
  // the APC pads (mirrors ApcMiniController::kForeignDimFactor, 2026-08-30) —
  // colour is this surface's only channel, so the dim IS the "enter that
  // family first" affordance. Config cells are exempt: they are the doors.
  static constexpr float kForeignDimFactor = 0.30f;

  // /grid/state tiers. The surface, not the host, decides what each looks like,
  // because the APC's LED dims read as near-black on a screen.
  static constexpr int kPadEmpty       = 0;  // unassigned
  static constexpr int kPadHere        = 1;  // in the current quadrant (or no quadrant is current)
  static constexpr int kPadElsewhere   = 2;  // in another quadrant of this page
  static constexpr int kPadUnavailable = 3;  // foreign-scoped, or waiting for memory
  static constexpr int kPadActive      = 8;   // + the last-landed press, pose intact
  static constexpr int kPadActiveBroken = 16; // + the last-landed press, pose since moved

  OscController();
  ~OscController();

  // Lifecycle (fanned out from ofApp, mirroring the MIDI controllers).
  void update();
  void exit();
  void onSynthDidLoad(const std::shared_ptr<ofxMarkSynth::Synth>& synthPtr);
  void onSynthWillUnload();

  bool isListening() const { return listening; }
  // True while a surface (the iPad) sends: it has sent a packet, so the app knows where to
  // answer, and the last one came within kSurfaceSilenceMs. The IPAD lamp of the GUI shows it.
  bool hasSurface() const { return senderReady && surfaceHeard_; }
  // Off for a launch that must leave the surface's port alone and take no moves from it
  // (--no-osc): a take replayed or a fingerprint captured while the rig may be in use beside it.
  void setEnabled(bool on) { enabled = on; }
  // Other ports than the surface's, before the first synth loads (--osc-ports): for a launch
  // that takes OSC from a test client while the iPad keeps its own.
  void setPorts(int receive, int send) { receivePort_ = receive; sendPort_ = send; }

private:
  std::shared_ptr<ofxMarkSynth::Synth> synthPtr;
  // Measured intent surface for the active config — feeds the /intent/impacts
  // broadcast so the iPad can mirror the GUI's impact colouring.
  ofxMarkSynth::IntentSurfaceInfo surfaceInfo;

  OscGuardedReceiver receiver;
  OscSendThread  sender;
  bool enabled     = true;
  int receivePort_ = kReceivePort;
  int sendPort_    = kSendPort;
  bool disabledLogged = false;
  bool listening   = false;
  bool senderReady = false;
  std::string remoteHost;   // learned from the first inbound packet

  // /intent/0../7 in on-screen order; resolved by name against the intent group.
  static const std::array<std::string, 7> kIntentNames;

  bool startReceiver();
  int pollIncoming();  // returns the number of non-/sync messages handled

  // Whether the surface still sends. The time is that of the poll on the main thread, so a
  // frame that stalls (a grid change) reads the pings that queued meanwhile before it judges.
  uint64_t lastInboundMs_ = 0;    // the last message of any kind, /sync too
  bool surfaceHeard_ = false;
  bool surfaceWentSilent_ = false;
  void watchSurface();

  // What the port received and the app did not take, counted until the log says it: the first
  // at once, then at most once in kIgnoredLogIntervalMs, so a device that keeps sending cannot
  // fill the log.
  struct Unsaid {
    uint64_t count = 0;
    std::string last;       // what the log says about the last one
    bool said = false;      // the log has had a line before
    uint64_t saidMs = 0;
    bool due(uint64_t nowMs, bool atOnce) const {
      return count > 0 && (atOnce || !said || nowMs - saidMs >= kIgnoredLogIntervalMs);
    }
    void clear(uint64_t nowMs) { count = 0; said = true; saidMs = nowMs; }
  };
  Unsaid dropped_;     // datagrams that are not OSC (OscGuardedReceiver.h)
  Unsaid notFinite_;   // messages with a value that is not a finite number
  void reportIgnored(bool atOnce = false);
  void handleMessage(const ofxOscMessage& m);

  // Target resolution (nullptr if absent in the current config).
  ofParameter<float>* layerAlphaParam(int i);
  ofParameter<float>* intentParam(int i);
  ofParameter<float>* intentStrengthParam();
  ofParameter<float>* synthParam(const std::string& namePrefix);

  void setNormalized(ofParameter<float>& p, float norm);
  void setLayerPause(int i, bool paused);

  // Outbound state echo (keeps the surface in sync).
  void ensureSender(const std::string& host);
  void sendCurrentState();
  // Slow "tempo sync": periodically re-push the full control state so GUI/MIDI
  // edits reach the surface, gated so it never fights an in-flight iPad drag.
  bool maybePeriodicSync();  // true when it pushed the full state
  // Every outbound message goes through here, so update() can report how much
  // of a slow frame was serialising and queueing versus the reads around them.
  void send(const ofxOscMessage& m);
  int sendCount_ = 0;
  double sendMs_ = 0.0;
  void sendFloat(const std::string& addr, float value);
  void sendString(const std::string& addr, const std::string& value);
  void sendInt(const std::string& addr, int value);
  static float normOf(ofParameter<float>& p);

  // Per-strip R/M/S state tracker. Like maybeActiveCellResync, this polls each
  // update() and pushes only what changed — the ~2 s periodic re-push is far too
  // slow for a lamp, and pause/alpha changes made on the Korg or in the GUI reach
  // the iPad no other way while the performer is working the surface. `force`
  // re-sends every strip regardless (used by sendCurrentState, so a fresh config
  // or a newly-connected surface starts from a known state). -1 is the "nothing
  // sent yet" sentinel, which no real state can equal.
  void maybeStripStateResync(bool force = false);
  std::array<int, kSurfaceLayers> lastStripState_;   // filled with -1 by the ctor

  // Set-pages grid surface. sendGridState() pushes the two /grid outbound
  // messages (cells + current page); it is folded into sendCurrentState so the
  // grid stays in sync on every full-state push, re-fired on page change via
  // the RAII listener below, and re-fired promptly when the active pad moves
  // (maybeActiveCellResync). isMemoryReady() gates the memory-dependent dimming.
  void sendGridState();
  bool isMemoryReady() const;
  // The 4x4 quarter (0 NW, 1 NE, 2 SW, 3 SE) the performer is in on the
  // current page: the active pad's, else the loaded config's, else -1.
  int currentQuadrant() const;
  std::string quadrantName(int q) const;
  // Active-pad tracker: SetController has no activeCellChanged event, so
  // update() polls Synth::getActiveSetCell() / isActiveSetCellPoseIntact() and
  // re-pushes the grid the moment the last-landed cell moves or its scene pose
  // breaks — the ~2 s periodic resync would leave the played pad dim too long
  // for a live surface. page = -1 means nothing was active.
  void maybeActiveCellResync();
  int lastActiveCellPage_ = -1;
  int lastActiveCellX_ = -1;
  int lastActiveCellY_ = -1;
  bool lastActiveCellIntact_ = true;
  // RAII subscription to SetController::pageChanged (a MULTI-listener ofEvent):
  // re-registered on each config load, which replaces only our own slot. The
  // lambda re-sends the grid state; it checks synthPtr/senderReady so a fire
  // during an unloaded window is a safe no-op.
  ofEventListener pageChangedListener_;

  // Agency indicators (read-only meters streamed at 5 Hz) + Force triggers.
  std::vector<std::string> agencyModNames_;  // slot order (sorted), cached per config
  uint64_t lastStreamMs_   = 0;
  uint64_t lastFullSyncMs_ = 0;  // last periodic full-state re-push
  uint64_t lastControlInMs_ = 0; // last non-/sync inbound; gates the re-push
  void cacheAgencyMods();

  // Audio-source trims (LIVE tab). Slot order = source id order; the baseline
  // is the trim each source had when this controller first saw it, i.e. the
  // session file's inputGainDb, so reset means "back to the rig as authored".
  std::vector<std::string> inputIds_;
  std::map<std::string, float> inputBaselineDb_;
  void cacheInputs();
  void sendInputState();
  void streamInputLevels();
  void setInputTrim(int slot, float db);
  void sendLoopState();
  void streamLoop();
  // The fingerprint desk. A press or a fader moves the desk in the engine; the lamps (carrier
  // row, place cell, status line) are tracked here and pushed when they change, so a move made
  // in the GUI reaches the surface too, and no fader is echoed under a finger.
  void handleFingerprint(const ofxOscMessage& m);
  void sendFingerprintState();
  void streamFingerprints();
  std::string lastCarriers_;
  int lastPlaceCell_ = -2;        // -2: nothing sent yet (-1 is "where it was drawn")
  std::string lastFingerprintStatus_;
  std::array<float, kFingerprintSlots> lastPlaying_ {};
  void streamIndicators();
  std::shared_ptr<ofxMarkSynth::AgencyControllerMod> agencyMod(int slot);
};
