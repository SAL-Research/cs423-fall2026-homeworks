// ActWindowCounter: for every refresh window of window_ns (default 64 ms), the largest number of ACTs any single
// row received, and how many rows reached each threshold in `thresholds`. Counters are cleared only at window
// boundaries, never at REFab. Results are written to `path` (JSON) at finalize().
#include <algorithm>
#include <cstdint>
#include <fstream>
#include <string>
#include <unordered_map>
#include <vector>

#include "ramulator/base/base.h"
#include "ramulator/base/param.h"
#include "ramulator/controller/controller_base.h"
#include "ramulator/controller/plugin/i_controller_plugin.h"
#include "ramulator/dram/dram_spec.h"

namespace Ramulator {

class ActWindowCounter : public IControllerPlugin, public Implementation {
  RAMULATOR_REGISTER_IMPLEMENTATION(IControllerPlugin, ActWindowCounter, "ActWindowCounter")

  struct Window {
    long begin_clk, end_clk;
    bool complete;
    long max_acts, max_bank, max_row, total_acts, rows_touched;
    long max_victim = 0;  // largest hammer count of a victim row (ACTs of its +-blast_radius neighbours since its last VRR)
    std::vector<long> rows_at_least;  // per threshold
  };

  ControllerBase* m_ctrl = nullptr;
  std::string m_path;
  double m_window_ns = 64e6;
  std::vector<int> m_thresholds;
  long m_window_clk = 0, m_window_begin = 0;
  int m_row_level = -1, m_cmd_act = -1;
  std::unordered_map<uint64_t, uint32_t> m_count;  // key = bank << 24 | row
  std::vector<Window> m_windows;
  int m_radius = 1, m_cmd_vrr = -1;
  std::unordered_map<uint64_t, uint32_t> m_victim;  // key as m_count: hammer count of a victim row
  long m_victim_max = 0;
  long m_num_vrr_seen = 0;
  long m_start_clk = 0;

  void close_window(long end_clk, bool complete) {
    Window w{m_window_begin, end_clk, complete, 0, -1, -1, 0, (long)m_count.size(),
             0, std::vector<long>(m_thresholds.size(), 0)};
    w.max_victim = m_victim_max;
    m_victim.clear(); m_victim_max = 0;
    for (auto& [key, c] : m_count) {
      w.total_acts += c;
      if ((long)c > w.max_acts) { w.max_acts = c; w.max_bank = key >> 24; w.max_row = key & 0xFFFFFF; }
      for (size_t i = 0; i < m_thresholds.size(); i++) if ((int)c >= m_thresholds[i]) w.rows_at_least[i]++;
    }
    m_windows.push_back(std::move(w));
    m_count.clear();
    m_window_begin = end_clk;
  }

 public:
  void init() override {
    RAMULATOR_PARSE_PARAM(m_path, std::string, "path").required();
    RAMULATOR_PARSE_PARAM(m_window_ns, double, "window_ns").default_val(64e6);
    RAMULATOR_PARSE_PARAM(m_radius, int, "blast_radius").default_val(1);
    RAMULATOR_PARSE_PARAM(m_thresholds, std::vector<int>, "thresholds").default_val(std::vector<int>{125, 250, 1000, 4000});
  }

  void setup(IFrontEnd*, IMemorySystem*) override {
    m_ctrl = cast_parent<ControllerBase>();
    auto* spec = m_ctrl->m_device.m_spec;
    m_row_level = spec->get_level_id("Row");
    m_cmd_act = spec->get_command_id("ACT");
    if (spec->has_command("VRR")) m_cmd_vrr = spec->get_command_id("VRR");
    m_window_clk = (long)(m_window_ns * 1000.0 / spec->get_timing_value("tCK_ps"));
  }

