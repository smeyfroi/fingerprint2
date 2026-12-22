#include <algorithm>
#include <csignal>
#include <cstdlib>
#include <iostream>
#include <sstream>
#include <unistd.h>

#include "ofMain.h"
#include "ofApp.h"
#include "PowerHold.h"
#include "ofAppGLFWWindow.h"
#include <GLFW/glfw3.h>
#define GLFW_EXPOSE_NATIVE_COCOA
#include <GLFW/glfw3native.h>
#include <ApplicationServices/ApplicationServices.h>

// Single-screen (windowed) layout: the main visuals take the right edge of the
// screen at this fraction of its width; the GUI gets the remainder on the left.
const float MAIN_WINDOW_WIDTH_FRACTION = 0.3f;

namespace {

ofGLFWWindowSettings createWindowSettings(glm::vec2 position, glm::vec2 size, bool fullscreen) {
  ofGLFWWindowSettings settings;
  settings.setGLVersion(4, 1);
  settings.setPosition(position);
  settings.setSize(static_cast<int>(size.x), static_cast<int>(size.y));
  settings.title = "MarkSynth";

  if (fullscreen) {
    settings.decorated = false;
    settings.resizable = false;
  } else {
    settings.decorated = true;
    settings.resizable = true;
  }
  
  return settings;
}

// Returns true if either Option/Alt key is physically held right now. We read
// the modifier straight from the OS because main() runs before any oF window or
// event loop exists, so ofGetKeyPressed() is not usable here.
bool isOptionKeyHeldAtLaunch() {
  return (CGEventSourceFlagsState(kCGEventSourceStateCombinedSessionState)
          & kCGEventFlagMaskAlternate) != 0;
}

// The laptop's own screen, where the GUI belongs (owner 2026-10-31: "the main should always be
// my laptop and the extended display is the audience display"), or -1 on a Mac with none. Found
// by hardware: which screen macOS makes primary (GLFW monitor 0) follows the menu bar and can
// change between gigs.
int builtInMonitorIndex(GLFWmonitor** monitors, int count) {
  for (int i = 0; i < count; ++i) {
    if (CGDisplayIsBuiltin(glfwGetCocoaMonitor(monitors[i]))) return i;
  }
  return -1;
}

// Returns true if either Control key is physically held right now. Read the same
// OS-level way as the Option check above. Used as a launch-time toggle to swap
// which physical display shows the main visuals vs the GUI, for a set-up where
// the visuals belong on the laptop's screen.
bool isControlKeyHeldAtLaunch() {
  return (CGEventSourceFlagsState(kCGEventSourceStateCombinedSessionState)
          & kCGEventFlagMaskControl) != 0;
}

constexpr const char* USAGE = R"(Usage: Fingerprints [options]

Play a performance, or a grid of the Studio through a rig:
  --launch PATH        a performance.json or studio.json, or the folder that holds one
  --grid NAME          the grid to play first; the Studio needs one (a name, or a grid folder)
  --rig NAME           Studio only: a rig by name (in studio.json's rigFolders) or by path;
                       without it, studio.json's "rig"
  --practice           a rehearsal: no take on the first wake, no automatic drawings

Other options:
  --session FILE       play one session file (the older way, before launch files)
  --studio             a studio launch: one screen, the notebook showing
  --tab NAME           open the Controls window on this tab (perform, patch, live-calibration...)
  --gestures DIR       the folder of gestures, in place of the launch's own
  --no-osc             leave the iPad's OSC ports alone
  --no-midi            leave the MIDI controllers alone
  --osc-ports IN OUT   OSC on these ports in place of 8000 and 9000
  --two-windows        the Controls window at the left 70%, the Output window beside it
  -h, --help           print this and quit

Examples:
  Fingerprints --launch ~/Documents/MarkSynth-performances/Performances/2026-10-30-belfast
  Fingerprints --launch ~/Documents/MarkSynth-performances/Studio --grid baroque-duo-1 --rig recorded-belfast-2026-11-01

With no options: in Terminal, this help; opened from Finder, the last performance played.
Keys held while it starts: Option keeps to one screen, Control swaps the two screens.
The Fingerprints Launcher app asks for all of this in dialogs.
)";

// The last launch (a performance.json) or session file played from Finder, or empty when there is
// none or it has gone (ofApp saves it).
std::filesystem::path rememberedLaunch() {
  const auto pointer = ofxMarkSynth::getSessionConfigPointerFilePath("fingerprint2", "lastSessionConfig.json");
  const auto path = ofxMarkSynth::loadLastSessionConfigPath(pointer);
  return path ? *path : std::filesystem::path {};
}

// The grids and rigs a launch file offers, for a message when a launch cannot be composed.
std::string launchChoices(const std::filesystem::path& given) {
  namespace fs = std::filesystem;
  std::ostringstream out;
  try {
    const fs::path file = ofxMarkSynth::launchFileIn(given);
    const ofJson launch = ofLoadJson(file);
    const fs::path dir = fs::absolute(file).parent_path();
    auto listFolder = [&](const char* key, bool grids) {
      std::vector<std::string> names;
      if (!launch.contains(key) || !launch[key].is_array()) return names;
      for (const auto& folder : launch[key]) {
        if (!folder.is_string()) continue;
        const fs::path root = (dir / folder.get<std::string>()).lexically_normal();
        if (!fs::is_directory(root)) continue;
        for (const auto& entry : fs::directory_iterator(root)) {
          if (grids && entry.is_directory() && fs::is_directory(entry.path() / "config" / "synth")) names.push_back(entry.path().filename().string());
          if (!grids && entry.path().extension() == ".json") names.push_back(entry.path().stem().string());
        }
      }
      std::sort(names.begin(), names.end());
      return names;
    };
    std::vector<std::string> grids = listFolder("gridFolders", true);
    if (launch.contains("grids") && launch["grids"].is_array()) {
      for (const auto& entry : launch["grids"]) {
        if (entry.is_object() && entry.contains("grid") && entry["grid"].is_string()) grids.push_back(fs::path(entry["grid"].get<std::string>()).filename().string());
      }
    }
    if (!grids.empty()) {
      out << "\nGrids in " << file.string() << ":\n";
      for (const auto& name : grids) out << "  " << name << "\n";
    }
    const std::vector<std::string> rigs = listFolder("rigFolders", false);
    if (!rigs.empty()) {
      out << "\nRigs (--rig):\n";
      for (const auto& name : rigs) out << "  " << name << "\n";
    }
  } catch (const std::exception&) {}
  return out.str();
}

[[noreturn]] void usageError(const std::string& problem) {
  std::cerr << "Fingerprints: " << problem << "\n\n" << USAGE;
  std::exit(2);
}

} // namespace

