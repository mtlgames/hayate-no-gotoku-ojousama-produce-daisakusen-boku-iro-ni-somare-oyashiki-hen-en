-- Stress name during normal play (no warp): keep PLAYER_NAME (CP932, at most 10 characters / 20 bytes) in the
-- entered-name field +78 of the game data at [0214045C], so a real save carries it.
-- emu.py ROM --route tools/routes/intro.txt --script tools/debug/name.lua --var "PLAYER_NAME='WWWWWWWWWW'" ...
local rd = memory.readdword
L.on_frame(function()
  local save = rd(0x0214045c)
  if save >= 0x02000000 and save < 0x02400000 then
    for i = 1, #PLAYER_NAME + 1 do memory.writebyte(save + 0x78 + i - 1, PLAYER_NAME:byte(i) or 0) end
  end
end)
