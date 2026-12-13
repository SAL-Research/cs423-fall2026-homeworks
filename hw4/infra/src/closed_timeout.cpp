// ClosedTimeout row policy: a row is closed (PREpb) once it has been open for t_mro_ns, counted from its ACT.
// Patterned on the built-in ClosedCAP policy. t_mro_ns = 0 disables the timeout (behaves like the open policy).
#include <stdexcept>
#include <vector>

#include "ramulator/base/param.h"
#include "ramulator/controller/controller_base.h"
#include "ramulator/controller/rowpolicy/i_row_policy.h"

namespace Ramulator {

class ClosedTimeoutRowPolicy : public IRowPolicy, public Implementation {
  RAMULATOR_REGISTER_IMPLEMENTATION(IRowPolicy, ClosedTimeoutRowPolicy, "ClosedTimeout")

  ControllerBase* m_ctrl = nullptr;
  DRAMDevice* m_device = nullptr;
  const DRAMSpec* m_spec = nullptr;
  double m_t_mro_ns = 0;
  long m_t_mro_clk = 0;
  int m_cmd_prepb = -1;
  std::vector<long> m_open_since;  // per flat bank: clock of the ACT, -1 if closed
  std::vector<char> m_pre_sent;    // per flat bank: a PREpb is already queued

  void init() override {
    m_ctrl = cast_parent<ControllerBase>();
    m_device = &m_ctrl->m_device;
    m_spec = m_device->m_spec;
    RAMULATOR_PARSE_PARAM(m_t_mro_ns, double, "t_mro_ns").default_val(0);
    m_cmd_prepb = m_spec->get_command_id("PREpb");
    m_t_mro_clk = (long)(m_t_mro_ns * 1000.0 / m_spec->get_timing_value("tCK_ps") + 0.999);
    m_open_since.assign(m_device->m_bank_nodes.size(), -1);
    m_pre_sent.assign(m_device->m_bank_nodes.size(), 0);
  }

  void on_issue(const Request& req) override {
    const auto& meta = m_spec->command_meta[req.command];
    if (meta.is_closing) {
      m_device->for_each_target_bank(req.command, req.addr_vec, [&](int id) { m_open_since[id] = -1; m_pre_sent[id] = 0; });
    }
    if (meta.is_opening && !req.addr_vec.empty()) {
      m_device->for_each_target_bank(req.command, req.addr_vec, [&](int id) { m_open_since[id] = m_ctrl->m_clk; });
    }
  }

  void pre_schedule() override {
    if (m_t_mro_clk <= 0) return;
    for (int i = 0; i < (int)m_open_since.size(); i++) {
      if (m_open_since[i] < 0 || m_pre_sent[i] || m_ctrl->m_clk - m_open_since[i] < m_t_mro_clk) continue;
      AddrVec_t addr(m_spec->level_count, -1);
      for (auto* n = m_device->m_bank_nodes[i]; n; n = n->m_parent_node) addr[n->m_level] = n->m_node_id;
      if (!m_ctrl->check_timing(m_cmd_prepb, addr)) continue;  // not allowed yet (tRAS, tRTP, tWR): retry next cycle
      Request req(std::move(addr), Request::Cmd, m_cmd_prepb);
      if (m_ctrl->priority_send(req)) m_pre_sent[i] = 1;  // cleared when the PREpb is issued (on_issue)
    }
  }
};

}  // namespace Ramulator
