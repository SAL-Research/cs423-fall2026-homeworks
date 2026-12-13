// PARA (Kim et al., ISCA 2014), as taught in the lecture: every time a row is CLOSED (precharged), the memory
// controller refreshes the neighbours of that row with probability p. Here one preventive refresh is one VRR command
// (victim row refresh), which refreshes both neighbours of the closed row.
//
// Registered as "HW4_PARA". run_sim.py selects it with  --mitigation PARA --p <p>.
// A row closes by a PREpb (one bank) or by a PREab (all banks of a rank, before a refresh); both count.
// The controller sends the VRR before any other request (priority_send).
//
// Given, complete. Read it before Task 4: your PARAWeighted (plugin/src/para_weighted.cpp) has the same structure.
#include <random>
#include <stdexcept>
#include <vector>

#include "ramulator/base/base.h"
#include "ramulator/base/param.h"
#include "ramulator/controller/controller_base.h"
#include "ramulator/controller/plugin/i_controller_plugin.h"
#include "ramulator/dram/dram_spec.h"

namespace Ramulator {

class HW4PARA : public IControllerPlugin, public Implementation {
  RAMULATOR_REGISTER_IMPLEMENTATION(IControllerPlugin, HW4PARA, "HW4_PARA")

  ControllerBase* m_ctrl = nullptr;
  double m_p = 0;
  int m_seed = 123;
  int m_cmd_vrr = -1, m_row_level = -1;
  std::mt19937 m_gen;
  std::uniform_real_distribution<double> m_dist{0.0, 1.0};
  std::vector<int> m_open_row;  // per bank: the row that is open now, -1 if the bank is closed

  // Send one VRR for `row` of flat bank `bank`.
  void send_vrr(int bank, int row) {
    AddrVec_t a(m_ctrl->m_device.m_spec->level_count, -1);
    for (auto* n = m_ctrl->m_device.m_bank_nodes[bank]; n; n = n->m_parent_node) a[n->m_level] = n->m_node_id;
    a[m_row_level] = row;
    Request vrr(a, Request::Cmd, m_cmd_vrr);
    m_ctrl->priority_send(vrr);
  }

 public:
  void init() override {
    RAMULATOR_PARSE_PARAM(m_p, double, "p").required();
    RAMULATOR_PARSE_PARAM(m_seed, int, "seed").default_val(123);
    if (m_p <= 0.0 || m_p >= 1.0) throw std::runtime_error("HW4_PARA: p must be between 0 and 1");
    m_gen = std::mt19937(m_seed);
  }

  void setup(IFrontEnd*, IMemorySystem*) override {
    m_ctrl = cast_parent<ControllerBase>();
    auto* spec = m_ctrl->m_device.m_spec;
    if (!spec->has_command("VRR")) throw std::runtime_error("HW4_PARA needs a DRAM standard with the VRR command");
    m_cmd_vrr = spec->get_command_id("VRR");
    m_row_level = spec->get_level_id("Row");
    m_open_row.assign(m_ctrl->m_device.m_bank_nodes.size(), -1);
  }

  void on_issue(const Request& req) override {
    auto* spec = m_ctrl->m_device.m_spec;
    const auto& meta = spec->command_meta[req.command];
    if (meta.is_opening) {  // ACT: remember which row is open in this bank
      m_ctrl->m_device.for_each_target_bank(req.command, req.addr_vec,
                                            [&](int b) { m_open_row[b] = req.addr_vec[m_row_level]; });
    } else if (meta.is_closing) {  // PREpb or PREab: every open row in the target banks closes now
      m_ctrl->m_device.for_each_target_bank(req.command, req.addr_vec, [&](int b) {
        int row = m_open_row[b];
        m_open_row[b] = -1;
        if (row < 0) return;
        if (m_dist(m_gen) < m_p) send_vrr(b, row);  // the PARA decision
      });
    }
  }
};

}  // namespace Ramulator