//========================================================================
int main(int argc, char** argv) {
  // A send() on a socket the OS has torn down raises SIGPIPE, whose default
  // action kills the app mid-show. macOS does this to the OSC echo socket the
  // moment Local Network privacy refuses it (NECP marks it defunct), and can
  // on a network change. Ignored process-wide, the send fails with EPIPE
  // instead and only the echo to the surface is lost. Installed here, before
  // any socket exists, rather than relying on the video recorder's own
  // SIG_IGN, which only runs once a recording starts.
  std::signal(SIGPIPE, SIG_IGN);

  std::filesystem::path initialSession;
  bool initialStudio = false;
  // --practice: the live session for a rehearsal. Its recording on the first wake and its auto
  // snapshots are both off, whatever the session says.
  bool practice = false;
  // --no-osc: the iPad's port is not bound and nothing is echoed. For a launch that runs by
  // itself beside the rig (a take replayed, a gesture captured): it cannot take the port the
  // live app needs, and a touch on the iPad cannot reach it.
  bool osc = true;
  // --no-midi: the MIDI controllers are left alone: no port is opened and no lamp is set. For a
  // launch that runs by itself beside the rig, as --no-osc is: the copy that captures a
  // gesture must not take the APC, the nanoKONTROL2 or the Launch Control from the app
  // that the performer plays.
  bool midi = true;
  // --osc-ports IN OUT: OSC on other ports than the iPad's 8000 and 9000, for a launch that a
  // test client drives while the surface keeps its own.
  int oscReceivePort = 0;
  int oscSendPort = 0;
  // On one screen the Controls window takes the whole screen and the Output window stays behind
  // it: the Perform tab then has its full size, and shows the output itself in PICTURE. That is
  // the layout of a studio launch and of any launch on a Mac with one screen (the owner,
  // 15 November 2026: Studio is Perform with the notebook showing).
  // --two-windows: the layout before that day. The Controls window has the left 70% of the
  // screen and the Output window sits at its top right.
  // --one-window: accepted and not needed: it was the flag for the layout that is now usual.
  bool oneWindow = true;
  // --tab NAME: the tab of the Controls window that the launch opens on, by its label
  // ("patch", "live-calibration"). Without it: Perform. A studio launch opens Perform with
  // the notebook showing, and so does --tab studio.
  // After a colon come steps to press, for a check with nobody at the Mac: steps of the tab
  // ("patch:drawer") and steps of a made-up pointer ("perform:wait=4000,click=587x27"). See
  // Gui::showTab and gui/PointerScript.hpp in ofxMarkSynth.
  std::string initialTab;
  // --gestures DIR: the folder of gestures for every session of this launch, in place of the
  // "gestures" key of the session file. For a session that names no folder: a play script
  // passes its extra arguments on, so `./play-recorded.sh --gestures DIR` works. Until
  // 2026-12-22 the engine called a gesture a fingerprint, so --fingerprints DIR still means
  // the same, for the scripts written before then, and says once that its name is old.
  std::filesystem::path gesturesFolder;
  // --launch FILE [--grid NAME] [--rig NAME]: a performance.json or studio.json (or the folder that
  // holds one), the grid to play first and, for the Studio, the rig (ofxMarkSynth LaunchComposer).
  // A Studio launch is a studio launch, as --studio is.
  std::filesystem::path launchFile;
  std::string launchGrid;
  std::string launchRig;
  for (int i = 1; i < argc; ++i) {
    const std::string argument = argv[i];
    // The value after an option, or the usage when it is missing.
    auto value = [&](const char* what) -> std::string {
      if (i + 1 >= argc || std::string(argv[i + 1]).rfind("--", 0) == 0) usageError(argument + " needs " + what);
      return argv[++i];
    };
    if (argument == "-h" || argument == "--help") {
      std::cout << USAGE;
      return 0;
    }
    // What macOS and Xcode add on their own: a Finder process serial number, and -NS... / -Apple... defaults with a value.
    if (argument.rfind("-psn_", 0) == 0) continue;
    if (argument.rfind("-NS", 0) == 0 || argument.rfind("-Apple", 0) == 0) {
      if (i + 1 < argc && argv[i + 1][0] != '-') ++i;
      continue;
    }
    if (argument == "--session") initialSession = value("a session file");
    else if (argument == "--launch") launchFile = value("a performance.json, a studio.json or their folder");
    else if (argument == "--grid") launchGrid = value("a grid name");
    else if (argument == "--rig") launchRig = value("a rig name");
    else if (argument == "--studio") initialStudio = true;
    else if (argument == "--practice") practice = true;
    else if (argument == "--no-osc") osc = false;
    else if (argument == "--no-midi") midi = false;
    else if (argument == "--one-window") oneWindow = true;
    else if (argument == "--two-windows") oneWindow = false;
    else if (argument == "--tab") initialTab = value("a tab name");
    else if (argument == "--gestures") gesturesFolder = value("a folder");
    else if (argument == "--fingerprints") {
      gesturesFolder = value("a folder");
      std::cerr << "Fingerprints: --fingerprints is the old name of --gestures. It is read as before.\n";
    }
    else if (argument == "--osc-ports") {
      oscReceivePort = std::atoi(value("two ports, IN and OUT").c_str());
      oscSendPort = std::atoi(value("two ports, IN and OUT").c_str());
      if (oscReceivePort <= 0 || oscSendPort <= 0) usageError("--osc-ports needs two port numbers");
    }
    else usageError("unknown option " + argument);
  }
  if (!launchFile.empty() && !initialSession.empty()) usageError("--launch and --session are two ways to start: give one");
  if ((!launchGrid.empty() || !launchRig.empty()) && launchFile.empty()) usageError("--grid and --rig go with --launch");
  // Nothing to play named. From a terminal: the help, and the last launch to copy. Opened from
  // Finder: the last launch, played as --launch plays it; with none, ofApp says to use the Launcher.
  if (launchFile.empty() && initialSession.empty()) {
    const std::filesystem::path last = rememberedLaunch();
    if (isatty(STDERR_FILENO)) {
      std::cerr << "Fingerprints: nothing to play: give --launch (or --session).\n";
      if (!last.empty()) std::cerr << "The last one played: Fingerprints " << (ofxMarkSynth::isLaunchFile(ofLoadJson(last)) ? "--launch " : "--session ") << last.string() << "\n";
      std::cerr << "\n" << USAGE;
      return 2;
    }
    if (!last.empty() && ofxMarkSynth::isLaunchFile(ofLoadJson(last))) launchFile = last;
    else initialSession = last;
  }
  // A launch that cannot be composed: from a terminal, say why and what it offers, and stop. Opened
  // another way (the launcher, Finder), the app goes on and shows the same reason in an alert.
  if (!launchFile.empty()) {
    try {
      (void)ofxMarkSynth::composeLaunch({ launchFile, launchGrid, launchRig });
    } catch (const std::exception& error) {
      if (isatty(STDERR_FILENO)) {
        std::cerr << "Fingerprints: " << error.what() << "\n" << launchChoices(launchFile) << "\n" << USAGE;
        return 2;
      }
    }
  }
  // From here to the end of the run macOS saves no power on this app: the display stays on, no
  // screen saver starts and App Nap leaves the app alone (PowerHold.h).
  const PowerHold powerHold;
  if (powerHold.held()) ofLogNotice("PowerHold") << "macOS power saving is held off for this run";
  else ofLogWarning("PowerHold") << "macOS gave no hold: the display can sleep and the screen saver can start";

  // init GLFW manually (since no OF window yet)
  if(!glfwInit()){
      ofLogError() << "Could not init GLFW";
      return -1;
  }
  
  int count;
  GLFWmonitor** monitors = glfwGetMonitors(&count);
  vector<glm::vec2> monitorSizes(count);
  vector<glm::vec2> monitorPositions(count);
  for(int i = 0; i < count; i++){
    const GLFWvidmode* mode = glfwGetVideoMode(monitors[i]);
    int x, y;
    glfwGetMonitorPos(monitors[i], &x, &y);
    ofLogNotice() << "Monitor " << i
                  << ": " << mode->width << "x" << mode->height
                  << " at position " << x << "," << y
                  << (CGDisplayIsBuiltin(glfwGetCocoaMonitor(monitors[i])) ? " (built-in)" : "");
    monitorSizes[i] = {(float)mode->width, (float)mode->height};
    monitorPositions[i] = {(float)x, (float)y};
  }
  
  // A studio launch (play-recorded.sh, --studio) stays on one screen, the laptop's; a live
  // launch (play-live*.sh) takes both screens when there are two. Hold Option/Alt at launch to
  // force the single-screen windowed layout anyway.
  const bool optionHeld = isOptionKeyHeldAtLaunch();
  // A launch's screens follow its rig (owner 2026-11-21: the MOTU rigs should use both screens):
  // a live rig takes both, a recorded one stays on the laptop's. A Studio launch shows the notebook
  // either way; --studio itself still means one screen, as play-recorded.sh and the checks use it.
  bool singleScreen = initialStudio;
  if (!launchFile.empty()) {
    try {
      const ofxMarkSynth::ComposedLaunch launch = ofxMarkSynth::composeLaunch({ launchFile, launchGrid, launchRig });
      if (launch.kind == "studio") initialStudio = true;
      const ofJson rig = ofLoadJson(launch.rigPath);
      singleScreen = singleScreen || rig.value("kind", "") != "live";
    } catch (const std::exception&) {}   // the composer says what is wrong once the app sets up
  }
  const bool forceSingleScreen = singleScreen || optionHeld;
  if (forceSingleScreen) {
    ofLogNotice() << (optionHeld ? "Option held at launch: forcing single-screen mode"
                                 : "Studio or recorded launch: single-screen mode");
  }

  // Hold Control at launch to swap which display gets the main visuals vs the
  // GUI. Only meaningful with multiple monitors.
  const bool swapDisplays = isControlKeyHeldAtLaunch();
  if (swapDisplays) {
    ofLogNotice() << "Control held at launch: swapping main/gui displays";
  }

  // The GUI on the laptop's own screen and the visuals on the other, the audience's. A Mac with no
  // built-in screen among them puts the GUI on the primary, monitor 0.
  const int builtInMonitorId = builtInMonitorIndex(monitors, count);
  int guiMonitorId = builtInMonitorId >= 0 ? builtInMonitorId : 0;
  int mainMonitorId = count > 1 ? (guiMonitorId == 0 ? 1 : 0) : 0;

  if (swapDisplays && count > 1) {
    std::swap(mainMonitorId, guiMonitorId);
  }

  ofGLFWWindowSettings mainSettings, guiSettings;
  if (!forceSingleScreen && count > 1) {
    mainSettings = createWindowSettings(monitorPositions[mainMonitorId],
                                        monitorSizes[mainMonitorId],
                                        true);
    guiSettings = createWindowSettings(monitorPositions[guiMonitorId],
                                       monitorSizes[guiMonitorId],
                                       true);
  } else {
    // Single-screen layout. The Controls window has the whole screen and the Output window is
    // behind it, at the right 0.3 of the screen and flush to its right edge. With --two-windows
    // the Controls window has the left 0.7 and both show. The Output window keeps a normal 16:9
    // aspect (the gig projector / recording shape) rather than stretching to the full screen
    // height. It sits on the GUI's screen, the laptop's.
    const glm::vec2 screenPos = count > 0 ? monitorPositions[guiMonitorId] : glm::vec2 { 0.0f, 0.0f };
    const glm::vec2 screenSize = count > 0 ? monitorSizes[guiMonitorId] : glm::vec2 { 1440.0f, 900.0f };
    const float mainWidth = screenSize.x * MAIN_WINDOW_WIDTH_FRACTION;
    const float mainHeight = mainWidth * 9.0f / 16.0f;
    const float guiWidth = oneWindow ? screenSize.x : screenSize.x - mainWidth;
    // The Output window keeps its place and size in both layouts.
    mainSettings = createWindowSettings({ screenPos.x + screenSize.x - mainWidth, screenPos.y },
                                        { mainWidth, mainHeight },
                                        false);
    guiSettings = createWindowSettings({ screenPos.x, screenPos.y },
                                       { guiWidth, screenSize.y },
                                       false);
  }
  
  mainSettings.title = "MarkSynth — Output";
  guiSettings.title = "MarkSynth — Controls";
  if (practice) {
    mainSettings.title += " (practice)";
    guiSettings.title += " (practice)";
  }
  auto mainWindow = ofCreateWindow(mainSettings);
  guiSettings.shareContextWith = mainWindow;
  auto guiWindow = ofCreateWindow(guiSettings);

  auto mainApp = std::make_shared<ofApp>();
  mainApp->setInitialSession(initialSession);
  mainApp->setInitialLaunch({ launchFile, launchGrid, launchRig });
  mainApp->setInitialStudio(initialStudio);
  mainApp->setInitialTab(initialTab);
  mainApp->setGesturesFolder(gesturesFolder);
  mainApp->setPractice(practice);
  mainApp->setOscEnabled(osc);
  mainApp->setMidiEnabled(midi);
  if (oscReceivePort > 0 && oscSendPort > 0) mainApp->setOscPorts(oscReceivePort, oscSendPort);
  mainApp->setGuiWindowPtr(guiWindow);
  mainApp->attachGuiWindowListeners();
  // Cmd-Q quits, from the app's menu. Esc does not (owner 2026-11-14): it is the key that
  // leaves a text field or a popup of the GUI, and openFrameworks would end the show on it.
  ofSetEscapeQuitsApp(false);
	ofRunApp(mainWindow, mainApp);

	ofRunMainLoop();
}
