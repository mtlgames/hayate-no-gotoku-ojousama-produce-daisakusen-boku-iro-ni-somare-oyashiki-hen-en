-- Run by warp.lua after the IKA task has loaded adv_op_00.
local pages = {}
for line in io.lines(VIEW) do
  local id, address, hex, hold = line:match("^(%S+)%s+(%x+)%s+(%x*)%s*(%d*)")
  assert(id and #hex%2 == 0 and #hex <= 502, "invalid viewer field")
  local data = hex:gsub("%x%x",function(s) return string.char(tonumber(s,16)) end)
  -- One counted dialogue argument and WAIT. Reuse the same space on each pause.
  local code = "&<$\001\\" .. string.char(#data+4) .. data .. "\000\000&\006$\000"
  pages[#pages+1] = {id=id, address=address, code=code, hold=tonumber(hold)}
end
assert(#pages > 0)
local rd = memory.readdword
local index, due, target, tapped = 0
local function step(n, vm, base, pc, atwait)
  if target and (pc ~= target or not atwait) then
    -- A tap that lands while the previous page is still typing only finishes it,
    -- leaving the VM parked at the start of the next page: tap again.
    if n - tapped >= 60 then
      L.press("t100,90",5); tapped = n
      if DEBUG_VIEW then L.log(string.format("RETAP %d pc %08X target %08X", n, pc, target)) end
    end
    return false
  end
  due = due or n + (index == 0 and 180 or (pages[index].hold or HOLD or 300))
  if n < due then return false end
  if index > 0 then
    L.shot(string.format("f%06d.png",n))
    L.log("TEXT " .. pages[index].address)
    L.log(string.format("VIEW %s frame %d pc %08X",pages[index].id,n,pc))
    if index == #pages then L.stop(); return true end
  end
  index = index+1
  local code = pages[index].code
  -- Alternate two slots so two pages of the same length never share a target PC.
  local dst = base+0x300+(index%2)*0x120
  assert(dst+#code < base+rd(vm+16))
  for i=1,#code do memory.writebyte(dst+i-1,code:byte(i)) end
  memory.writedword(vm+0x54,dst)
  target, due = dst+#code, nil
  L.press("t100,90",5)
  tapped = n
  return false
end
return {step=step, started=function() return target ~= nil end}
