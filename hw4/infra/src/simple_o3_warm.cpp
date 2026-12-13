#include <fmt/format.h>
#include <functional>
#include <memory>

#include "ramulator/base/param.h"
#include "ramulator/base/utils.h"
#include "ramulator/frontend/i_frontend.h"
// SimpleO3 is a friend of the core and the LLC; this plugin is not, so open their members (same layout, no ABI change).
#include <deque>
#include <list>
#include <map>
#include <unordered_map>
#include <set>
#include <fstream>
#include <sstream>
#include <random>
#include <algorithm>
#define private public
#include "ramulator/frontend/impl/processor/simpleO3/core.h"
#include "ramulator/frontend/impl/processor/simpleO3/llc.h"
#undef private
#include "ramulator/translation/i_translation.h"

namespace Ramulator {

// SimpleO3Warm: SimpleO3 with a warm-up phase (HW4).
//   warmup_insts W : every core first retires W instructions. When the LAST core has retired W, all memory-system
//                    statistics (and plugin counters with a reset_stats hook) are reset: the caches, row buffers and
//                    the mitigation's tables stay warm, the counters restart from zero.
//   num_expected_insts M : measured instructions per core after its own W. A core's IPC is
//                    (insts retired between its W and its W+M) / (cycles between the same two points).
//   Cores keep running after they finish (as in SimpleO3) until the last core is done.
//   Exposed stats: warm_cycle_core_i, warm_insts_core_i, end_cycle_core_i, end_insts_core_i, measure_start_clk,
//   measure_end_clk (frontend clocks), ckpt_cycle_core_i[k] (frontend cycle when core i first retired (k+1)*ckpt_step insts).
// Trace format (one file per core, passed via "traces" param):
// One instruction per line, space-separated.
//   <bubble_count> <load_addr> [store_addr]
//
// - bubble_count: number of non-memory instructions before this memory access
// - load_addr:    load address (decimal or 0x hex)
// - store_addr:   optional store/writeback address (decimal or 0x hex)
//
// Example:
//   3 20734016
//   8 20841280 20841280
//
// The trace replays cyclically.
class SimpleO3Warm final : public IFrontEnd, public Implementation {
  RAMULATOR_REGISTER_IMPLEMENTATION(IFrontEnd, SimpleO3Warm, "SimpleO3Warm")

 private:
  ITranslation* m_translation;

  int m_num_cores = -1;
  std::vector<std::unique_ptr<SimpleO3Core>> m_cores;
  std::unique_ptr<SimpleO3LLC> m_llc;

  int m_num_expected_insts;
  int m_warmup_insts = 0, m_ckpt_step = 5000000;
  static constexpr int kMaxCkpt = 48;
  std::vector<size_t> s_warm_cycle, s_warm_insts, s_end_cycle, s_end_insts;
  std::vector<std::vector<size_t>> s_ckpt;
  std::vector<char> m_warm_seen, m_end_seen;
  std::vector<int> m_next_ck;
  size_t s_measure_start_clk = 0, s_measure_end_clk = 0;
  bool m_measuring = false;
  std::vector<std::string> m_traces;
  int m_ipc;
  int m_depth;
  int m_llc_latency;
  int m_llc_linesize_bytes;
  int m_llc_associativity;
  int m_llc_num_mshr_per_core;
  std::string m_llc_capacity_str;

