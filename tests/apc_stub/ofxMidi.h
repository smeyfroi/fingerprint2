#pragma once
// A MIDI bus with one APC Mini mk2 on it, for tests/apc_overflow_test.cpp.
#include <cstdint>
#include <string>
#include <vector>

#include "ofMain.h"

enum MidiStatus { MIDI_UNKNOWN = 0, MIDI_NOTE_OFF = 0x80, MIDI_NOTE_ON = 0x90, MIDI_CONTROL_CHANGE = 0xB0 };

struct ofxMidiMessage {
  MidiStatus status { MIDI_UNKNOWN };
  int pitch { 0 };
  int velocity { 0 };
  int control { 0 };
  int value { 0 };
};

class ofxMidiListener {
public:
  virtual ~ofxMidiListener() = default;
  virtual void newMidiMessage(ofxMidiMessage& message) = 0;
};

class ofxMidiPorts {
public:
  bool openPort(int) { return open = true; }
  void closePort() { open = false; }
  bool isOpen() const { return open; }
protected:
  static std::string nameOf(int port) { return port == 0 ? "APC mini mk2 Control" : "APC mini mk2 Notes"; }
private:
  bool open { false };
};

class ofxMidiIn : public ofxMidiPorts {
public:
  void listInPorts() {}
  int getNumInPorts() { return 2; }
  std::string getInPortName(int port) { return nameOf(port); }
  std::vector<std::string> getInPortList() { return { nameOf(0), nameOf(1) }; }
  void addListener(ofxMidiListener*) {}
  void removeListener(ofxMidiListener*) {}
};

class ofxMidiOut : public ofxMidiPorts {
public:
  void listOutPorts() {}
  int getNumOutPorts() { return 2; }
  std::string getOutPortName(int port) { return nameOf(port); }
  std::vector<std::string> getOutPortList() { return { nameOf(0), nameOf(1) }; }
  void sendNoteOn(int, int, int) {}
  void sendMidiBytes(std::vector<unsigned char>&) {}
};
