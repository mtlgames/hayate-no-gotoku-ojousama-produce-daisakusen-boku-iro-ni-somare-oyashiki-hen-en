-- ARM9 call sites, args and probable return addresses. Use with emu.py --var "TRACE={...}".
local function reg(i) return memory.getregister("arm9.r" .. i) end
for _, addr in ipairs(TRACE or {0x02093ed8, 0x0204f220, 0x0204e2a0}) do
  local last
  local function hit()
    if last == L.frame or L.frame < (AFTER or 0) then return end
    last = L.frame
    local s = string.format("%d %08X args %08X %08X %08X %08X lr %08X", last, addr,
      reg(0), reg(1), reg(2), reg(3), reg(14))
    for i = 0, (STACK or 96), 4 do
      local v = memory.readdword(reg(13) + i)
      if v >= 0x02000000 and v < 0x020f0000 then s = s .. string.format(" %X", v) end
    end
    L.log(s .. string.format(" PC %X", L.pc()))
  end
  if READ then L.on_read(addr, addr+3, hit)
  elseif WRITE then L.on_write(addr, addr+3, hit)
  else L.on_exec(addr, hit) end
end
L.on_frame(function(n)
  if DUMP == n then L.dump_ram("ram.bin") end
end)
