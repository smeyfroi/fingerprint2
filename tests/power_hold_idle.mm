// power_hold_idle.mm - does the app's power hold keep the screen saver and the display sleep away?
//
// This program takes the hold that the app takes (src/PowerHold.mm) and then watches the Mac.
// Build it from the host folder:
//
//   clang++ -std=c++17 -fobjc-arc -framework AppKit -framework CoreGraphics \
//     -Isrc src/PowerHold.mm tests/power_hold_idle.mm -o /tmp/power_hold_idle
//
// Run it and leave the keyboard and the trackpad alone:
//
//   /tmp/power_hold_idle 40
//
// The number is the minutes to watch. Give a time longer than the display sleep time of the Mac
// (System Settings, Lock Screen). Every 15 s it prints the seconds since the last keyboard or
// trackpad input, whether the display sleeps and whether the screen saver runs. It ends at once
// with status 1 when the screen saver starts or the display sleeps. At the end of the time it
// prints the longest time with no input and ends with status 0. That time must pass both of the
// Mac's limits for the result to count.
//
// With --no-hold it takes no hold and shows what the Mac does to an app that takes none.

#import <AppKit/AppKit.h>
#import <CoreGraphics/CoreGraphics.h>

#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>

#include "PowerHold.h"

namespace {

bool screenSaverStarted = false;

bool screenSaverRuns() {
  for (NSRunningApplication* app in [[NSWorkspace sharedWorkspace] runningApplications]) {
    if ([app.bundleIdentifier isEqualToString:@"com.apple.ScreenSaver.Engine"]) return true;
  }
  return false;
}

} // namespace

int main(int argc, char** argv) {
  @autoreleasepool {
    double minutes = 40.0;
    bool hold = true;
    for (int i = 1; i < argc; ++i) {
      if (std::strcmp(argv[i], "--no-hold") == 0) hold = false;
      else minutes = std::atof(argv[i]);
    }
    if (minutes <= 0.0) {
      std::fprintf(stderr, "usage: power_hold_idle [MINUTES] [--no-hold]\n");
      return 2;
    }

    std::unique_ptr<PowerHold> powerHoldPtr;
    if (hold) {
      powerHoldPtr = std::make_unique<PowerHold>();
      if (!powerHoldPtr->held()) {
        std::printf("FAIL: macOS returned no activity\n");
        return 1;
      }
    }
    std::printf("%s, watching for %.0f minutes\n", hold ? "hold taken" : "no hold", minutes);

    [[NSDistributedNotificationCenter defaultCenter] addObserverForName:@"com.apple.screensaver.didstart"
                                                                 object:nil
                                                                  queue:[NSOperationQueue mainQueue]
                                                             usingBlock:^(NSNotification*) { screenSaverStarted = true; }];

    const CFAbsoluteTime start = CFAbsoluteTimeGetCurrent();
    double longestIdle = 0.0;
    while (CFAbsoluteTimeGetCurrent() - start < minutes * 60.0) {
      CFRunLoopRunInMode(kCFRunLoopDefaultMode, 15.0, false);
      const double idle = CGEventSourceSecondsSinceLastEventType(kCGEventSourceStateCombinedSessionState, kCGAnyInputEventType);
      const bool asleep = CGDisplayIsAsleep(CGMainDisplayID());
      const bool saver = screenSaverStarted || screenSaverRuns();
      if (idle > longestIdle) longestIdle = idle;
      std::printf("%6.0f s  no input for %5.0f s  display %s  screen saver %s\n",
                  CFAbsoluteTimeGetCurrent() - start, idle, asleep ? "ASLEEP" : "awake", saver ? "STARTED" : "off");
      std::fflush(stdout);
      if (asleep || saver) {
        std::printf("%s: %s after %.0f s with no input\n", hold ? "FAIL" : "seen",
                    saver ? "the screen saver started" : "the display slept", idle);
        return 1;
      }
    }
    std::printf("longest time with no input: %.0f s; the display stayed awake and no screen saver started\n", longestIdle);
    return 0;
  }
}
