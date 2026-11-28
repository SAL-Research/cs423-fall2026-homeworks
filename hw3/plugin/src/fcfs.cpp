#include "ramulator/controller/controller_base.h"
#include "ramulator/controller/scheduler/i_scheduler.h"

namespace Ramulator {

// Task 3.1: First-Come-First-Served. Always pick the oldest request (smallest `arrive`), whatever its row state.
// Read frfcfs_textbook.cpp first: it shows the loop and the two helper calls you need.
class FCFSScheduler : public IScheduler, public Implementation {
  RAMULATOR_REGISTER_IMPLEMENTATION(IScheduler, FCFSScheduler, "FCFS")

  ControllerBase* m_ctrl = nullptr;

  void init() override { m_ctrl = cast_parent<ControllerBase>(); }

  ReqBuffer::iterator get_best_request(ReqBuffer& buffer, RequestFilterRef filter) override {
    auto cand = buffer.end();
    for (auto it = buffer.begin(); it != buffer.end(); it++) {
      it->command = m_ctrl->get_preq_command(it->final_command, it->addr_vec);
      if (filter && !filter(*it)) continue;
      // TODO (task 3.1): keep in `cand` the oldest request seen so far.
      cand = it;  // placeholder: this picks the LAST request in the buffer, which is not the oldest in general
    }
    return cand;
  }
};

}  // namespace Ramulator
