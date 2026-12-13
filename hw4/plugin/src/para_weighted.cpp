// PARAWeighted (HW4 Task 4): PARA that also accounts for how long the closed row was open (RowPress).
//
// PARA (infra/src/para.cpp) treats every row closing as ONE activation of that row and refreshes the row's
// neighbours with probability p. With RowPress, a row that stays open longer disturbs its neighbours more.
// PARAWeighted counts a closing of a row that was open for t_open as w activations,
//     w = max(1, floor((t_open + tRP) / tRC)),
// that is, the number of activations the same bank could have done in the same time, and refreshes the neighbours
// with the probability that at least one of w independent PARA decisions (each with probability p) says "refresh":
//     q = 1 - (1 - p)^w.
//
// Registered as "HW4_PARAWeighted". run_sim.py selects it with  --mitigation PARAWeighted --p <p>.
// Build it with  bash scripts/build_plugin.sh  (into plugin/build/libstudent_ext.so).
#include <algorithm>
#include <cmath>
#include <fstream>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

#include "ramulator/base/base.h"
#include "ramulator/base/param.h"
#include "ramulator/controller/controller_base.h"
#include "ramulator/controller/plugin/i_controller_plugin.h"
#include "ramulator/dram/dram_spec.h"

namespace Ramulator {

class HW4PARAWeighted : public IControllerPlugin, public Implementation {
  RAMULATOR_REGISTER_IMPLEMENTATION(IControllerPlugin, HW4PARAWeighted, "HW4_PARAWeighted")

  // ---------------------------------------------------------------------------------------------------------------
  // Given: state, helpers and statistics. You do not need to change anything in this part.
  // ---------------------------------------------------------------------------------------------------------------
  ControllerBase* m_ctrl = nullptr;
  double m_p = 0;                // PARA's probability for one activation (from --p)
  int m_seed = 123;
  std::string m_stats_path;      // run_sim.py copies these statistics into the result file
  int m_cmd_vrr = -1, m_row_level = -1;
  double m_tCK_ns = 0, m_tRC_ns = 0, m_tRP_ns = 0;  // DDR4-3200: tCK 0.625 ns, tRC 46.25 ns, tRP 13.75 ns
  std::mt19937 m_gen;
  std::uniform_real_distribution<double> m_dist{0.0, 1.0};
  std::vector<int> m_open_row;   // per bank: the row that is open now, -1 if the bank is closed
  std::vector<long> m_open_clk;  // per bank: the controller clock cycle of the ACT that opened that row

  // statistics (written at the end of the run)
  long m_closings = 0, m_vrrs = 0, m_weight_sum = 0, m_weight_max = 0;
  std::vector<long> m_weight_hist = std::vector<long>(5, 0);  // w = 1, 2-3, 4-7, 8-15, 16 or more

  // A uniform random number in [0, 1). Call it exactly ONCE per row closing (the graders' test uses a fixed seed).
  double draw() { return m_dist(m_gen); }

  // Send one VRR (refresh the neighbours of `row` in flat bank `bank`).
  void send_vrr(int bank, int row) {
    AddrVec_t a(m_ctrl->m_device.m_spec->level_count, -1);
    for (auto* n = m_ctrl->m_device.m_bank_nodes[bank]; n; n = n->m_parent_node) a[n->m_level] = n->m_node_id;
    a[m_row_level] = row;
    Request vrr(a, Request::Cmd, m_cmd_vrr);
    m_ctrl->priority_send(vrr);
    m_vrrs++;
  }

  // Record the weight of one closing in the statistics.
  void record_weight(int w) {
    m_closings++;
    m_weight_sum += w;
    m_weight_max = std::max<long>(m_weight_max, w);
    m_weight_hist[w <= 1 ? 0 : w <= 3 ? 1 : w <= 7 ? 2 : w <= 15 ? 3 : 4]++;
  }

  // ---------------------------------------------------------------------------------------------------------------
  // Task 4.1: your code. Three functions.
  // ---------------------------------------------------------------------------------------------------------------

  // The weight w of one closing: the row was open for t_open_ns nanoseconds.
  int weight(double t_open_ns) const {
    // TODO (Task 4.1): return w = max(1, floor((t_open + tRP) / tRC)). Use m_tRP_ns and m_tRC_ns.
    (void)t_open_ns;
    return 1;
  }

