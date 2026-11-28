#include "ramulator/controller/addr_mapper/i_addr_mapper.h"
#include "ramulator/controller/addr_mapper/addr_mapper_base.h"

namespace Ramulator {

// Task 2.1: cache-block interleaving. Bit layout of the address, LSB to MSB (the channel bit is taken first by
// the memory system and is not seen here):   bank | rank | column | row
// so that consecutive cache blocks go to consecutive banks.
// Helper: slice_lower_bits(addr, n) returns the n lowest bits of `addr` and removes them from `addr` itself
// (addr is passed by reference), so call it once per field, from the lowest field to the highest. A 0-bit field returns 0.
// Fields of the DDR3 request, `req.addr_vec[...]`:  [0] channel (already set by the memory system; leave it), [1] rank, [2] bank, [m_row_idx + 1] row, [m_col_idx + 1] column.
// Field widths in bits (no channel entry, so each index is one lower than in addr_vec): m_addr_bits[0] rank, m_addr_bits[1] bank, m_addr_bits[m_row_idx] row, m_addr_bits[m_col_idx] column.
// Compare with the built-in RoBaRaCoCh mapper described in the handout.
class BlockInterleave : public IAddrMapper, public AddrMapperBase {
  RAMULATOR_REGISTER_IMPLEMENTATION_DERIVED(IAddrMapper, BlockInterleave, AddrMapperBase, "BlockInterleave")
  void init() override { AddrMapperBase::init(); }
  void apply(Request& req) override {
    req.addr_vec.resize(m_num_mapped_levels + 1, -1);
    Addr_t addr = req.intra_channel_addr >> m_tx_offset;  // drop the cache-block offset bits
    // TODO (task 2.1): fill the four fields in the order bank, rank, column, row (LSB first).
    // Until you do, every request goes to rank 0, bank 0, row 0, column 0.
    req.addr_vec[1] = 0;
    req.addr_vec[2] = 0;
    req.addr_vec[m_col_idx + 1] = 0;
    req.addr_vec[m_row_idx + 1] = 0;
  }
};

}  // namespace Ramulator
