-- Retail layout only. Watch the title help text, glyph and intro bytecode on a cold boot.
local function probe(name, lo, hi, after)
  local seen = {}
  L.on_read(lo, hi, function(addr)
    local pc = L.pc()
    if L.frame > after and not seen[pc] then
      L.log(string.format("f%d %s pc=%08X read=%08X", L.frame, name, pc, addr))
      seen[pc] = true
    end
  end)
end
probe("menu", 0x02101bc8, 0x02101bc9, 900)
probe("glyph", 0x0224ebbd, 0x0224ebc7, 900)
probe("font_reset_ptr", 0x02279412, 0x02279415, 2314)
probe("greeting", 0x0227949a, 0x022794a5, 2314)