  // The probability that PARAWeighted refreshes the neighbours, for a closing of weight w.
  double refresh_probability(int w) const {
    // TODO (Task 4.1): return q = 1 - (1 - p)^w. PARA's p is m_p.
    (void)w;
    return m_p;
  }

  // Called once for every row that closes: `row` of flat bank `bank` was open for t_open_ns nanoseconds.
  // Compute the weight, record it (record_weight), draw ONE random number (draw), and refresh (send_vrr) if the
  // number is below the refresh probability.
  void on_row_close(int bank, int row, double t_open_ns) {
    // TODO (Task 4.1): replace these lines. They behave like plain PARA (every closing counts as one activation).
    (void)t_open_ns;
    record_weight(1);
    if (draw() < m_p) send_vrr(bank, row);
  }

  // ---------------------------------------------------------------------------------------------------------------
  // Given: the hooks that Ramulator calls. They find every row closing and its open time, and call on_row_close.
  // ---------------------------------------------------------------------------------------------------------------
 public:
  void init() override {
    RAMULATOR_PARSE_PARAM(m_p, double, "p").required();
    RAMULATOR_PARSE_PARAM(m_seed, int, "seed").default_val(123);
    RAMULATOR_PARSE_PARAM(m_stats_path, std::string, "stats_path").default_val("");
    if (m_p <= 0.0 || m_p >= 1.0) throw std::runtime_error("HW4_PARAWeighted: p must be between 0 and 1");
    m_gen = std::mt19937(m_seed);
  }

  void setup(IFrontEnd*, IMemorySystem*) override {
    m_ctrl = cast_parent<ControllerBase>();
    auto* spec = m_ctrl->m_device.m_spec;
    if (!spec->has_command("VRR")) throw std::runtime_error("HW4_PARAWeighted needs a DRAM standard with VRR");
    m_cmd_vrr = spec->get_command_id("VRR");
    m_row_level = spec->get_level_id("Row");
    m_tCK_ns = spec->get_timing_value("tCK_ps") / 1000.0;
    m_tRC_ns = spec->get_timing_value("nRC") * m_tCK_ns;
    m_tRP_ns = spec->get_timing_value("nRP") * m_tCK_ns;
    m_open_row.assign(m_ctrl->m_device.m_bank_nodes.size(), -1);
    m_open_clk.assign(m_ctrl->m_device.m_bank_nodes.size(), 0);
  }

  void on_issue(const Request& req) override {
    auto* spec = m_ctrl->m_device.m_spec;
    const auto& meta = spec->command_meta[req.command];
    long now = m_ctrl->m_clk;
    if (meta.is_opening) {  // ACT
      m_ctrl->m_device.for_each_target_bank(req.command, req.addr_vec, [&](int b) {
        m_open_row[b] = req.addr_vec[m_row_level];
        m_open_clk[b] = now;
      });
    } else if (meta.is_closing) {  // PREpb, or PREab before a refresh
      m_ctrl->m_device.for_each_target_bank(req.command, req.addr_vec, [&](int b) {
        int row = m_open_row[b];
        m_open_row[b] = -1;
        if (row >= 0) on_row_close(b, row, (now - m_open_clk[b]) * m_tCK_ns);
      });
    }
  }

  // Called when the warm-up ends: the statistics restart from zero (the open rows and the random stream stay).
  void reset_stats() override {
    m_closings = m_vrrs = m_weight_sum = m_weight_max = 0;
    std::fill(m_weight_hist.begin(), m_weight_hist.end(), 0);
  }

  void finalize() override {
    if (m_stats_path.empty()) return;
    std::ofstream o(m_stats_path);
    o << "{\"closings\": " << m_closings << ", \"vrrs\": " << m_vrrs
      << ", \"mean_weight\": " << (m_closings ? (double)m_weight_sum / m_closings : 0.0)
      << ", \"max_weight\": " << m_weight_max << ", \"weight_histogram\": {\"1\": " << m_weight_hist[0]
      << ", \"2-3\": " << m_weight_hist[1] << ", \"4-7\": " << m_weight_hist[2] << ", \"8-15\": " << m_weight_hist[3]
      << ", \"16+\": " << m_weight_hist[4] << "}}\n";
  }
};

}  // namespace Ramulator