 public:
  void init() override {
    RAMULATOR_PARSE_PARAM(m_clock_ratio, unsigned int, "clock_ratio").required();
    RAMULATOR_PARSE_PARAM(m_num_expected_insts, int, "num_expected_insts").required();
    RAMULATOR_PARSE_PARAM(m_traces, std::vector<std::string>, "traces").required();
    RAMULATOR_PARSE_PARAM(m_warmup_insts, int, "warmup_insts").default_val(0);
    RAMULATOR_PARSE_PARAM(m_ckpt_step, int, "ckpt_step").default_val(5000000);
    RAMULATOR_PARSE_PARAM(m_ipc, int, "ipc").default_val(4);
    RAMULATOR_PARSE_PARAM(m_depth, int, "inst_window_depth").default_val(128);
    RAMULATOR_PARSE_PARAM(m_llc_latency, int, "llc_latency").default_val(47);
    RAMULATOR_PARSE_PARAM(m_llc_linesize_bytes, int, "llc_linesize").default_val(64);
    RAMULATOR_PARSE_PARAM(m_llc_associativity, int, "llc_associativity").default_val(8);
    RAMULATOR_PARSE_PARAM(m_llc_capacity_str, std::string, "llc_capacity_per_core").default_val("2MB");
    RAMULATOR_PARSE_PARAM(m_llc_num_mshr_per_core, int, "llc_num_mshr_per_core").default_val(16);

    m_num_cores = m_traces.size();
    int llc_capacity_per_core = parse_capacity_str(m_llc_capacity_str);

    RAMULATOR_CREATE_CHILD(m_translation, ITranslation);

    m_llc = std::make_unique<SimpleO3LLC>(m_clk, m_llc_latency, llc_capacity_per_core * m_num_cores,
                                          m_llc_linesize_bytes, m_llc_associativity,
                                          m_llc_num_mshr_per_core * m_num_cores);

    for (int id = 0; id < m_num_cores; id++) {
      auto core = std::make_unique<SimpleO3Core>(m_clk, id, m_ipc, m_depth, (size_t)m_num_expected_insts + (size_t)m_warmup_insts, m_traces[id],
                                                 m_translation, m_llc.get());
      core->m_callback = [this](Request& req) { return this->receive(req); };
      m_cores.push_back(std::move(core));
    }

    m_stats.add("num_expected_insts", m_num_expected_insts);
    m_stats.add("warmup_insts", m_warmup_insts);
    s_warm_cycle.assign(m_num_cores, 0); s_warm_insts.assign(m_num_cores, 0);
    s_end_cycle.assign(m_num_cores, 0); s_end_insts.assign(m_num_cores, 0);
    s_ckpt.assign(m_num_cores, std::vector<size_t>(kMaxCkpt, 0));
    m_next_ck.assign(m_num_cores, 0); m_warm_seen.assign(m_num_cores, 0); m_end_seen.assign(m_num_cores, 0);
    m_stats.add("measure_start_clk", s_measure_start_clk);
    m_stats.add("measure_end_clk", s_measure_end_clk);
    for (int i = 0; i < m_num_cores; i++) {
      m_stats.add(fmt::format("warm_cycle_core_{}", i), s_warm_cycle[i]);
      m_stats.add(fmt::format("warm_insts_core_{}", i), s_warm_insts[i]);
      m_stats.add(fmt::format("end_cycle_core_{}", i), s_end_cycle[i]);
      m_stats.add(fmt::format("end_insts_core_{}", i), s_end_insts[i]);
      m_stats.add(fmt::format("ckpt_cycle_core_{}", i), s_ckpt[i]);
    }
    m_stats.add("llc_eviction", m_llc->s_llc_eviction);
    m_stats.add("llc_read_access", m_llc->s_llc_read_access);
    m_stats.add("llc_write_access", m_llc->s_llc_write_access);
    m_stats.add("llc_read_misses", m_llc->s_llc_read_misses);
    m_stats.add("llc_write_misses", m_llc->s_llc_write_misses);
    m_stats.add("llc_mshr_unavailable", m_llc->s_llc_mshr_unavailable);

    for (int core_id = 0; core_id < m_cores.size(); core_id++) {
      m_stats.add(fmt::format("cycles_recorded_core_{}", core_id), m_cores[core_id]->s_cycles_recorded);
      m_stats.add(fmt::format("memory_access_cycles_recorded_core_{}", core_id), m_cores[core_id]->s_mem_access_cycles);
    }
  }

  void tick() override {
    m_clk++;

    constexpr Clk_t kHeartbeatInterval = 10'000'000;
    if (m_clk % kHeartbeatInterval == 0) {
      m_logger.info(fmt::format("Processor Heartbeat {} cycles.", m_clk));
    }

    m_llc->tick();
    for (auto& core : m_cores) {
      core->tick();
    }
    for (int i = 0; i < m_num_cores; i++) {
      size_t r = m_cores[i]->s_insts_retired;
      if (m_ckpt_step > 0) {
        while (m_next_ck[i] < kMaxCkpt && r >= (size_t)(m_next_ck[i] + 1) * m_ckpt_step) s_ckpt[i][m_next_ck[i]++] = m_clk;
      }
      if (!m_warm_seen[i] && r >= (size_t)m_warmup_insts) {
        m_warm_seen[i] = 1; s_warm_cycle[i] = m_clk; s_warm_insts[i] = r;
      }
      if (!m_end_seen[i] && m_cores[i]->reached_expected_num_insts) {
        m_end_seen[i] = 1; s_end_cycle[i] = m_clk; s_end_insts[i] = r;
      }
    }
    if (!m_measuring) {
      bool all = true;
      for (int i = 0; i < m_num_cores; i++) all = all && m_warm_seen[i];
      if (all) {
        m_measuring = true;
        s_measure_start_clk = m_clk;
        if (m_warmup_insts > 0) m_memory_system->reset_stats_recursive();
      }
    }
    if (is_finished() && s_measure_end_clk == 0) s_measure_end_clk = m_clk;
  }

  void receive(Request& req) {
    m_llc->receive(req);

    // Completed LLC requests are returned to their source cores.
    for (auto r : m_llc->m_receive_requests[req.addr]) {
      r.arrive = req.arrive;
      r.depart = req.depart;
      m_cores[r.source_id]->receive(r);
    }
    m_llc->m_receive_requests[req.addr].clear();
  };

  bool is_finished() override {
    for (auto& core : m_cores) {
      if (!(core->reached_expected_num_insts)) {
        return false;
      }
    }
    return true;
  }

  void connect_memory_system(IMemorySystem* memory_system) override {
    m_memory_system = memory_system;
    m_llc->connect_memory_system(memory_system);
  };

  int get_num_cores() override {
    return m_num_cores;
  };
};

}  // namespace Ramulator
