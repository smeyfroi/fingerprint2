#pragma once
// The parts of openFrameworks that src/ApcMiniController.cpp uses, for tests/apc_overflow_test.cpp.
#include <cstdint>
#include <functional>
#include <memory>
#include <string>
#include <vector>

namespace stub {
inline std::uint64_t nowMs = 0;   // the test's clock
}

inline std::uint64_t ofGetElapsedTimeMillis() { return stub::nowMs; }
inline void ofSleepMillis(int) {}

struct ofLogNotice {
  explicit ofLogNotice(const std::string&) {}
  template <typename T> ofLogNotice& operator<<(const T&) { return *this; }
};
using ofLogWarning = ofLogNotice;

namespace ofFilePath {
inline std::string getBaseName(const std::string& path) { return path; }
}

struct ofEventListener {};
template <typename T> struct ofEvent {
  template <typename Fn> ofEventListener newListener(Fn&&) { return {}; }
};

struct ofAbstractParameter {
  template <typename T> auto& cast();
};
template <typename T> struct ofParameter : ofAbstractParameter {
  T value {};
  T getMin() const { return T(0); }
  T getMax() const { return T(1); }
  T get() const { return value; }
  void set(T v) { value = v; }
};
template <typename T> auto& ofAbstractParameter::cast() { return static_cast<ofParameter<T>&>(*this); }
