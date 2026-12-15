-- Cold boot with the QA fork. No save, input state or ROM patch.
-- emu.py ROM --script tools/debug/warp.lua --var "SCENE='adv_00_02'" --frames 900 --out work/qa/warp
local peek, rd, wr = memory.readbyte, memory.readdword, memory.writedword
local function cstr(p)
  local s = ""
  while #s < 32 and peek(p) ~= 0 do
    s, p = s .. string.char(peek(p)), p+1
  end
  return s:lower()
end

-- The comment on a menu row gives its parent mode, then optional timed touches.
-- Times are relative to the first safe dispatcher tick (retail frame 10).
local mode, scriptId, viewer, start, stage, move, actor
local touches = {}
local function selectScene()
  if VIEW then
    viewer = dofile(ROOT .. "tools/debug/view.lua")
    return 11, 3
  end
  for line in io.lines(ROOT .. "tools/debug/scenes.tsv") do
    local name, id, args = line:match("^(%w[%w_]*)%s+%x+=%x+%s+%d+%s+#%s+(%d+)(.*)")
    if name == SCENE then
      for tick, spec in args:gmatch("(%d+):(t%d+,%d+)") do touches[tonumber(tick)] = spec end
      stage = tonumber(args:match("stage=(%d+)"))
      local code = args:match("move=(%x+)")
      if code then move = tonumber(code,16) end
      if move and move >= 0x700 then actor = math.floor(move/256)-7 end
      return tonumber(id), 0
    end
  end
  for i = 0, 282 do
    if cstr(rd(0x0211b5dc + i*4)) == SCENE then
      actor = tonumber(SCENE:match("^adv_(%d%d)_") or SCENE:match("^sys_08_(%d%d)"))
      return 11, i
    end
  end
  error("unknown scene " .. tostring(SCENE))
end

local function prepare(p, n)
  local save, child = rd(0x0214045c), rd(p+32)
  if SLOT and n < 150 then
    memory.writeword(save+0x908,2)
  end
  if HELP and n == 450 then L.press("t157,138",6) end
  if n == 0 and PROBE then
    local addr = rd(PROBE)
    assert(peek(addr) == 91)
    for i=1,#SAMPLE+1 do memory.writebyte(addr+i-1,SAMPLE:byte(i) or 0) end
  end
  if actor and n <= 2 then memory.writeword(save+0x76,actor) end
  if PLAYER_NAME and save >= 0x02000000 and save < 0x02400000 then
    -- Stress: the entered name (+78, CP932, at most 10 characters / 20 bytes).
    for i=1,#PLAYER_NAME+1 do memory.writebyte(save+0x78+i-1,PLAYER_NAME:byte(i) or 0) end
  end
  if actor and mode == 29 and child ~= 0 and rd(child+32) <= 2 then
    -- The model is chosen during initialization, before the appeal script loads.
    wr(child+0x80,actor)
  end
  if n <= 60 then
    if mode == 55 or mode == 57 or SCENE == "profile" then
      for i=0,11 do memory.writebyte(save+0xc28+i,1) end
      for i=0,31 do memory.writebyte(save+0xc34+i,255) end
    elseif mode == 16 then
      memory.writebyte(save+0x75b,3)
    elseif mode == 19 then
      memory.writebyte(save+0xfc,1)
      memory.writeword(save+0x5ac,0)
      memory.writebyte(save+0x5ae,1)
    elseif SCENE == "items" then
      memory.writebyte(save+0x7a3,1)
    end
  end
  if mode == 29 and stage and child ~= 0 and rd(child+32) == 9 then
    -- After the contest has initialized both sides, before the audience child.
    if move then
      wr(child+0xe8,move)
      wr(child+0xec,move)
    end
    wr(child+32,stage)
    stage = nil
  end
  if mode == 52 and SCENE:match("_error$") and rd(p+4) == 50 and child == 0 then
    -- Error renderer needs the graphics setup done by the logo task.
    mode = 69
    wr(p+4,mode)
    wr(p+20,mode)
    if SCENE == "load_error" then wr(save+0x190c,19) end
    if SCENE == "delete_error" then memory.writebyte(save+0x191e,1) end
  end
  if touches[n] then L.press(touches[n],6) end
end

-- 02023428 dispatches p+4. The scheduler copies p+14 to p+4 after the tick.
-- Select before any child is created, letting the real constructor do the work.
local warped, last, pause
local function reached(p, child, n)
  if not child or child == 0 or rd(p+4) ~= mode then return false end
  if mode ~= 11 then
    if stage or rd(child) < 0x020f0000 or rd(child) >= 0x02130000 then return false end
    if move then
      local vm = rd(0x021495c4)
      return rd(child+32) == 7 and rd(child+0xe8) == move and rd(vm) ~= 0
        and rd(rd(vm)) == 0x20414b49 and rd(vm+0x54) > rd(vm)
    end
    return true
  end
  local vm, base = rd(0x021495c4), rd(child+44)
  if base == 0 or rd(child+40) ~= scriptId or rd(p+40) ~= scriptId or
     rd(vm) ~= base or rd(base) ~= 0x20414b49 then return false end
  local pc = rd(vm+0x54)
  -- The emulator aligns dword reads. WAIT can start on any byte.
  local atwait = not (pc < base+4 or pc > base+rd(vm+16) or peek(pc-4) ~= 38 or peek(pc-3) ~= 6
     or peek(pc-2) ~= 36 or peek(pc-1) ~= 0)
  if viewer and (atwait or viewer.started()) then return viewer.step(n, vm, base, pc, atwait) end
  if not atwait then
    pause = nil
    return false
  end
  if CHOICE or STRESS then
    pause = pause or n
    -- The tap must land after the first line finishes typing (English types ~6 frames a character), or
    -- it only completes the text and the jump waits for a second tap: CHOICE_WAIT for long first lines.
    if n-pause < (CHOICE_WAIT or 420) then return false end
    if STRESS then
      local dst = base+0x300
      assert(dst+#STRESS < base+rd(vm+16))
      for i=1,#STRESS do memory.writebyte(dst+i-1,STRESS:byte(i)) end
      wr(vm+0x54,dst)
      STRESS = nil
    else
      wr(vm+0x54,base+CHOICE)
      L.log("choice at "..CHOICE)
      CHOICE = nil
    end
    L.press("t100,90",5)
    return false
  end
  if not pause then
    L.log(string.format("IKA %d base %08X wait +%X frame %d", scriptId,base,pc-base,n))
    pause = n
  end
  return n-pause >= 250
end

L.on_frame(function(n)
  local p = rd(0x02140450)
  local safe = p >= 0x02150000 and p < 0x02400000 and rd(p) == 0x020fd368
  if not warped and safe and rd(p+8) == 0 and rd(p+32) == 0 then
    mode, scriptId = selectScene()
    wr(p+4,mode)
    wr(p+20,mode)
    wr(p+40,scriptId)
    warped = true
    start = n
    L.log(string.format("WARP %s mode %d arg %d frame %d",SCENE,mode,scriptId,n))
  end
  if warped and safe then prepare(p,n-start) end
  local ok = warped and safe and reached(p,rd(p+32),n)
  if SCENE_FLAG then
    ok = ok and peek(SCENE_FLAG) == SCENE_VAL or false
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. SCENE .. " frame " .. n)
      last = ok
    end
    if ok and mode == 11 then L.stop() end
  end
end)
