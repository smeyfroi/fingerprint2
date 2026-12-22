# The host's fixtures. They link no openFrameworks and need no build of the app.
#
#   make -C tests check
CXX := clang++
CXXSTD ?= c++2b

.PHONY: check apcoverflow
check: apcoverflow

# The real ../src/ApcMiniController.cpp against stubs of ofxMidi, ofxMarkSynth and openFrameworks:
# an overflow of the MIDI ring during a hold changes no pad.
apcoverflow:
	$(CXX) -std=$(CXXSTD) -Iapc_stub -I../src apc_overflow_test.cpp ../src/ApcMiniController.cpp -o ./apc_overflow_test.bin
	@./apc_overflow_test.bin
	@rm -f ./apc_overflow_test.bin
