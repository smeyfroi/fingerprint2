#pragma once
// A Synth with a set of one page, all scene cells, that counts what the APC applies,
// for tests/apc_overflow_test.cpp.
#include <cstdint>
#include <functional>
#include <optional>
#include <string>
#include <vector>

#include "ofMain.h"

namespace ofxMarkSynth {

struct SetController {
  enum class CellKind { Config, Snapshot, Scene };
  struct Color { std::uint8_t r { 90 }, g { 90 }, b { 90 }; };
  struct Cell {
    int x { 0 };
    int y { 0 };
    CellKind kind { CellKind::Scene };
    std::string config;
    std::string sceneName;
    int snapshotSlot { 0 };
    bool memoryDependent { false };
    Color color;
  };
  ofEvent<int> pageChanged;
  bool hasSet() const { return true; }
  int currentPage() const { return 0; }
  void setCurrentPage(int) {}
  const Cell* cellAt(int x, int y) const { cell.x = x; cell.y = y; return &cell; }
  std::vector<Cell> cellsForCurrentPage() const { return {}; }
  mutable Cell cell;
};

struct PerformanceNavigator {
  static constexpr int GRID_WIDTH = 8;
  static constexpr int GRID_HEIGHT = 8;
  bool previewing { false };
  std::vector<std::string> configs;
  const std::vector<std::string>& getConfigs() const { return configs; }
  int getCurrentIndex() const { return -1; }
  int getGridConfigIndex(int, int) const { return -1; }
  SetController::Color getConfigGridColor(int) const { return {}; }
  int findConfigIndex(const std::string&) const { return -1; }
  void jumpTo(int) {}
  void setPreviewProgress(float) {}
  void setPreviewConfig(int) {}
  void clearPreviewConfig() {}
  void setPreviewSetCell(int, int, int) { previewing = true; }
  void clearPreviewSetCell() { previewing = false; }
  void commitPreviewSetCell() { previewing = false; }
};

struct HibernationController { enum class State { ACTIVE, HIBERNATED }; };

struct MemoryBank { int getFilledCount() const { return 8; } };
struct MemoryBankController {
  MemoryBank bank;
  MemoryBank& getMemoryBank() { return bank; }
};
struct ConfigSubsystem {
  std::string path;
  const std::string& getCurrentConfigPath() const { return path; }
};

class Synth {
public:
  static constexpr std::uint64_t kSetCellHoldMs = 400;
  struct ActiveCell { int page { 0 }; int x { 0 }; int y { 0 }; };

  int applied { 0 };   // pads that a hold changed

  SetController& getSetController() { return set; }
  PerformanceNavigator& getPerformanceNavigator() { return navigator; }
  MemoryBankController& getMemoryBankController() { return memory; }
  ConfigSubsystem& getConfigSubsystem() { return configs; }
  HibernationController::State getHibernationState() const { return HibernationController::State::ACTIVE; }
  const std::optional<ActiveCell>& getActiveSetCell() const { return active; }
  bool isActiveSetCellPoseIntact() const { return true; }
  void loadSetCellConfig(const std::string&) { ++applied; }
  bool applySetCellAction(const SetController::Cell&) { ++applied; return true; }
  std::optional<std::reference_wrapper<ofAbstractParameter>> findParameterByNamePrefix(const std::string&) {
    return std::ref(static_cast<ofAbstractParameter&>(fader));
  }

private:
  SetController set;
  PerformanceNavigator navigator;
  MemoryBankController memory;
  ConfigSubsystem configs;
  std::optional<ActiveCell> active;
  ofParameter<float> fader;
};

} // namespace ofxMarkSynth
