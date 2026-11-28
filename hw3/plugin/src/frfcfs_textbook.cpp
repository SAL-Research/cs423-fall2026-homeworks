#include "ramulator/controller/controller_base.h"
#include "ramulator/controller/scheduler/i_scheduler.h"

namespace Ramulator {

// FR-FCFS as taught in the lecture (Rixner et al., ISCA 2000), GIVEN to students.
// Priority order, highest first:
//   1. row-hit request (its row is already open in its bank)
//   2. timing-ready request (its next command can issue in this cycle)
//   3. oldest request (smallest arrival cycle)
// Ramulator's own "FRFCFS" has no row-hit tier; "FRFCFSRowHit" only protects open rows per bank.
class FRFCFSTextbookScheduler : public IScheduler, public Implementation {
  RAMULATOR_REGISTER_IMPLEMENTATION(IScheduler, FRFCFSTextbookScheduler, "FRFCFS-Textbook")

  ControllerBase* m_ctrl = nullptr;

  void init() override { m_ctrl = cast_parent<ControllerBase>(); }

  ReqBuffer::iterator get_best_request(ReqBuffer& buffer, RequestFilterRef filter) override {
    auto cand = buffer.end();
    bool cand_hit = false, cand_ready = false;
    for (auto it = buffer.begin(); it != buffer.end(); it++) {
      // The controller needs the next command of every request (activate, precharge, read, ...).
      it->command = m_ctrl->get_preq_command(it->final_command, it->addr_vec);
      if (filter && !filter(*it)) continue;  // requests the controller cannot consider now
      bool hit = m_ctrl->m_device.check_rowbuffer_hit(it->final_command, it->addr_vec, m_ctrl->m_clk);
      bool ready = m_ctrl->check_timing(it->command, it->addr_vec);
      bool better;
      if (cand == buffer.end()) better = true;
      else if (hit != cand_hit) better = hit;
      else if (ready != cand_ready) better = ready;
      else better = it->arrive < cand->arrive;
      if (better) { cand = it; cand_hit = hit; cand_ready = ready; }
    }
    return cand;
  }
};

}  // namespace Ramulator
