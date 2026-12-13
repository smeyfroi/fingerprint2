#pragma once

// Holds off the power saving of macOS for as long as the object lives: the idle sleep of the
// display, the screen saver, the idle sleep of the Mac and App Nap.
//
// macOS counts keyboard and trackpad input as activity. A MIDI controller and the iPad do not
// count, so a performance looks idle to it. The long take of the reliability audit shows the
// cost: the frame rate fell 20 minutes after the last pad change, where the screen saver
// starts, and again at 30 minutes, where the display sleeps.
// (ofxMarkSynth docs/dev/reliability-audit.md, 7.1)
//
// macOS also drops the hold when the process ends, by whatever route.
class PowerHold {
public:
  PowerHold();
  ~PowerHold();
  PowerHold(const PowerHold&) = delete;
  PowerHold& operator=(const PowerHold&) = delete;

  // False when macOS returned no activity, and the hold is therefore not in place.
  bool held() const { return activityPtr != nullptr; }

private:
  void* activityPtr = nullptr;   // the activity that NSProcessInfo returned, retained
};
