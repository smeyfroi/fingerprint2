# fingerprint2 — project-local makefile config.
#
# ofxMarkSynth uses std::jthread / std::stop_token (rendering/), which libc++
# gates behind -mmacosx-version-min >= 11.0. The Xcode build targets macOS 27.0
# (Project.xcconfig: MACOSX_DEPLOYMENT_TARGET = 27.0); pin the makefile build
# (`make Release`) to match, otherwise it inherits the OF default 10.15 and the
# addon's jthread code fails to compile. The addon's own tool and tests
# pin their minimum separately (addons/ofxMarkSynth/tools/motion-replay/config.make,
# tests/Makefile).
MAC_OS_MIN_VERSION = 27.0
