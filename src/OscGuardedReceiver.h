#pragma once

#include <cstdint>
#include <exception>
#include <mutex>
#include <string>
#include <utility>

#include "ofxOscReceiver.h"

// An OSC receiver that outlives a datagram it cannot read.
//
// ofxOscReceiver runs the socket loop of oscpack on a thread of its own. oscpack throws at a
// datagram that is not OSC: a length that is no multiple of 4, an argument past the end, an
// unknown type tag. Nothing caught that before the thread's entry function, so the first such
// datagram ended the thread. The port stayed bound, isListening() stayed true, and the app took
// no message from the surface again until a restart. The port is open to every device on the
// network, so any of them could do it by accident.
// (ofxMarkSynth docs/dev/reliability-audit.md, 7.3)
//
// Here every datagram is read inside its own guard. One that cannot be read is counted and
// dropped, and the loop takes the next.
//
// Threading: oscpack calls ProcessPacket() on the listener thread, which never calls ofLog. The
// main thread asks takeDropped() and does the logging.
class OscGuardedReceiver : public ofxOscReceiver {
public:
  struct Dropped {
    std::uint64_t count = 0;   // datagrams dropped since the last call
    std::string reason;        // why the last of them was dropped
    std::string host;          // who sent it
  };

  // The datagrams dropped since the last call. Main thread.
  Dropped takeDropped() {
    std::lock_guard<std::mutex> lock(droppedMutex_);
    return std::exchange(dropped_, {});
  }

  void ProcessPacket(const char* data, int size, const osc::IpEndpointName& remoteEndpoint) override {
    try {
      ofxOscReceiver::ProcessPacket(data, size, remoteEndpoint);
    } catch (const std::exception& e) {
      noteDropped(e.what(), remoteEndpoint);
    } catch (...) {
      noteDropped("an exception of an unknown type", remoteEndpoint);
    }
  }

private:
  std::mutex droppedMutex_;
  Dropped dropped_;

  // Runs inside a catch block on the listener thread, so nothing may leave it.
  void noteDropped(const char* reason, const osc::IpEndpointName& remoteEndpoint) noexcept {
    try {
      char host[osc::IpEndpointName::ADDRESS_STRING_LENGTH];
      remoteEndpoint.AddressAsString(host);
      std::lock_guard<std::mutex> lock(droppedMutex_);
      ++dropped_.count;
      dropped_.reason = reason ? reason : "";
      dropped_.host = host;
    } catch (...) {
    }
  }
};
