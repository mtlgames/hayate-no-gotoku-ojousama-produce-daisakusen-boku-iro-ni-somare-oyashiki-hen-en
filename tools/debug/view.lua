-- Run by warp.lua after the IKA task has loaded adv_op_00.
local pages = {}
for line in io.lines(VIEW) do
  local id, address, hex = line:match("^(%S+)%s+(%x+)%s+(%x*)")
  assert(id and #hex%2 == 0 and #hex <= 502, "invalid viewer field")
  local data = hex:gsub("%x%x",function(s) return string.char(tonumber(s,16)) end)
  -- One counted dialogue argument and WAIT. Reuse the same space on each pause.
  local code = "&<$\001\\" .. string.char(#data+4) .. data .. "\000\000&\006$\000"
  pages[#pages+1] = {id=id, address=address, code=code}
end
assert(#pages > 0)
local rd = memory.readdword
local index, due, target = 0
return function(n, vm, base, pc)
  if target and pc ~= target then return false end
  due = due or n + (index == 0 and 180 or (HOLD or 300))
  if n < due then return false end
  if index > 0 then
    L.shot(string.format("f%06d.png",n))
    L.log("TEXT " .. pages[index].address)
    L.log(string.format("VIEW %s frame %d pc %08X",pages[index].id,n,pc))
    if index == #pages then L.stop(); return true end
  end
  index = index+1
  local code = pages[index].code
  local dst = base+0x300
  assert(dst+#code < base+rd(vm+16))
  for i=1,#code do memory.writebyte(dst+i-1,code:byte(i)) end
  memory.writedword(vm+0x54,dst)
  target, due = dst+#code, nil
  L.press("t100,90",5)
  return false
end