  void on_issue(const Request& req) override {
    if (req.command != m_cmd_act && req.command != m_cmd_vrr) return;
    long clk = m_ctrl->m_clk;
    while (clk - m_window_begin >= m_window_clk) close_window(m_window_begin + m_window_clk, true);
    int bank = m_ctrl->m_device.get_flat_bank_id(req.addr_vec);
    int row = req.addr_vec[m_row_level];
    if (req.command == m_cmd_vrr) {  // the neighbours of the aggressor row are refreshed: their hammer count restarts
      m_num_vrr_seen++;
      for (int d = -m_radius; d <= m_radius; d++) if (d) m_victim.erase(((uint64_t)bank << 24) | (uint64_t)(row + d));
      return;
    }
    for (int d = -m_radius; d <= m_radius; d++) {
      if (!d || row + d < 0) continue;
      uint32_t& v = m_victim[((uint64_t)bank << 24) | (uint64_t)(row + d)];
      if (++v > m_victim_max) m_victim_max = v;
    }
    m_count[((uint64_t)bank << 24) | (uint64_t)req.addr_vec[m_row_level]]++;
  }

  // Called when the warm-up ends: forget everything counted so far; windows restart from now.
  void reset_stats() override {
    m_count.clear(); m_victim.clear(); m_victim_max = 0; m_windows.clear(); m_num_vrr_seen = 0;
    m_window_begin = m_ctrl ? (long)m_ctrl->m_clk : 0;
    m_start_clk = m_window_begin;
  }

  void finalize() override {
    long clk = m_ctrl->m_clk;
    if (clk > m_window_begin) close_window(clk, false);
    std::ofstream o(m_path);
    long best_c = 0, best_all = 0, vic_c = 0, vic_all = 0;
    std::vector<long> over_c(m_thresholds.size(), 0), over_all(m_thresholds.size(), 0);
    for (auto& w : m_windows) {
      best_all = std::max(best_all, w.max_acts); vic_all = std::max(vic_all, w.max_victim);
      if (w.complete) vic_c = std::max(vic_c, w.max_victim);
      for (size_t i = 0; i < w.rows_at_least.size(); i++) over_all[i] = std::max(over_all[i], w.rows_at_least[i]);
      if (w.complete) {
        best_c = std::max(best_c, w.max_acts);
        for (size_t i = 0; i < w.rows_at_least.size(); i++) over_c[i] = std::max(over_c[i], w.rows_at_least[i]);
      }
    }
    auto arr = [&](const std::vector<long>& v) {
      std::string s = "[";
      for (size_t i = 0; i < v.size(); i++) s += (i ? "," : "") + std::to_string(v[i]);
      return s + "]";
    };
    std::string th = "[";
    for (size_t i = 0; i < m_thresholds.size(); i++) th += (i ? "," : "") + std::to_string(m_thresholds[i]);
    th += "]";
    double tck_ns = m_ctrl->m_device.m_spec->get_timing_value("tCK_ps") / 1000.0;
    o << "{\"window_ns\": " << m_window_ns << ", \"thresholds\": " << th
      << ", \"simulated_ns\": " << (long)((clk - m_start_clk) * tck_ns)
      << ", \"max_acts_complete_windows\": " << best_c << ", \"max_acts_any_window\": " << best_all
      << ", \"max_victim_hammer_complete\": " << vic_c << ", \"max_victim_hammer_any\": " << vic_all
      << ", \"vrr_seen\": " << m_num_vrr_seen << ", \"max_rows_at_least_complete\": " << arr(over_c) << ", \"max_rows_at_least_any\": " << arr(over_all)
      << ",\n \"windows\": [\n";
    for (size_t k = 0; k < m_windows.size(); k++) {
      auto& w = m_windows[k];
      o << "  {\"index\": " << k << ", \"complete\": " << (w.complete ? "true" : "false")
        << ", \"duration_ns\": " << (long)((w.end_clk - w.begin_clk) * tck_ns)
        << ", \"max_acts\": " << w.max_acts << ", \"max_bank\": " << w.max_bank << ", \"max_row\": " << w.max_row
        << ", \"max_victim\": " << w.max_victim << ", \"total_acts\": " << w.total_acts << ", \"rows_touched\": " << w.rows_touched
        << ", \"rows_at_least\": " << arr(w.rows_at_least) << "}" << (k + 1 < m_windows.size() ? "," : "") << "\n";
    }
    o << " ]}\n";
  }
};

}  // namespace Ramulator
