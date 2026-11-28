#include <algorithm>
#include <set>
#include <tuple>
#include <vector>

#include "ramulator/controller/controller_base.h"
#include "ramulator/controller/scheduler/i_scheduler.h"
#include "ramulator/frontend/i_frontend.h"

namespace Ramulator {

// Task 4.1: PAR-BS batching (Mutlu and Moscibroda, ISCA 2008), without thread ranking. The exact rules you implement
// are in the handout. Given: the set of marked requests, the batch trigger, helpers for core and bank numbers.
// You write: marking (form_batch, part 1) and the priority order (get_best_request, part 2).
class PARBSScheduler : public IScheduler, public Implementation {
  RAMULATOR_REGISTER_IMPLEMENTATION(IScheduler, PARBSScheduler, "PARBS")

  ControllerBase* m_ctrl = nullptr;
  int m_cap = 5;            // marking cap: parameter "marking_cap" (run_sim.py --param marking_cap=N)
  int m_num_cores = 1;
  int m_num_banks = 1;

  // ---- Given: marked requests. A request has no spare field, so the marked set remembers requests by
  // ---- (core, address, arrival cycle). Use mark(r) and is_marked(r); never touch m_marked directly.
  using Key = std::tuple<int, Addr_t, Clk_t>;
  std::set<Key> m_marked;
  static Key key(const Request& r) { return {r.source_id, r.addr, r.arrive}; }
  void mark(const Request& r) { m_marked.insert(key(r)); }
  bool is_marked(const Request& r) const { return m_marked.count(key(r)) > 0; }
  size_t s_batches = 0;

  // ---- Given: helpers.
  int core_of(const Request& r) const { return (r.source_id >= 0 && r.source_id < m_num_cores) ? r.source_id : 0; }
  int bank_of(const Request& r) const { return m_ctrl->m_device.get_flat_bank_id(r.addr_vec); }  // 0 .. m_num_banks-1
  // True for the queue of read requests (the only queue that starts batches).
  bool is_read_queue(ReqBuffer& buffer) const {
    return buffer.size() > 0 && buffer.begin()->type_id == Request::Type::Read &&
           buffer.max_size != (int)m_ctrl->m_device.m_bank_nodes.size();
  }

  void init() override {
    m_ctrl = cast_parent<ControllerBase>();
    RAMULATOR_PARSE_PARAM(m_cap, int, "marking_cap").default_val(5);
    m_stats.add("parbs_batches", s_batches);
  }

  void setup(IFrontEnd* frontend, IMemorySystem* memory_system) override {
    m_num_cores = std::max(1, frontend->get_num_cores());
    m_num_banks = m_ctrl->m_device.m_bank_nodes.size();
  }

  // Called when the read queue holds no marked request. Forms a new batch.
  void form_batch(ReqBuffer& buffer) {
    m_marked.clear();
    // TODO part 1 (marking): for every core and every bank, mark that core's oldest `m_cap` requests to that bank.
    //   Walk the buffer (it is not sorted by age: compare `arrive`;
    //   for equal `arrive`, the request earlier in the buffer is older, e.g. std::stable_sort), count per (core, bank), call mark(r).
    s_batches++;
  }

  ReqBuffer::iterator get_best_request(ReqBuffer& buffer, RequestFilterRef filter) override {
    if (is_read_queue(buffer)) {
      bool any_marked = false;
      for (auto& r : buffer) if (is_marked(r)) { any_marked = true; break; }
      if (!any_marked) form_batch(buffer);
    }
    auto cand = buffer.end();
    for (auto it = buffer.begin(); it != buffer.end(); it++) {
      it->command = m_ctrl->get_preq_command(it->final_command, it->addr_vec);
      if (filter && !filter(*it)) continue;
      bool marked = is_marked(*it);
      bool hit = m_ctrl->m_device.check_rowbuffer_hit(it->final_command, it->addr_vec, m_ctrl->m_clk);
      bool ready = m_ctrl->check_timing(it->command, it->addr_vec);
      // TODO part 2 (priority order): decide whether `it` beats `cand`, using the order given in the handout
      //   (marked, row-hit, ready, age). Remember what `cand` was good at (keep its flags in variables).
      //   Placeholder below: oldest first.
      (void)marked; (void)hit; (void)ready;
      if (cand == buffer.end() || it->arrive < cand->arrive) cand = it;
    }
    return cand;
  }
};

}  // namespace Ramulator
