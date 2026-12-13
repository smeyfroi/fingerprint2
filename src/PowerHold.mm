#include "PowerHold.h"

#import <Foundation/Foundation.h>

// This file needs Foundation only, so the check in tests/power_hold_idle.mm builds it alone.

#if !__has_feature(objc_arc)
#error "PowerHold.mm keeps the activity through ARC: compile it with -fobjc-arc"
#endif

PowerHold::PowerHold() {
  @autoreleasepool {
    // User-initiated work is exempt from App Nap and keeps the Mac awake. The display flag keeps
    // the display on, and macOS starts no screen saver while a process holds it.
    const NSActivityOptions options = NSActivityUserInitiated | NSActivityIdleDisplaySleepDisabled;
    id<NSObject> activity = [[NSProcessInfo processInfo] beginActivityWithOptions:options
                                                                           reason:@"Fingerprints is playing"];
    activityPtr = (__bridge_retained void*)activity;
  }
}

PowerHold::~PowerHold() {
  if (!activityPtr) return;
  @autoreleasepool {
    id<NSObject> activity = (__bridge_transfer id<NSObject>)activityPtr;
    [[NSProcessInfo processInfo] endActivity:activity];
  }
  activityPtr = nullptr;
}
